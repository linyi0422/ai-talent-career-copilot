from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

import yaml
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

from ..schemas.profile import LLMExtractionResult

PROFILE_EXIT_TOKENS = {"exit", "quit", "stop", "退出", "结束", "停止"}
WORKFLOW_PROMPTS = {
    "intake_system": "You extract grounded intake signals from a profile packet. Return JSON only.",
    "intake_task": "Summarize background, goals, constraints, dissatisfaction, and strength signals.",
    "narrative_system": "You write a grounded career narrative from intake data. Return JSON only.",
    "narrative_task": "Create a concise narrative, summary, themes, and supporting evidence.",
    "workplace_system": "You identify workplace strengths from intake data. Return JSON only.",
    "workplace_task": "Return core strengths, secondary strengths, and supporting evidence.",
    "creator_system": "You identify creator strengths and content directions. Return JSON only.",
    "creator_task": "Return creator strengths, content directions, risks, and evidence.",
    "mentor_system": "You match three mentors from the mentor library. Return JSON only.",
    "mentor_task": "Return three mentors with rationale, grounding signals, resonance score, and atomic actions.",
}


def normalize_text(text: str | None) -> str:
    return text.strip() if text else ""


def load_facilitation_prompts() -> dict[str, Any]:
    prompts_path = Path(__file__).resolve().parent.parent / "prompts" / "facilitation_questions.yaml"
    if not prompts_path.exists():
        return {}
    return yaml.safe_load(prompts_path.read_text(encoding="utf-8")) or {}


def _infer_highlight_category(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("failure", "burnout", "setback", "挫折", "低谷")):
        return "setback_rebound"
    if any(token in lowered for token in ("transition", "pivot", "change", "转", "变化")):
        return "transition"
    if any(token in lowered for token in ("lead", "coach", "team", "带团队", "帮助别人")):
        return "leadership_expression"
    if any(token in lowered for token in ("love", "enjoy", "energy", "喜欢", "有能量")):
        return "identity_anchor"
    return "achievement"


def _infer_energy_observation(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("love", "excited", "energ", "喜欢", "开心", "有能量")):
        return "EXPRESSIVE"
    if any(token in lowered for token in ("steady", "system", "routine", "稳定", "体系")):
        return "STEADY"
    return "FACTUAL"


def _infer_contradiction_flags(text: str) -> list[str]:
    lowered = text.lower()
    flags: list[str] = []
    if "but" in lowered or "但是" in lowered or "不过" in lowered:
        flags.append("contains_turn")
    if "一边" in lowered and "一边" != lowered:
        flags.append("split_direction")
    return flags


def _first_sentence(text: str) -> str:
    sentence = re.split(r"[.!?。！？]", text, maxsplit=1)[0].strip()
    return sentence or text.strip()


class RuleProfileInterviewLLM:
    def __init__(self) -> None:
        self._prompts = load_facilitation_prompts()

    def prepare_question(self, state: Mapping[str, Any]) -> dict[str, Any]:
        asked = list(state.get("asked_question_types", []))
        if not asked:
            return {
                "question_type": "opening_current_focus",
                "next_question": "What career question feels most urgent for you right now?",
            }
        if len(asked) < 3:
            return {
                "question_type": "life_map",
                "next_question": "Walk me through one experience that shaped how you work today.",
            }
        if len(asked) < 5:
            return {
                "question_type": "achievement",
                "next_question": "Tell me about a moment when you felt effective, proud, or unusually energized.",
            }
        return {
            "question_type": "confirm_highlights",
            "next_question": "What is one more moment or signal that would be a mistake to leave out?",
        }

    def extract(self, text: str, _: Mapping[str, Any]) -> LLMExtractionResult:
        normalized = normalize_text(text)
        if normalized in PROFILE_EXIT_TOKENS:
            return LLMExtractionResult(user_requested_stop=True)
        if len(normalized) < 2:
            return LLMExtractionResult(low_signal=True, energy_observation="LOW_SIGNAL")

        sentence = _first_sentence(normalized)
        candidate = {
            "title": sentence[:48],
            "summary": normalized[:240],
            "category": _infer_highlight_category(normalized),
            "evidence": [normalized[:240]],
            "confidence": 0.6,
        }
        return LLMExtractionResult(
            highlight_candidates=[candidate],
            energy_observation=_infer_energy_observation(normalized),
            contradiction_flags=_infer_contradiction_flags(normalized),
        )


class DeepSeekStructuredClient:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-chat",
        temperature: float = 0.3,
    ) -> None:
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model = model
        self._temperature = temperature

    @property
    def provider_name(self) -> str:
        return "deepseek"

    @property
    def model_name(self) -> str:
        return self._model

    def chat_json(self, system_prompt: str, payload: dict[str, Any], max_tokens: int = 2000) -> dict[str, Any]:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            temperature=self._temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response")
        return json.loads(content)

    @classmethod
    def from_env(cls) -> "DeepSeekStructuredClient":
        load_dotenv()
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is required.")
        return cls(
            api_key=api_key,
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
            temperature=float(os.getenv("DEEPSEEK_TEMPERATURE", "0.3")),
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )


