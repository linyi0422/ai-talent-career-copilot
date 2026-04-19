# AI-Talent Repository Instructions

Follow the workspace contract in `AGENTS.md`.

Key constraints:

- Keep generated artifacts in `.tmp/`, `output_tmp/`, or `output/`.
- Do not modify or delete `tests/visual/baseline/` unless the user explicitly accepts a new visual baseline.
- Use `python -m ai_talent workspace doctor` before handoff when the workspace looks dirty.
- Use `python -m ai_talent workspace clean --apply` only for allowlisted generated files.
- Run `python -m pytest tests -q` after code changes.
