# Quickstart: how to check the feature works

Commands exist once the matching tasks in [tasks.md](tasks.md) are done.

## Setup

```bash
uv sync
```

```bash
uv run python data/generate.py
```

## Checks

| Check | Command | Expected |
| --- | --- | --- |
| Tests | `uv run pytest` | All pass, no network |
| Rules only | `uv run python -m clearline.pipeline --db erp.db --no-llm --fresh` | Traps are exceptions |
| Rerun | `uv run python -m clearline.pipeline --db erp.db` | 0 new writes |
| Audit chain | `uv run python -m clearline.audit audit.jsonl` | Intact, or the first bad line |
| Evaluation | `uv run python evals/run_eval.py` | 0 wrong auto-matches in both modes |
| Correction | `uv run python -m clearline.resolve <txn> --invoice <id> --customer <id>` | Next clean run matches by rule |
| Offline demo | `LLM_MODE=replay uv run python demo.py` | Runs with Wi-Fi off |

## Web UI

Build once (needs network for the first install), then run offline:

```bash
npm --prefix web install
```

```bash
npm --prefix web run build
```

```bash
uv run uvicorn api:app --host 127.0.0.1 --port 8000
```

## Recording model answers (needs network, done once)

Copy `.env.example` to `.env` and fill in the key, then:

```bash
LLM_MODE=record uv run --env-file .env python -m clearline.pipeline --db erp.db --fresh
```