class DeepSeekProfileInterviewLLM:
    def __init__(self, client: DeepSeekStructuredClient | None = None, *, allow_provider_fallback: bool = False) -> None:
        self._client = client or DeepSeekStructuredClient.from_env()
        self._question_bank = load_facilitation_prompts()
        self._fallback = RuleProfileInterviewLLM()
        self._allow_provider_fallback = allow_provider_fallback

    def prepare_question(self, state: Mapping[str, Any]) -> dict[str, Any]:
        payload = {
            "asked_question_types": state.get("asked_question_types", []),
            "current_highlights": state.get("highlight_moments", []),
            "energy_observation": state.get("energy_observation"),
            "question_bank": self._question_bank,
        }
        system_prompt = (
            "You are a careful career interviewer. Decide the next question type and the next question. "
            "Return JSON with question_type and next_question only."
        )
        try:
            data = self._client.chat_json(system_prompt, payload)
            if data.get("question_type") and data.get("next_question"):
                return data
        except Exception as exc:
            if not self._allow_provider_fallback:
                raise RuntimeError(f"deepseek_profile_question_failed:{exc}") from exc
        if not self._allow_provider_fallback:
            raise RuntimeError("deepseek_profile_question_failed:invalid_question_payload")
        return self._fallback.prepare_question(state)

    def extract(self, text: str, state: Mapping[str, Any]) -> LLMExtractionResult:
        normalized = normalize_text(text)
        if normalized in PROFILE_EXIT_TOKENS:
            return LLMExtractionResult(user_requested_stop=True)

        payload = {
            "text": text,
            "current_highlights": state.get("highlight_moments", []),
            "required_output_json_schema": LLMExtractionResult.model_json_schema(),
            "valid_highlight_candidate_shape": {
                "title": "short concrete moment title",
                "summary": "one grounded sentence from the user reply",
                "category": "achievement | transition | setback_rebound | leadership_expression | identity_anchor",
                "evidence": ["verbatim or near-verbatim user evidence"],
                "confidence": 0.6,
            },
        }
        system_prompt = (
            "Extract highlight candidates, energy observations, contradiction flags, and stop intent from the user reply. "
            "Return JSON only. highlight_candidates must be an array of objects, never strings."
        )
        try:
            data = self._client.chat_json(system_prompt, payload)
            return LLMExtractionResult.model_validate(_normalize_profile_extraction_payload(data, normalized))
        except Exception as exc:
            if not self._allow_provider_fallback:
                raise RuntimeError(f"deepseek_profile_extract_failed:{exc}") from exc
            return self._fallback.extract(text, state)


def create_profile_interview_llm(
    mode: str,
    *,
    allow_provider_fallback: bool = False,
) -> RuleProfileInterviewLLM | DeepSeekProfileInterviewLLM:
    if mode == "rule":
        return RuleProfileInterviewLLM()
    return DeepSeekProfileInterviewLLM(allow_provider_fallback=allow_provider_fallback)


@dataclass(frozen=True)
class WorkflowStageSpec:
    stage_id: str
    system_prompt: str
    task_prompt: str
    output_model: type[BaseModel]
    sanitizer: Callable[[Any, Any], Any] | None = None
    max_tokens: int = 2000


@dataclass(frozen=True)
class StructuredStageExecution:
    packet: BaseModel
    fallback_used: bool = False
    error: str | None = None


def execute_structured_stage(
    spec: WorkflowStageSpec,
    *,
    payload: dict[str, Any],
    fallback_packet: BaseModel,
    client: DeepSeekStructuredClient,
    allow_provider_fallback: bool = True,
) -> BaseModel:
    return execute_structured_stage_result(
        spec,
        payload=payload,
        fallback_packet=fallback_packet,
        client=client,
        allow_provider_fallback=allow_provider_fallback,
    ).packet


def execute_structured_stage_result(
    spec: WorkflowStageSpec,
    *,
    payload: dict[str, Any],
    fallback_packet: BaseModel,
    client: DeepSeekStructuredClient,
    allow_provider_fallback: bool = True,
) -> StructuredStageExecution:
    request_payload = {
        "instruction": "Return valid JSON only.",
        "task": spec.task_prompt,
        "required_output_json_schema": spec.output_model.model_json_schema(),
        "fallback_packet_shape": fallback_packet.model_dump(),
        **payload,
    }
    try:
        data = client.chat_json(spec.system_prompt, request_payload, max_tokens=spec.max_tokens)
        packet = spec.output_model.model_validate(data)
        normalized = spec.sanitizer(packet, fallback_packet) if spec.sanitizer else packet
        return StructuredStageExecution(packet=normalized)
    except Exception as exc:
        if not allow_provider_fallback:
            raise RuntimeError(f"deepseek_stage_failed:{spec.stage_id}:{exc}") from exc
        return StructuredStageExecution(packet=fallback_packet, fallback_used=True, error=str(exc))


def sanitize_passthrough(packet: Any, _: Any) -> Any:
    return packet


def _normalize_profile_extraction_payload(data: dict[str, Any], source_text: str) -> dict[str, Any]:
    normalized = dict(data)
    candidates = normalized.get("highlight_candidates", [])
    if isinstance(candidates, str):
        candidates = [candidates]
    if isinstance(candidates, list):
        normalized["highlight_candidates"] = [
            _normalize_highlight_candidate(candidate, source_text)
            for candidate in candidates
            if candidate
        ]
    return normalized


def _normalize_highlight_candidate(candidate: Any, source_text: str) -> dict[str, Any]:
    if isinstance(candidate, dict):
        candidate = dict(candidate)
        candidate.setdefault("title", str(candidate.get("summary") or source_text)[:48])
        candidate.setdefault("summary", str(candidate.get("title") or source_text)[:240])
        candidate.setdefault("category", "achievement")
        candidate.setdefault("evidence", [source_text[:240]])
        candidate.setdefault("confidence", 0.6)
        return candidate
    text = normalize_text(str(candidate)) or source_text[:48]
    return {
        "title": text[:48],
        "summary": source_text[:240] or text,
        "category": "achievement",
        "evidence": [source_text[:240] or text],
        "confidence": 0.6,
    }
