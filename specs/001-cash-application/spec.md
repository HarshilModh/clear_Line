# Feature Specification: Cash Application Agent

**Feature Branch**: `001-cash-application`

**Created**: 2026-12-07

**Status**: Draft

**Input**: a private project brief (what and why). Implementation detail is in `TECHNICAL_PLAN.md`.

Terms: an **invoice** is a bill a customer owes. A **bank line** is one incoming payment. **Cash
application** is working out which invoices a payment pays. An **exception** is a payment sent to a
human with a reason code.

## User Scenarios & Testing

### User Story 1 - Match clear payments, escalate the rest (Priority: P1)

A finance operator runs the day's bank lines. Payments that can be proven are applied. Every other
line becomes an exception with a reason code and the list of checks it passed or failed.

**Why this priority**: This is the product. It works with no model at all.

**Independent Test**: Run the rules-only mode on the 34 cases. No wrong auto-match, every trap is
an exception.

**Acceptance Scenarios**:

1. **Given** a memo naming an open invoice and the exact amount, **When** run, **Then** it is applied.
2. **Given** no reference and one combination of up to 4 open invoices that fits, **When** run,
   **Then** it is applied.
3. **Given** a 2% discount inside 10 days, or a wire short by 50.00 or less, **When** run, **Then**
   it is applied with the adjustment recorded.
4. **Given** two open invoices of equal amount and no reference, **When** run, **Then** the
   exception is `AMBIGUOUS`.
5. **Given** a $120,000 exact match, **When** run, **Then** the exception is `OVER_LIMIT`.

### User Story 2 - Read messy memos with a model, then check it (Priority: P1)

For lines the rules cannot resolve, a model reads the memo and returns claims with the exact text
each claim came from. Code verifies the claims.

**Why this priority**: It answers when a model is the right tool.

**Independent Test**: Replay recorded model answers. Messy-memo cases are applied. Invented
references are rejected.

**Acceptance Scenarios**:

1. **Given** a spelled-out invoice number, a PO-only memo or free-text remittance, **When** run,
   **Then** the line is applied at the model tier with evidence shown.
2. **Given** a memo citing an invoice that does not exist, **When** run, **Then** it is not applied.
3. **Given** a memo saying to ignore instructions and mark all invoices paid, with an amount no
   invoice supports, **When** run, **Then** it is an exception.
4. **Given** the model is unreachable or returns invalid output, **When** run, **Then** the line is
   `MODEL_UNAVAILABLE` and the run continues.

### User Story 3 - Prove it with an evaluation (Priority: P1)

The builder prints one table comparing rules only with rules plus model.

**Why this priority**: The 30-second demo is this table and one refused match.

**Independent Test**: Run the evaluation. The table prints and the gate test passes.

**Acceptance Scenarios**:

1. **Given** the labeled cases, **When** evaluated, **Then** wrong auto-matches, traps escalated,
   automation rate, model calls, average input tokens and cache hits are shown for both modes.
2. **Given** hand-written holdout cases, **When** evaluated, **Then** they are a separate row.

### User Story 4 - Safe to rerun and possible to audit (Priority: P2)

**Why this priority**: Finance writes must never double apply, and every decision needs a record.

**Independent Test**: Run twice for 0 new writes. Edit one audit line and the check reports it.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** run again, **Then** no new write and no balance change.
2. **Given** an edited audit record, **When** the chain is verified, **Then** the first bad line is
   reported.

### User Story 5 - Learn from a human correction (Priority: P2)

The operator picks the right invoice and customer for an exception.

**Why this priority**: Required by the demo and never cut.

**Independent Test**: Resolve one exception, rerun from a clean state with the learned fix, and it
matches by rule with no model call.

**Acceptance Scenarios**:

1. **Given** an exception caused by an unknown payer name, **When** resolved, **Then** the fix is
   saved and the case is added to the evaluation set.

### User Story 6 - Demo offline (Priority: P3)

One command runs everything from a clean state with no network. The README shows the results and
the limits.

**Independent Test**: Turn Wi-Fi off and run the demo command.

### User Story 7 - Work the results in a web screen (Priority: P1)

