from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .talent_taxonomy import canonicalize_talent_list


def load_mentor_library(path: str | Path | None = None) -> list[dict[str, Any]]:
    mentors_path = Path(path) if path else Path(__file__).resolve().parent.parent / "mentors.json"
    if not mentors_path.exists():
        return []
    mentors = json.loads(mentors_path.read_text(encoding="utf-8"))
    normalized: list[dict[str, Any]] = []
    for mentor in mentors:
        record = deepcopy(mentor)
        matching_profile = record.get("matching_profile", {})
        if isinstance(matching_profile, dict):
            primary_talents = matching_profile.get("primary_talents", [])
            matching_profile["primary_talents"] = canonicalize_talent_list(primary_talents, limit=3)
        normalized.append(record)
    return normalized
