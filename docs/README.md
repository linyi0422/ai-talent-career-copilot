# Documentation Map

This directory is organized by decision type so agent sessions can load only the context they need.

## Engineering

Use `engineering/` for the active product contract, architecture, and acceptance rules.

- `engineering/ai-talent-evaluation-plan.md`: source of truth for product I/O and T1-T13 evaluation.
- `engineering/acceptance.md`: concise acceptance baseline.
- `engineering/architecture.md`: graph-first code structure and layer boundaries.

## Handoff

Use `handoff/` for high-density session transfer notes. A new agent session should prefer these files over full chat history.

- `handoff/deepseek-session-handoff.md`: current DeepSeek integration state, blocker, commands, and acceptance criteria.

## Product

Use `product/` for product intent, design direction, and prototype planning.

- `product/PRD.md`: aspirational product requirements and future-facing scope.
- `product/DESIGN.md`: visual direction and brand system notes.
- `product/plan.md`: 0-1 prototype implementation plan.

## Visual

Use `visual/` for rendering and visual regression operations.

- `visual/visual-regression.md`: snapshot rendering, review, and baseline acceptance flow.
