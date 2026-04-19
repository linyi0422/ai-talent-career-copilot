# Legacy Notes

The previous mainline implementation centered on large monolith files such as:

- `profile_agent.py`
- `product_workflow.py`
- `product_report.py`
- `pdf_export.py`
- `evaluator.py`

Those entrypoints were removed from the main package during the graph-first refactor.

Their responsibilities now live here:

- `profile_agent.py` -> `ai_talent/graphs/profile_interview.py` and `ai_talent/schemas/profile.py`
- `product_workflow.py` -> `ai_talent/graphs/talent_workflow.py` and `ai_talent/schemas/workflow.py`
- `product_report.py` -> `ai_talent/reporting/assembler.py` and `ai_talent/schemas/report.py`
- `pdf_export.py` -> `ai_talent/reporting/pdf.py`
- `evaluator.py` -> `ai_talent/eval/health.py`
- `trace_recorder.py` / `trace_store.py` -> `ai_talent/services/trace_recorder.py` and `ai_talent/services/trace_store.py`

If you need the exact historical implementations, use git history rather than re-introducing the old files as active entrypoints.
