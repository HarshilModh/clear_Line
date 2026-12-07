# Implementation Plan: Cash Application Agent

**Branch**: `001-cash-application` (work stays on `main`) | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

## Summary

Every tier proposes a candidate match and one shared `verify.check()` decides. Tiers never write
directly. The full design is in [TECHNICAL_PLAN.md](../../TECHNICAL_PLAN.md). This plan does not
copy it, so the two cannot drift. Choices made where documents disagree are in
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.11+, managed with uv

**Primary Dependencies**: pydantic v2, rapidfuzz, google-genai (Gemini API), rich, FastAPI, uvicorn, React with TypeScript and Vite

**Storage**: SQLite mock ERP (the accounting system of record), JSONL audit log, JSON file cache

**Testing**: pytest, no network

**Target Platform**: macOS laptop, offline at the venue

**Project Type**: CLI and library, plus a small web UI (React) over a local API

**Constraints**: money in integer cents; demo Monday 2026-12-07 at 18:00

**Scale/Scope**: 12 customers, about 45 invoices, 34 labeled cases plus about 5 holdout cases

## Constitution Check

| Principle | How the design meets it | Status |
| --- | --- | --- |
| I. Model never matches | Claims are turned into candidates by code | Pass |
| II. One gate | `verify.check()` runs for tiers 0, 1 and 2 | Pass |
| III. No wrong matches | `test_eval_gate.py`; model failure fails closed | Pass |
| IV. Idempotent and audited | Unique key on `decisions`; hash-chained log | Pass |
| V. Minimum model input | Payload has three fields, tested in `test_extract.py` | Pass |
| VI. Simple and offline | Replay cache is the default mode | Pass |

## Project Structure

### Documentation (this feature)

```text
specs/001-cash-application/
├── spec.md
├── plan.md
├── research.md
├── quickstart.md
├── tasks.md
└── checklists/requirements.md
```

Data models and the schema are in `TECHNICAL_PLAN.md` sections 3 and 4. The model claim schema is
section 7. Command line shapes are sections 10 and 12. API routes are section 12b. No separate `data-model.md` or `contracts/`.

### Source Code (repository root)

```text
config.py
demo.py
data/        generate.py, CSVs, labels.json, aliases.json, learned_rules.json
clearline/   models, loaders, erp, customers, rules, claims, verify, pipeline, extract, cache, audit, resolve
prompts/     extract_v1.md
evals/       run_eval.py, holdout.json, learned.json
tests/       helpers, fakes, test_generate, test_erp, test_customers, test_rules, test_verify, test_pipeline, test_extract, test_idempotency,
             test_audit_chain, test_resolve, test_eval_gate, test_api, test_demo
.cache/llm/  recorded model answers, committed
api.py       local API for the UI
web/         React UI
```

**Structure Decision**: The project brief's layout plus the extra files from `TECHNICAL_PLAN.md`
(`customers.py`, `cache.py`, `test_extract.py`, `learned.json`).

## Complexity Tracking

No violations.
