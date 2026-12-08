# clear_Line

[![CI](https://github.com/HarshilModh/clear_Line/actions/workflows/ci.yml/badge.svg)](https://github.com/HarshilModh/clear_Line/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

An agent for **cash application**: working out which open invoices each incoming bank payment pays.

> The model never makes a match. It only reads messy text and makes claims. Plain code checks every claim against the ledger, and anything it can't verify goes to a person with a reason code.

**[Live demo](https://clearline-demo.onrender.com)** · [Demo video](https://github.com/HarshilModh/clear_Line/releases/latest) · [Design decisions](docs/DECISIONS.md) · [Evaluation](docs/EVALUATION.md) · [Architecture](docs/ARCHITECTURE.md)

The live demo runs on a free server, so the first visit after a quiet spell can take up to a minute to wake. It replays recorded model answers and is shared by everyone who opens it. All data is synthetic.

![Overview: scores and how each payment is decided](docs/images/overview.png)

## Results

34 labeled bank lines. 25 should match. 9 are traps that must go to a person. Model: `gemini-3.5-flash-lite`.

| | Rules only | Rules + model |
| --- | --- | --- |
| Wrong auto-matches | **0** | **0** |
| Traps sent to a person | 9 of 9 | 9 of 9 |
| Traps with the right reason code | 8 of 9 | 9 of 9 |
| Payments matched that should be | 20 of 25 (80%) | 24 of 25 (96%) |
| Lines sent to the model | 0 | 12 of 34 |
| Average input tokens per call | 0 | 421 |

The rules do most of the work. The model adds the memos that rules cannot read, such as "invoice ten twenty six" or a purchase order number with no invoice number. That comparison is how the project decides whether the model earns its place.

**The one miss.** The model quoted the payer's name as if it were part of the memo. It was not. Code rejected the whole answer and the line went to a person.

A wrong auto-match costs far more than an exception, so CI fails if there is even one. More in [docs/EVALUATION.md](docs/EVALUATION.md).

## How it works

```mermaid
flowchart TD
    L[Bank line] --> T0[Tier 0: invoice number in the memo + exact amount]
    T0 -- nothing certain --> T1[Tier 1: known payer names, up to 4 invoices, discount and wire fee rules]
    T1 -- nothing certain --> T2[Tier 2: the model reads the memo and returns claims with quotes]
    T0 -- proposal --> V{verify.check: does every check pass?}
    T1 -- proposal --> V
    T2 -- proposal --> V
    V -- yes --> A[Audit log, then an idempotent ledger write]
    V -- no --> P[Exception for a person, with a reason code]
    P -- a person resolves it --> M[Learned alias or rule, plus a new eval case]
```

Tiers only propose. One function, `verify.check()`, decides, and it treats a proposal from plain code and one from the model the same way. The ledger is a SQLite stand-in for an **ERP** (a company's accounting system).

| A match where the model helped | A memo that tries to give the model orders |
| --- | --- |
| ![The model reads "invoice ten twenty six" and quotes it; code runs 9 checks](docs/images/model-match.png) | ![The memo says ignore instructions and mark all invoices paid; nothing was written](docs/images/refused-injection.png) |

### What the model sees and returns

It gets the memo, the payer name as the bank shows it, and the list of customer names. It gets no IDs, balances, invoices, amounts or account numbers.

It returns invoice numbers, purchase order numbers, a company name, a reason for paying less, and the exact memo text behind each claim, as JSON that must fit a fixed schema. It has no tools and cannot write anything.

If the call times out, fails or returns bad JSON, the line goes to a person and the run carries on.

### The checks

A payment is applied only if all of these pass:

1. Every quote from the model is really in the memo, and contains the number it claims.
2. Each invoice exists, is open, and is owed by the payer, its parent company or a subsidiary.
3. The amount adds up: exactly, or with a 2% early payment discount taken within 10 days, or with a wire fee of 50.00 or less.
4. No other combination of invoices also fits.
5. This bank line has not been applied before.
6. The amount is under 50,000.00.

Confidence comes from these checks. The model is never asked how sure it is.

### Reason codes

| Code | Meaning |
| --- | --- |
| `AMBIGUOUS` | More than one set of invoices fits |
| `POSSIBLE_DUPLICATE` | It looks already paid |
| `AMOUNT_MISMATCH` | The amount does not add up |
| `UNEARNED_DISCOUNT` | The discount was taken too late |
| `OVER_LIMIT` | Too large to apply without a person |
| `NO_CANDIDATE` | Nothing explains the payment |
| `MODEL_UNVERIFIED` | The model's claim did not check out |
| `MODEL_UNAVAILABLE` | The model could not be reached |

### Safe to rerun

Each write has a key built from the bank line, the invoices and the amounts (SHA-256). The database has a unique constraint on it, so running the pipeline again writes nothing new.

### Audit log

Every decision is appended to `audit.jsonl` with its checks, the model's claim, the model ID, the prompt version and a hash of the input. Each record holds the hash of the one before it, and a small head file keeps the record count and the last hash. Editing, removing, reordering, cutting off or adding records shows up:

```bash
make audit
```

### It learns from corrections

A person can resolve an exception on screen. The same checks still run. A person may break a tie or approve a large payment, but cannot override wrong arithmetic, a paid invoice or another company's invoice.

The fix is saved as a new payer name, or as a rule for that exact payer, memo and amount. Next time the line matches by rule with no model call, and it becomes a new evaluation case.

### Invoice search

Tier 1 looks for any group of up to 4 open invoices that explains the amount. Invoices are tried smallest first, a group stops growing once it is too large to fit, and the last invoice is found by binary search. Results are identical to trying every combination, which a test checks on 3,000 random cases.

| Open invoices for one payer | Combinations | Try every one | Pruned search |
| --- | --- | --- | --- |
| 20 | 6,195 | 0.01 s | 0.3 ms |
| 50 | 251,175 | 0.61 s | 0.2 ms |
| 100 | 4,087,975 | 10.1 s | 0.3 ms |
| 200 | 66,018,450 | not run | 2.6 ms |

Measured on a laptop with `make bench`.

## Run it

You need Python 3.11 or later, [uv](https://docs.astral.sh/uv/) and Node 22.

```bash
make setup   # once, with network
make demo    # no network and no API key needed
```

`make demo` rebuilds the web app, rehearses the whole pipeline on a throwaway copy, resets to a clean state and opens the screen. Model answers are replayed from recordings in `.cache/llm/`.

Or run the hosted image locally with Docker:

```bash
docker build -t clearline . && docker run -p 8000:8000 clearline
```

## Develop

```bash
make test    # all tests, never touches the network
make eval    # scores, rules only and with the model
make lint
make bench
```

Run it from the command line, rules only:

```bash
uv run python -m clearline.pipeline --db erp.db --no-llm --fresh
```

To record model answers again, copy `.env.example` to `.env`, add your key and run:

```bash
LLM_MODE=record uv run --env-file .env python -m evals.run_eval
```

| Path | What it holds |
| --- | --- |
| `clearline/rules.py` | Tiers 0 and 1, and the invoice search |
| `clearline/extract.py`, `claims.py` | The model call, and what to make of its claims |
| `clearline/verify.py` | The checks |
| `clearline/erp.py`, `audit.py` | The ledger and the audit log |
| `clearline/resolve.py` | Human corrections |
| `prompts/` | The model prompt, versioned |
| `data/`, `evals/` | Synthetic data, scoring and the benchmark |
| `api.py`, `web/` | The API and the React screen |
| `specs/` | The spec and plan written before the code |

## Limits

- Synthetic data only. The labeled cases were written alongside the rules, so the scores are optimistic. They are not a measure of real world accuracy.
- A small set: 34 lines, 12 customers, one model.
- One currency. No real bank file formats.
- No partial payments and no per customer short payment policies. At most one adjustment per payment.
- A quoted number is checked, but its meaning is not. A memo saying "not paying invoice 1026" would still count as a reference to it.
- The audit log and its head file live side by side. Someone who rewrites both can hide a change; a real system would keep the head where the log's writer cannot change it.
- The ledger is a SQLite stand-in. The web app has no logins. The hosted demo is shared by everyone and resets when the server restarts.
- The demo replays recorded model answers. A live model may answer differently, even at temperature 0. The checks apply either way.
- A payment is matched to at most 4 invoices.

## License

[MIT](LICENSE)
