# Tasks: Cash Application Agent

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
`TECHNICAL_PLAN.md` (section numbers below)

**Tests**: Required. Each phase ends with passing tests and a commit.

**[P]** means it can be done in parallel with its neighbors.

## Phase 1: Setup

- [X] T001 Create `pyproject.toml`, `config.py`, `.gitignore` and package folders
- [X] T002 Add pydantic models in `clearline/models.py` (section 3)
- [X] T003 Write seeded scenario generator in `data/generate.py` writing the CSVs,
  `data/aliases.json` and `data/labels.json` with 34 labels (section 13)

## Phase 2: Foundation

- [X] T004 [P] Mock ERP with idempotent `apply()` in `clearline/erp.py` (section 4)
- [X] T005 [P] Customer resolution in `clearline/customers.py` with `tests/test_customers.py`
  (section 5)

**Checkpoint**: data generates and the ledger seeds. Commit.

## Phase 3: US1 Match or escalate (P1, minimum demo)

- [X] T006 [US1] Tiers 0 and 1 with near misses in `clearline/rules.py` (section 6)
- [X] T007 [US1] Rule tests in `tests/test_rules.py` (section 15)
- [X] T008 [US1] The checks in `clearline/verify.py` with `tests/test_verify.py` (section 9)
- [X] T009 [US1] Per-line orchestration, reason priority, `--no-llm` and rich table in
  `clearline/pipeline.py` (section 10)

**Checkpoint**: rules-only run escalates all 9 traps. Commit.

## Phase 4: US2 Model extraction (P1)

- [X] T010 [P] [US2] Prompt in `prompts/extract_v1.md` (section 7)
- [X] T011 [P] [US2] Record, replay and live cache in `clearline/cache.py` (section 8)
- [X] T012 [US2] Gemini JSON schema call and claim to candidate in `clearline/extract.py`
  (section 7, spec FR-004)
- [X] T013 [US2] Mocked tests in `tests/test_extract.py`, including the payload content test
- [X] T014 [US2] Wire tier 2 into `clearline/pipeline.py` and record `.cache/llm/` once

**Checkpoint**: messy memos match at tier 2 in replay mode. Commit.

## Phase 5: US4 Rerun safety and audit (P2, built before the evaluation)

- [X] T015 [P] [US4] Hash chain and `verify_chain()` in `clearline/audit.py` (section 11)
- [X] T016 [US4] Append every decision from `clearline/pipeline.py`
- [X] T017 [P] [US4] `tests/test_idempotency.py` and `tests/test_audit_chain.py`

**Checkpoint**: second run writes nothing. Commit.

## Phase 6: US3 Evaluation (P1)

- [X] T018 [US3] Metrics, ablation (same run with and without the model) and `evals/results.md`
  in `evals/run_eval.py` (section 14)
- [X] T019 [US3] Zero wrong match and all traps gate in `tests/test_eval_gate.py`
- [ ] T020 [US3] Owner writes about 5 cases by hand in `evals/holdout.json`. No rule tuning to them

**Checkpoint**: eval table prints and the gate passes. Commit.

## Phase 7: US5 Corrections (P2)

- [X] T021 [US5] `clearline/resolve.py` writing `data/aliases.json`,
  `data/learned_rules.json` and `evals/learned.json` (section 12)
- [X] T022 [US5] `tests/test_resolve.py`: resolve, rerun, tier 1 with no model call

**Checkpoint**: the correction loop works end to end. Commit.

## Phase 8: US6 Demo and polish (P3)

- [ ] T023 [US6] `demo.py` running offline from a clean state, including reset of learned aliases
- [ ] T024 [US6] `README.md` with architecture, results table and honest limits (include: a quoted number is
  checked, its meaning is not, so "not paying invoice 1026" would pass; the audit
  chain cannot see records cut from the end)
- [ ] T025 [US6] Owner rehearses with Wi-Fi off, records a 60 second backup video, pushes to GitHub

## Phase 9: US7 Web UI (P1, do this before Phase 8: the demo is shown in the web app only)

- [X] T026 [US7] Local API in `api.py` with `tests/test_api.py` (section 12b)
- [X] T027 [US7] React app in `web/`: dashboard with eval table, decision detail, exception queue
  with resolve, run and reset buttons
- [ ] T028 [US7] Serve `web/dist` from `api.py` and check it with Wi-Fi off (served, and every
  request stays on localhost; the owner still has to try it with Wi-Fi off)

## Dependencies

Phases run in order. US1 alone is a working demo without a model. US3 needs US1 and US2. If the Gemini
key is not ready, do every task except the recording step in T014 and record later.

## If behind

Cut README polish first, then the backup video. Never cut T026 to T028, T017 idempotency, T019 or T021.