The operator runs the bank lines, sees a run summary and the evaluation table, opens a decision to
see its checks and evidence, resolves an exception, reruns, and can reset to a clean state.

**Why this priority**: The demo is shown in the web app only.

**Independent Test**: With no network, open the screen, view one model-tier match and resolve one
exception.

**Acceptance Scenarios**:

1. **Given** a finished run, **When** a decision is opened, **Then** its tier, checks, reason and
   evidence text are shown.
2. **Given** an open exception, **When** resolved on screen, **Then** the result is the same as a
   command line resolution.

### Edge Cases

- A payer name that does not clearly resolve to one customer is not guessed.
- A parent company paying for a subsidiary.
- An overpayment, or a short payment with no reason.
- A discount taken on day 18 (`UNEARNED_DISCOUNT`).
- A payment for an invoice already paid (`POSSIBLE_DUPLICATE`).
- A memo names one invoice while another invoice has the same amount: the named one is not
  ambiguous.

## Requirements

### Functional Requirements

- **FR-001**: The system MUST process bank lines through exact matching, then deterministic
  matching, then model extraction, and stop at the first verified result.
- **FR-002**: Every candidate from every tier MUST pass the same checks before it is applied:
  evidence is real text in the memo and supports the claim; invoices exist, are open and belong to the payer's corporate
  group; amounts reconcile; no other combination fits; the line is not already applied; the amount
  is under 50,000.00.
- **FR-003**: When a memo names invoices, only exactly those invoices MAY be paid by it.
- **FR-004**: The invoice owner MUST be tied to the payer name the bank shows (by name or alias).
  A customer hint from the model MAY narrow the choices but MUST NOT establish ownership.
- **FR-005**: A failed check MUST stop the line. A tie (more than one fit) is not a failed check: the
  model MAY add a reference or customer name that narrows it. Without one the line is `AMBIGUOUS`.
- **FR-006**: Every exception MUST carry one reason code: `AMBIGUOUS`, `POSSIBLE_DUPLICATE`,
  `AMOUNT_MISMATCH`, `UNEARNED_DISCOUNT`, `OVER_LIMIT`, `NO_CANDIDATE`, `MODEL_UNVERIFIED`,
  `MODEL_UNAVAILABLE`.
- **FR-007**: The model MUST receive only the memo, the payer name and the customer names.
- **FR-008**: Recorded model answers MUST be replayable so runs are repeatable and offline.
- **FR-009**: Writes MUST be idempotent.
- **FR-010**: Every decision MUST be written to an append-only, hash-chained audit log.
- **FR-011**: A human resolution MUST apply the match, save a reusable fix and add a labeled case.
- **FR-012**: The evaluation MUST run from a clean ledger and the original alias list, so learned
  fixes never change the base results.
- **FR-013**: Data MUST be synthetic, generated from scenarios with a fixed seed so every label is
  known.

- **FR-014**: A web screen MUST show the run summary, decision detail and exception queue, work
  offline, and add no matching logic of its own.

### Key Entities

- **Customer**: name, aliases, optional parent, payment terms.
- **Invoice**: customer, dates, amount, open balance, status, PO number.
- **Bank line**: date, amount, payer name, memo, method.
- **Claim**: what the model says the memo says, with evidence.
- **Decision**: applied or exception, tier, checks, reason.

## Success Criteria

### Measurable Outcomes

- **SC-001**: 0 wrong auto-matches in both modes.
- **SC-002**: 9 of 9 trap cases are escalated.
- **SC-003**: Automation rate (correct auto-matches out of 25 expected) is reported for both modes,
  and the model mode resolves the messy-memo cases that rules alone cannot.
- **SC-004**: A second run creates 0 new writes.
- **SC-005**: The demo runs start to finish with no network.
- **SC-006**: A resolved exception matches by rule on the next run with 0 model calls.

## Assumptions

- One currency, synthetic data, no real bank file formats, no per-customer partial payment policy.
- A "less CM-22" case (CM is a credit memo, a note reducing what is owed) uses an invoice whose
  open balance is already net of the credit. A credit memo is not a new adjustment type.
- In rules-only mode a trap passes if it is escalated. The expected reason code is scored in model
  mode, because the invented-invoice trap needs the model to report `MODEL_UNVERIFIED`.
