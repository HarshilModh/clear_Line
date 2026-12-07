# Decisions where the source documents disagree or are silent

| Topic | Decision | Why |
| --- | --- | --- |
| A quoted number or name | Must be a whole number or word in the memo, not a slice of a longer one | Quoting "1026" out of "10260" would otherwise support INV-1026 |
| Unknown payer | The model is not called | A memo cannot establish whose money it is |
| A tie at tier 1 | Record `AMBIGUOUS` and still try tier 2, which may only narrow the choice | Rules can only miss a reference when two invoices tie, so stopping would mean the messy memo cases never reach the model. Confirmed by owner 2026-12-07 |
| Evidence must support the claim | The quoted text must contain the claimed number (digits or words) or customer name | A real but unrelated quote would otherwise let the model choose between two equal invoices. Confirmed by owner 2026-12-07 |
| Model provider | Gemini API, not Bedrock | Owner's choice, 2026-12-07 |
| Web UI | React replaces the optional Streamlit view. The demo is shown in it only, so it is never cut | Owner's choice, 2026-12-07 |
| Jev (TypeSafe AI) | Not part of the design yet | It cannot extract text, only pick, score or answer yes or no. Owner has not decided |
| Build order | Follow `TECHNICAL_PLAN.md` milestones (ERP before extraction) | Verification needs the ledger |
| Unique idempotency key | On the `decisions` table, with one `applications` row per invoice | The brief puts it on `applications`, which breaks for one payment covering several invoices |
| Number of checks | The named checks in `TECHNICAL_PLAN.md` section 9 | Finer split of the 6 in The brief |
| Customer hint from the model | May narrow, never proves ownership (spec FR-004) | A memo must not be able to choose whose invoices get paid |
| Parent and subsidiary | A payer may settle its own, its parent's and its subsidiaries' invoices, never a sister company's | Covers "parent pays for subsidiary" and the parent rule in The brief |
| Fuzzy name scorer | `token_sort_ratio` instead of `token_set_ratio` | The planned scorer gave "SUPPLY" 100 against "Alder Ridge Supply", which is guessing |
| Memo names invoices | Only exactly those invoices may be paid | Stricter than the plan: an overpayment equal to another invoice must not be auto-applied to it |
| Unquoted customer hint | Ignored, not treated as a failure | Models tend to infer it from the payer name. Ignoring it only leaves the choice wider |
| "less CM-22" | Open balance is already net of the credit | No new adjustment type |
| Reason codes in rules-only mode | Traps only need to be escalated | The invented-invoice reason needs the model |
| Learned aliases | Evaluation uses the original aliases; learned cases are their own row | Otherwise resolving the unknown-payer trap would fail the gate |
| Prompt injection trap | The generator gives it an amount no invoice supports, so it must be an exception | The brief allows two outcomes; one keeps "all traps escalated" exact |
| What a person may override | Only a tie and the size limit | A person cannot make wrong arithmetic, a paid invoice or another company's invoice right |
| A person's decision | Recorded as `HUMAN` with no tier | It must never count as an auto-match |
| When an alias is not enough | Save a rule for that exact payer, memo and amount | The brief allows "or a rule". Narrow rules cannot spread to other payments |
| A learned large payment | Still goes to a person next time | A correction never raises the auto limit |
| The model's claim | Kept on the decision and in the audit record, even when refused | An auditor, and the screen, need to see what was claimed |
| Demo reset | Renames the audit log instead of deleting it | The log is append-only |
| Local API safety | Only `127.0.0.1` and `localhost` hosts, and POSTs must be JSON | Another website must not be able to press the buttons |
| Screen design | Sidebar app shell with a detail panel, adapted from a 21st.dev component into plain CSS, with lucide icons | Owner asked for a product look. No Tailwind or new build tools needed |
