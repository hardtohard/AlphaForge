# Git Workflow

Use Git as the project memory. Keep work easy to review, bisect, and upload to GitHub.

## Branches

Use task branches with the `codex/` prefix:

```text
codex/data-audit-traceability
codex/live-data-connectors
codex/local-llm-review
```

## Commit Style

Keep commits small enough to explain in one sentence:

```text
feat: add auditable live data layer
feat: add investment committee UI
fix: correct market metric calculation
docs: describe data audit workflow
```

## Before Commit

Run:

```powershell
python -m unittest discover -s tests
python -m py_compile apps\api\server.py workflows\investment_research\workflow.py
```

Check:

```powershell
git status --short
```

## GitHub Prep

Before pushing:

- Do not commit generated logs, PID files, screenshots, or `__pycache__`.
- Keep sample data small and clearly marked.
- Do not commit API keys or licensed datasets.
- Document every external data source in `README.md` or `docs/DATA_AUDIT.md`.

