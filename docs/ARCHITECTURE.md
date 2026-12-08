# Architecture

## One bank line, start to finish

1. **Who paid.** `customers.resolve()` matches the bank's payer name to one customer, by exact alias or a fuzzy match that must be clearly ahead of the runner-up (rapidfuzz). The candidate pool is that customer, its parent and its subsidiaries. No clear match means `NO_CANDIDATE`, with no model call.
2. **Learned rule.** If a person settled this exact payer, memo and amount before, propose their invoices.
3. **Tier 0.** Invoice numbers found in the memo by regex, with an exact amount.
4. **Tier 1.** Every group of up to 4 open invoices that explains the amount, exactly or with one allowed adjustment (early payment discount inside the window, or a wire fee up to 50.00). One answer is proposed. Several means `AMBIGUOUS`.
5. **Tier 2.** Only if tiers 0 and 1 found nothing certain. The model gets the memo, the payer name and the customer names, and returns claims with quotes. `claims.py` turns the claims that hold up into a proposal.
6. **Verify.** `verify.check()` runs every check on the proposal and returns each as pass or fail with a reason. Any fail makes the line an exception.
7. **Record, then write.** The decision goes to the audit log first. Then a match is written to the ledger with its idempotency key, or an exception is opened for a person.

```mermaid
sequenceDiagram
    participant P as pipeline.decide
    participant R as rules.py
    participant M as extract.py (Gemini)
    participant V as verify.py
    participant A as audit.py
    participant E as erp.py (SQLite)
    P->>R: tier 0, then tier 1
    alt no certain answer
        P->>M: memo, payer name, customer names
        M-->>P: claims + quotes (or fail closed)
    end
    P->>V: one proposal
    V-->>P: checks, each pass or fail
    P->>A: append decision (hash chained)
    alt every check passed
        P->>E: apply, keyed by SHA-256
    else
        P->>E: open exception with reason code
    end
```

## Modules

| Module | Job | Writes? |
| --- | --- | --- |
| `models.py` | Pydantic models for every boundary: bank line, invoice, claim, candidate, check, decision | No |
| `customers.py` | Payer name to customer, and the parent and subsidiary group | No |
| `rules.py` | Tiers 0 and 1, the amount arithmetic, the pruned invoice search | No |
| `extract.py`, `cache.py` | The Gemini call with a JSON schema, record and replay | Cache only |
| `claims.py` | Which claims hold up, and what they propose | No |
| `verify.py` | The checks. The only place a match is allowed | No |
| `pipeline.py` | Runs each line through the tiers and records the result | Through `audit` and `erp` |
| `audit.py` | Append-only, hash-chained log and its head file | Yes |
| `erp.py` | SQLite stand-in for the accounting system, idempotent writes | Yes |
| `resolve.py` | A person resolves an exception, and the system learns from it | Yes |

## Storage

The ledger is SQLite with five tables: `customers`, `invoices`, `decisions` (one row per applied bank line, keyed by the idempotency key), `applications` (how much of each invoice was paid, and any adjustment) and `exceptions` (open items with their reason and checks).

Learned fixes live in `data/aliases.json` and `data/learned_rules.json`, and learned evaluation cases in `evals/learned.json`.

## Web app

`api.py` is a thin FastAPI layer. It holds no matching logic and calls the same functions as the command line. The React and TypeScript screen in `web/` shows the scores, every bank line with its checks, and the exception queue.

| Endpoint | Does |
| --- | --- |
| `GET /api/summary` | Counts, audit chain status, model mode |
| `GET /api/decisions`, `/api/decisions/{id}` | Every line, or one with its checks and claim |
| `GET /api/exceptions` | Lines waiting for a person |
| `POST /api/exceptions/{id}/resolve` | A person picks the customer and invoices |
| `POST /api/run` | Run the pipeline, optionally on a fresh ledger |
| `POST /api/reset` | Clean ledger, nothing learned; the old audit log is kept |
| `GET /api/eval` | The evaluation, always from recorded answers |

POST requests must be JSON, so another website cannot press the buttons. By default the API answers only on this machine. The hosted demo names its address through `CLEARLINE_HOSTS` or Render's own hostname.

## Hosted demo

The `Dockerfile` builds the web app with Node, installs the Python dependencies with uv, runs the pipeline once so the first screen shows results, then starts uvicorn. It replays recorded answers only and holds no API key. It runs on Render's free plan, so it sleeps when idle and its data resets on restart.

## Tests

`make test` runs about 250 tests with no network. The model is replaced by fakes or recorded answers. Highlights:

- `test_eval_gate.py`: zero wrong auto-matches, all traps escalated.
- `test_idempotency.py`: running everything twice writes nothing new.
- `test_audit_chain.py`: edits, removals, swaps, cut records and forged records are caught.
- `test_search.py`: the pruned search matches trying every combination on 3,000 random cases.
- `test_pipeline.py`: a model that claims invoices the memo does not support, makes up its quote, lies about a PO or names the wrong company cannot force a wrong match, and a dead model fails closed.
