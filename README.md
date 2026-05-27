# AlphaForge Local

AlphaForge Local is a local-first AI hedge fund operating system prototype. It demonstrates the smallest useful loop of an AI investment committee:

```text
question -> plan -> market context -> multi-agent analysis -> risk challenge -> decision -> report
```

The current build uses only the Python standard library for the backend and plain HTML/CSS/JavaScript for the frontend, so it can run without downloading packages. The architecture leaves clear seams for FastAPI, Next.js, vector stores, and local LLM runtimes such as Ollama or LM Studio.

## Data

The app now prefers real data and only falls back to demo snapshots when live sources fail.

- Market data: Yahoo Finance chart API, daily bars, no package dependency.
- Fundamentals: SEC companyfacts for supported US equities.
- Fallback: `data/samples/market_snapshots.json`.
- Explicit gaps: sentiment, short interest, and institutional flow are marked as unavailable unless a future licensed data source is added.

Force demo mode:

```powershell
$env:ALPHAFORGE_DATA_MODE="demo"
python scripts/start_server.py
```

## Local LLM

The deterministic finance engine runs without a model. To let a local Ollama model review the generated report:

```powershell
$env:OLLAMA_BASE_URL="http://127.0.0.1:11434"
$env:ALPHAFORGE_LLM_MODEL="qwen2.5:7b"
$env:ALPHAFORGE_ENABLE_LLM="1"
python scripts/start_server.py
```

The LLM is constrained to review the report; it is not allowed to invent market facts.

## Run

```powershell
python scripts/start_server.py
```

Open:

```text
http://127.0.0.1:8765
```

Audit endpoint:

```text
http://127.0.0.1:8765/api/audit?symbol=TSLA&query=分析%20TSLA%20未来半年走势
```

Stop:

```powershell
python scripts/stop_server.py
```

## Scope

This is a research and decision-support prototype, not investment advice and not an automated trading system. Market data under `data/samples` is demo data for product validation.

## License

PolyForm Noncommercial License 1.0.0. Commercial use is not permitted without a separate commercial license from the author.

Required Notice: Copyright (c) 2026 hardtohard (https://github.com/hardtohard)

## Project Memory

- Data audit workflow: `docs/DATA_AUDIT.md`
- Git workflow: `docs/GIT_WORKFLOW.md`
