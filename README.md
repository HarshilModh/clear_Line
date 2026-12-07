# clear_Line

A small agent for **cash application**: working out which open invoices each incoming bank payment pays.

One rule shapes the design:

> The model never makes a match. It only reads messy text and makes claims. Plain code checks every claim against the ledger, and anything it can't verify goes to a person with a reason code.

All data is synthetic.

## Results

34 labeled bank lines. 25 should match. 9 are traps that must go to a person. Model: `gemini-3.5-flash-lite`.

| | Rules only | Rules + model |
| --- | --- | --- |
| Wrong auto-matches | 0 | 0 |
| Traps sent to a person | 9 of 9 | 9 of 9 |
| Traps with the right reason code | 8 of 9 | 9 of 9 |
| Payments matched that should be | 20 of 25 (80%) | 24 of 25 (96%) |
| Lines sent to the model | 0 | 12 of 34 |
| Average input tokens per call | 0 | 421 |

The rules do most of the work. The model adds the memos that rules cannot read, such as "invoice ten twenty six" or a purchase order number with no invoice number.

**The one miss.** The model quoted the payer's name as if it were part of the memo. It was not. Code rejected the answer and the line went to a person.

A wrong auto-match costs far more than an exception, so the test suite fails if there is even one.

## Run it

You need Python 3.11 or later, [uv](https://docs.astral.sh/uv/) and Node 22.

Set up once, with network:

```bash
uv sync
```

```bash
npm --prefix web install
```

Then start the demo. This needs no network and no API key:

```bash
uv run --offline python demo.py
```

It rebuilds the web app, rehearses the whole pipeline on a throwaway copy, resets to a clean state and opens the screen. Model answers are replayed from recordings in `.cache/llm/`.

## How it works

```
bank line
  -> Tier 0: invoice number in the memo and the exact amount
  -> Tier 1: known payer names, combinations of up to 4 invoices, discount and fee rules
  -> Tier 2: the model reads the memo and returns claims
every tier -> verify.py (the same checks for all) -> apply, or send to a person
every decision -> hash-chained audit log, then an idempotent write to the ledger
```

Tiers only propose. One function, `verify.check()`, decides. The ledger is a SQLite stand-in for an **ERP** (a company's accounting system).

### What the model sees and returns

It gets the memo, the payer name as the bank shows it, and the list of customer names. It gets no IDs, balances, invoices, amounts or account numbers.

It returns invoice numbers, purchase order numbers, a company name, a reason for paying less, and the exact memo text behind each claim. It has no tools and cannot write anything.

If the call times out, fails or returns bad JSON, the line goes to a person.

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

Each write has a key built from the bank line, invoices and amounts. The database refuses the same key twice. Running the pipeline again writes nothing.

### Audit log

Every decision is appended to `audit.jsonl` with its checks, the model's claim, the model ID, the prompt version and a hash of the input. Each record also holds the hash of the one before it, so an edit shows up:

```bash
uv run python -m clearline.audit audit.jsonl
```

### It learns from corrections

A person can resolve an exception on screen. The same checks still run. A person may break a tie or approve a large payment, but cannot override wrong arithmetic, a paid invoice or another company's invoice.

The fix is saved as a new payer name, or as a rule for that exact payer, memo and amount. Next time the line matches with no model call, and it becomes a new evaluation case.

## Limits

- Synthetic data only. The labeled cases were written alongside the rules, so the scores are optimistic. They are not a measure of real world accuracy.
- A small set: 34 lines, 12 customers, one model.
- One currency. No real bank file formats.
- No partial payments and no per customer short payment policies. At most one adjustment per payment.
- A quoted number is checked, but its meaning is not. A memo saying "not paying invoice 1026" would still count as a reference to it.
- The audit chain cannot see records cut from the end, or a whole file rebuilt from scratch.
- The ledger is a SQLite stand-in. The web app has no logins and listens only on your own machine.
- The demo replays recorded model answers. A live model may answer differently, even at temperature 0. The checks apply either way.
- Subset search covers at most 4 invoices per payment.

## Develop

Tests never use the network:

```bash
uv run pytest
```

Score the matcher:

```bash
uv run python evals/run_eval.py
```

Run it from the command line, rules only:

```bash
uv run python -m clearline.pipeline --db erp.db --no-llm --fresh
```

To record model answers again, copy `.env.example` to `.env`, add your key and run:

```bash
LLM_MODE=record uv run --env-file .env python evals/run_eval.py
```

Cases written by hand go in `evals/holdout.json` and are scored as their own row. The format is at the top of `evals/run_eval.py`.

| Path | What it holds |
| --- | --- |
| `clearline/rules.py` | Tiers 0 and 1 |
| `clearline/extract.py`, `claims.py` | The model call and what to make of its claims |
| `clearline/verify.py` | The checks |
| `clearline/erp.py`, `audit.py` | The ledger and the audit log |
| `clearline/resolve.py` | Human corrections |
| `prompts/` | The model prompt |
| `data/`, `evals/` | Synthetic data and scoring |
| `api.py`, `web/` | The local API and the React screen |
