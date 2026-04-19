from __future__ import annotations

from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from ..schemas.report import AITalentReport

POSTER_WIDTH = 1200
POSTER_HEIGHT = 1600
HERMES_ORANGE = "#F28A2E"
DEEP_ORANGE = "#B95A18"
INK_BLACK = "#151210"
ESPRESSO = "#3B2A22"
POWDER_PINK_WHITE = "#FFF5F3"
WARM_PAPER = "#F8EEE8"
SOFT_BLUSH = "#F6E4DF"
LINE_BEIGE = "#E7D8CF"
WARM_GRAY = "#8D817A"


class AITalentPosterExporter:
    """Render a shareable editorial poster as an SVG image."""

    def export(self, report: dict[str, Any], output_path: str | Path) -> Path:
        parsed = AITalentReport.model_validate(report)
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(self._render_svg(parsed), encoding="utf-8")
        return output

    def _render_svg(self, report: AITalentReport) -> str:
        headline_text, mentor_headline = _split_summary(report.shareable_summary or report.title)
        headline_lines = _wrap_lines(headline_text, 18, 3)
        mentor_headline_lines = _wrap_lines(
            mentor_headline or (report.direction_signals[0] if report.direction_signals else "方向仍在形成中"),
            24,
            2,
        )
        quote_lines = _wrap_lines(_quote_excerpt(report.executive_summary), 48, 2)
        signals = report.talent_dimension_tags[:3]
        mentors = report.mentor_roster[:3] or [{"name": "导师名单待生成", "atomic_actions": []}]

        signal_width = 316
        signal_gap = 24
        signal_start_x = 90
        signal_y = 784
        mentor_y = 1096
        move_y = 1400

        signal_cards: list[str] = []
        for index, tag in enumerate(signals):
            x = signal_start_x + index * (signal_width + signal_gap)
            bar_width = max(int((tag.score / 100) * 164), 48)
            title_lines = _wrap_lines(tag.name, 19, 3)
            desc_lines = _wrap_lines(tag.description, 26, 3)
            signal_cards.append(
                f"""
  <rect x="{x}" y="{signal_y}" width="{signal_width}" height="248" rx="30" ry="30" class="signal-card" />
  <rect x="{x + 26}" y="{signal_y + 24}" width="68" height="6" rx="3" ry="3" fill="{HERMES_ORANGE}" />
  <text x="{x + 26}" y="{signal_y + 58}" class="card-kicker">信号 0{index + 1}</text>
  <text x="{x + signal_width - 28}" y="{signal_y + 58}" class="signal-score">{int(tag.score)}</text>
  {_svg_text_block(x + 26, signal_y + 100, "signal-title", title_lines, 28)}
  <rect x="{x + 26}" y="{signal_y + 164}" width="168" height="10" rx="5" ry="5" fill="{LINE_BEIGE}" />
  <rect x="{x + 26}" y="{signal_y + 164}" width="{bar_width}" height="10" rx="5" ry="5" fill="{HERMES_ORANGE}" />
  {_svg_text_block(x + 26, signal_y + 198, "signal-copy", desc_lines, 20)}
"""
            )

        mentor_cards: list[str] = []
        for index, mentor in enumerate(mentors):
            x = signal_start_x + index * (signal_width + signal_gap)
            mentor_name_lines = _wrap_lines(_visible_mentor_name(mentor["name"]), 18, 2)
            rationale_lines = _wrap_lines(_mentor_focus_copy(mentor), 24, 4)
            mentor_cards.append(
                f"""
  <rect x="{x}" y="{mentor_y}" width="{signal_width}" height="222" rx="30" ry="30" class="mentor-card" />
  <rect x="{x}" y="{mentor_y}" width="{signal_width}" height="10" rx="30" ry="30" fill="{HERMES_ORANGE}" />
  <text x="{x + 26}" y="{mentor_y + 42}" class="card-kicker">导师 0{index + 1}</text>
  {_svg_text_block(x + 26, mentor_y + 86, "mentor-name", mentor_name_lines, 26)}
  {_svg_text_block(x + 26, mentor_y + 148, "mentor-copy", rationale_lines, 21)}
"""
            )

        move_cards: list[str] = []
        for index, mentor in enumerate(mentors):
            x = signal_start_x + index * (signal_width + signal_gap)
            action_lines = _wrap_lines(_micro_action((mentor.get("atomic_actions") or ["Move pending"])[0]), 24, 2)
            move_cards.append(
                f"""
  <rect x="{x}" y="{move_y}" width="{signal_width}" height="112" rx="26" ry="26" class="move-card" />
  <text x="{x + 26}" y="{move_y + 40}" class="move-index">0{index + 1}</text>
  <text x="{x + 74}" y="{move_y + 40}" class="move-name">{escape(_display_mentor_name(mentor["name"]))}</text>
  {_svg_text_block(x + 26, move_y + 78, "move-copy", action_lines, 21)}
"""
            )

        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{POSTER_WIDTH}" height="{POSTER_HEIGHT}" viewBox="0 0 {POSTER_WIDTH} {POSTER_HEIGHT}">
  <defs>
    <linearGradient id="hero" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="{DEEP_ORANGE}" />
      <stop offset="100%" stop-color="{HERMES_ORANGE}" />
    </linearGradient>
    <linearGradient id="paper" x1="0" x2="0" y1="0" y2="1">
      <stop offset="0%" stop-color="{POWDER_PINK_WHITE}" />
      <stop offset="100%" stop-color="{WARM_PAPER}" />
    </linearGradient>
  </defs>
  <metadata>{escape(report.shareable_summary)} | {escape(report.executive_summary)} | 天赋信号 | 导师阵容 | 下一步动作 | {' | '.join(escape(mentor.get('name', '')) for mentor in report.mentor_roster[:3])}</metadata>
  <style>
    .kicker {{ font: 600 20px 'Microsoft YaHei', 'PingFang SC', sans-serif; letter-spacing: 0.22em; fill: rgba(255, 245, 243, 0.86); }}
    .headline {{ font: 700 90px 'Songti SC', 'STSong', 'SimSun', serif; fill: {POWDER_PINK_WHITE}; }}
    .hero-secondary {{ font: 400 35px 'Songti SC', 'STSong', 'SimSun', serif; fill: rgba(255, 245, 243, 0.94); }}
    .quote-label {{ font: 700 16px 'Microsoft YaHei', 'PingFang SC', sans-serif; letter-spacing: 0.08em; fill: {HERMES_ORANGE}; }}
    .quote {{ font: 400 28px 'Songti SC', 'STSong', 'SimSun', serif; fill: {ESPRESSO}; }}
    .section {{ font: 700 18px 'Microsoft YaHei', 'PingFang SC', sans-serif; letter-spacing: 0.08em; fill: {HERMES_ORANGE}; }}
    .card-kicker {{ font: 700 14px 'Microsoft YaHei', 'PingFang SC', sans-serif; letter-spacing: 0.08em; fill: {WARM_GRAY}; }}
    .signal-card {{ fill: #FFF8F6; stroke: {LINE_BEIGE}; stroke-width: 1.6; }}
    .signal-title {{ font: 700 29px 'Songti SC', 'STSong', 'SimSun', serif; fill: {INK_BLACK}; }}
    .signal-score {{ font: 700 22px 'Microsoft YaHei', 'PingFang SC', sans-serif; fill: {HERMES_ORANGE}; text-anchor: end; }}
    .signal-copy {{ font: 400 19px 'Microsoft YaHei', 'PingFang SC', sans-serif; fill: #564741; }}
    .mentor-card {{ fill: {SOFT_BLUSH}; stroke: {LINE_BEIGE}; stroke-width: 1.4; }}
    .mentor-name {{ font: 700 30px 'Songti SC', 'STSong', 'SimSun', serif; fill: {INK_BLACK}; }}
    .mentor-copy {{ font: 400 20px 'Microsoft YaHei', 'PingFang SC', sans-serif; fill: {ESPRESSO}; }}
    .move-card {{ fill: #FFF9F7; stroke: {LINE_BEIGE}; stroke-width: 1.4; }}
    .move-index {{ font: 700 18px 'Microsoft YaHei', 'PingFang SC', sans-serif; letter-spacing: 0.08em; fill: {HERMES_ORANGE}; }}
    .move-name {{ font: 700 22px 'Songti SC', 'STSong', 'SimSun', serif; fill: {INK_BLACK}; }}
    .move-copy {{ font: 400 19px 'Microsoft YaHei', 'PingFang SC', sans-serif; fill: {ESPRESSO}; }}
  </style>
  <rect width="100%" height="100%" fill="url(#paper)" />
  <rect x="38" y="34" width="1124" height="1532" rx="40" ry="40" fill="{WARM_PAPER}" stroke="{HERMES_ORANGE}" stroke-width="2.4" />
  <rect x="38" y="34" width="1124" height="566" rx="40" ry="40" fill="url(#hero)" />
  <circle cx="986" cy="198" r="180" fill="#FFFFFF" opacity="0.10" />
  <circle cx="1088" cy="334" r="92" fill="#FEE7D7" opacity="0.18" />
  <circle cx="958" cy="480" r="116" fill="#FFFFFF" opacity="0.06" />
  <path d="M860 44 C1024 198, 1084 378, 1118 596" fill="none" stroke="#FFF5F3" stroke-opacity="0.18" stroke-width="2" />
  <text x="88" y="98" class="kicker">AI TALENT</text>
  {_svg_text_block(88, 218, "headline", headline_lines, 94)}
  {_svg_text_block(88, 440, "hero-secondary", mentor_headline_lines, 42)}
  <rect x="82" y="538" width="1036" height="118" rx="28" ry="28" fill="#FFF8F6" opacity="0.97" />
  <text x="116" y="576" class="quote-label">这份报告的判断</text>
  {_svg_text_block(116, 612, "quote", quote_lines, 30)}
  <text x="90" y="736" class="section">天赋信号</text>
  {''.join(signal_cards)}
  <text x="90" y="1060" class="section">导师阵容</text>
  {''.join(mentor_cards)}
  <text x="90" y="1358" class="section">下一步动作</text>
  {''.join(move_cards)}
</svg>
"""


def export_report_poster_from_payload(payload: dict[str, Any], output_path: str | Path) -> Path:
    exporter = AITalentPosterExporter()
    report_data = payload.get("report", payload)
    return exporter.export(report_data, output_path)


def _wrap_lines(text: str, limit: int, max_lines: int) -> list[str]:
    if " " not in text:
        lines = [text[index : index + limit] for index in range(0, len(text), limit)]
        lines = lines[:max_lines]
        if lines and len(text) > limit * max_lines:
            lines[-1] = lines[-1][: max(limit - 1, 1)].rstrip("，。；： ") + "…"
        return [escape(line) for line in lines or [""]]
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if len(candidate) <= limit:
            current = candidate
            continue
        lines.append(current)
        current = word
        if len(lines) == max_lines - 1:
            break
    if len(lines) < max_lines:
        remaining = [current]
        used_words = sum(len(line.split()) for line in lines) + len(current.split())
        tail_words = words[used_words:]
        if tail_words:
            remaining[0] = f"{remaining[0]} {' '.join(tail_words)}"
        lines.extend(remaining)
    lines = lines[:max_lines]
    if len(lines[-1]) > limit:
        lines[-1] = lines[-1][: limit - 3].rstrip(" ,.;:-") + "..."
    return [escape(line) for line in lines]


def _split_summary(summary: str) -> tuple[str, str]:
    normalized = summary.replace("。", ".")
    parts = [part.strip() for part in normalized.split(".") if part.strip()]
    if len(parts) >= 2:
        return f"{parts[0]}。", f"{parts[1]}。"
    if "，" in summary:
        first, second = summary.split("，", 1)
        return f"{first}。", second.strip()
    return summary, ""


def _display_mentor_name(name: str) -> str:
    if "(" in name and ")" in name:
        inner = name.split("(", 1)[1].split(")", 1)[0].strip()
        if inner:
            return inner
    return name.strip()


def _mentor_focus_copy(mentor: dict[str, Any]) -> str:
    rationale = mentor.get("rationale", "").strip()
    for marker in ("放大成",):
        if marker in rationale:
            phrase = rationale.split(marker, 1)[1].strip().strip("。")
            return f"把你的优势继续放大成{phrase}。"
    grounding = mentor.get("grounding_signals", [])
    if grounding:
        return f"适合把{grounding[0]}继续扩成更高杠杆的职业标准。"
    return "适合帮你校准下一阶段的方向。"


def _visible_mentor_name(name: str) -> str:
    if "(" in name and ")" in name:
        inner = name.split("(", 1)[1].split(")", 1)[0].strip()
        if inner:
            return inner
    return name


def _micro_action(text: str) -> str:
    cleaned = text.strip().rstrip(".。")
    for delimiter in ("，再", "，然后", "，并", ", then ", " and "):
        if delimiter in cleaned:
            cleaned = cleaned.split(delimiter, 1)[0]
    if len(cleaned) > 22:
        cleaned = cleaned[:22].rstrip("，。；： ") + "…"
    return cleaned


def _quote_excerpt(text: str) -> str:
    cleaned = text.strip().rstrip(".。")
    if "。 " in cleaned:
        first, second = cleaned.split("。 ", 1)
        merged = f"{first}。{second}"
        return merged if len(merged) <= 124 else first
    if "。" in cleaned:
        first, second = cleaned.split("。", 1)
        merged = f"{first}。{second}"
        return merged if len(merged) <= 124 else first
    if ". " in cleaned:
        first, second = cleaned.split(". ", 1)
        merged = f"{first}. {second}"
        return merged if len(merged) <= 124 else first
    return cleaned


def _svg_text_block(x: int, y: int, class_name: str, lines: list[str], line_height: int) -> str:
    tspans = "".join(
        f'<tspan x="{x}" dy="{0 if index == 0 else line_height}">{line}</tspan>'
        for index, line in enumerate(lines)
    )
    return f'<text x="{x}" y="{y}" class="{class_name}">{tspans}</text>'
