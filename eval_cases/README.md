# Eval Case Map

Eval cases are grouped by the decision they support. Keep new cases in the narrowest matching folder instead of adding more root-level JSON files.

## Pipeline

- `pipeline/workflow_cases.json`: answers-driven workflow happy paths.
- `pipeline/full_pipeline_cases.json`: end-to-end answer-to-report workflow smoke cases.
- `pipeline/product_workflow_cases.json`: profile-packet-driven workflow-only cases.

## Mentor

- `mentor/mentor_matching_cases.json`: strict mentor ordering, grounding, rationale, and anti-match regression.

## Interview

- `interview/multi_turn_drift_cases.json`: multi-turn interview drift, contradiction, and distractor cases.

## DeepSeek

- `deepseek/deepseek_smoke_cases.json`: online provider smoke cases. These require local credentials and should stay fail-visible without silent fallback.
