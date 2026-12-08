# Design decisions

Each choice below says what was decided, why, and what it costs.

## 1. The model extracts. It never decides.

**Decision.** Gemini reads the memo and returns claims: invoice numbers, PO numbers, a company name, a deduction reason. It never says "apply this payment".

**Why.** A wrong match in accounting is expensive and quiet. One customer gets chased for money they paid, and another bill looks settled when it is not. Reading messy text is what a language model is good at. Deciding whether money settles a debt is arithmetic against a ledger, which plain code does exactly and the same way every time.

**Cost.** Some payments a person could settle from context still go to a person.

## 2. Every claim must quote the memo

**Decision.** Each claim comes with the exact memo text it was read from. Code checks the quote is really in the memo, and that it contains the number claimed. If any quote is false, the whole answer is refused.

**Why.** It turns "the model says so" into something code can check. It is also how the one miss in the evaluation was caught: the model quoted the payer name as if the memo said it.

**Cost.** Strict. A right answer with one sloppy quote still goes to a person.

## 3. Confidence comes from checks, not from the model

**Decision.** There is no model confidence score. A payment is applied only if every check in `verify.check()` passes.

**Why.** A model's stated confidence is not calibrated against this ledger. A check either passes or fails, and each failure names a reason code a person can act on.

## 4. Cheapest, most certain method first

**Decision.** Tier 0 (exact reference), then Tier 1 (rules and invoice search), then Tier 2 (the model), stopping at the first verified answer.

**Why.** Rules are free, fast, deterministic and easy to explain. The model runs on 12 of 34 lines. The rules only vs. with model evaluation shows what the model adds: 80% to 96% automation, with no new wrong matches.

## 5. The model sees as little as possible

**Decision.** Memo, payer name and the customer name list. No IDs, balances, invoices, amounts or account numbers.

**Why.** Less data to leak, fewer tokens (421 per call on average), and less for a hostile memo to work with. The model has no tools and cannot write, so a prompt injection has nothing to act on.

## 6. Fail closed

**Decision.** A timeout, an API error or JSON that does not fit the schema makes the line a `MODEL_UNAVAILABLE` exception. The run carries on.

**Why.** An outage should cost automation, never correctness.

## 7. Money is integer cents

**Why.** Floating point cannot represent most decimal amounts exactly. Equal has to mean equal.

## 8. Idempotent writes

**Decision.** Each write's key is SHA-256 of the bank line ID, the sorted invoice IDs and the amounts. The ledger has a unique constraint on it.

**Why.** Pipelines get rerun: retries, crashes, someone pressing the button twice. A rerun must write nothing new. A test runs everything twice and checks for zero new rows.

## 9. A hash-chained audit log with a head

**Decision.** Every decision, including the model's raw claim, model ID, prompt version and input hash, is appended to a JSONL file. Each record holds the hash of the one before. A head file keeps the record count and last hash.

**Why.** An auditor should be able to see why each payment was applied, and to tell if the record was changed later. The chain catches edits, removals and reordering. The head catches records cut from the end or added by someone else.

**Cost.** Both files sit side by side, so someone who rewrites both can hide a change. A production system would keep the head somewhere the writer cannot change, such as a separate store.

## 10. Record and replay model answers

**Decision.** Answers are cached by a hash of the model ID, prompt version, prompt and input. The demo, the tests and the hosted site replay them.

**Why.** Repeatable runs, offline demos, and tests that never touch the network. Changing the prompt or the model changes the key, so stale answers are never reused by mistake.

**Cost.** The replayed answers are what one model said once. A live model may answer differently, even at temperature 0. The checks apply either way.

## 11. People can break ties, not override arithmetic

**Decision.** When a person resolves an exception, the same checks run. They may settle an `AMBIGUOUS` tie or approve an `OVER_LIMIT` payment. They cannot apply a payment that does not add up, an invoice that is already paid, or another company's invoice.

**Why.** The human step should add judgment, not remove the guardrails.

## 12. Learning means rules and test cases, not retraining

**Decision.** A resolved exception saves a payer alias, or a rule for that exact payer, memo and amount, and appends the case to the evaluation set.

**Why.** The fix is visible, reviewable and reversible, and next time the line matches by rule with no model call. The new case keeps the fix from silently breaking later.

## 13. No agent framework

**Why.** There is one model call with a fixed output schema. A framework would add moving parts without adding capability. The steps are fixed on purpose.

## 14. Pruned invoice search

**Decision.** Tier 1 tries invoices smallest first, stops growing a group once it is too large, and finds the last invoice by binary search.

**Why.** Trying every group of up to 4 invoices grows as n⁴: 4 million groups at 100 open invoices (10 seconds), 66 million at 200. The pruned search returns the same groups in the same order in milliseconds. A test compares the two on 3,000 random cases.
