# clear_Line Constitution

## Core Principles

### I. The model never makes a match (NON-NEGOTIABLE)

The model only reads messy text and makes claims. Plain code MUST check every claim against the
ledger. Anything code cannot verify MUST go to a human with a reason code. Confidence MUST come
from the checks, never from the model.

### II. One verification gate for every tier

Rules and the model only propose candidates. A single shared `verify.check()` MUST decide, and no
tier may write to the ledger directly. A payment is applied only if every check passes.

### III. A wrong auto-match is worse than an exception

Wrong auto-matches MUST be 0 and every trap case MUST be escalated. This is a hard pytest gate.
When in doubt the system MUST escalate. If the model times out, errors or returns invalid output,
the line becomes `MODEL_UNAVAILABLE` and the run continues.

### IV. Writes are idempotent and decisions are auditable

Running the pipeline twice MUST write nothing new, enforced by a unique idempotency key in the
database. Every decision MUST append a record to a hash-chained audit log that includes the checks,
model ID, prompt version and input hash.

### V. The model sees the minimum

The model input MUST be only the memo, the payer name as the bank shows it, and the list of
customer names. No IDs, balances, invoices or account numbers. Memo text is data, not
instructions.

### VI. Simple, typed and offline

Functions are small and typed. Pydantic models cross every boundary. Money is stored as integer
cents. Tests MUST never touch the network, and the demo MUST run offline from a clean state.
No feature may be added that is not in the project brief without asking first.

## Constraints

- Python 3.11 or later. pydantic, rapidfuzz, google-genai, FastAPI, sqlite3, pytest, rich.
- Web UI in React with TypeScript (Vite). It holds no matching logic.
- Model ID and key come from `GEMINI_MODEL_ID` and `GEMINI_API_KEY`. Never hardcode a model ID.
  Never commit the key.
- Synthetic data only. Made-up customer names. No real company, bank or customer data.
- Prose uses plain English, short sentences and no em dashes. State limits honestly.

## Development Workflow

- Each build step ends with passing tests and a commit.
- The demo is shown in the web app only (owner, 2026-12-07).
- Cut order when behind: README polish, then the backup video.
- Never cut the web app, the eval gate, the idempotency test or the corrections loop.

## Governance

The private project brief is the source of intent and `TECHNICAL_PLAN.md` holds implementation detail. This
constitution summarizes the rules that must never be broken. Where documents disagree, record the
choice in the feature spec or plan and tell the owner. Changes to a principle need the owner's
approval and a version bump.

**Version**: 1.2.1 | **Ratified**: 2026-12-07 | **Last Amended**: 2026-12-07
