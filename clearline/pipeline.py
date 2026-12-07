"""Per bank line: tiers propose, verify decides, the ERP records.

Run: python -m clearline.pipeline --db erp.db --no-llm --fresh
"""

import argparse
import sqlite3
from collections import Counter
from pathlib import Path

from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

from clearline import claims, erp, loaders, rules, verify
from clearline.audit import AuditLog
from clearline.customers import resolve
from clearline.extract import Extractor
from clearline.models import (
    BankTxn, Candidate, Check, Claim, Customer, Decision, Invoice, Reason, TaughtMatch,
    format_cents,
)
from config import PROMPT_VERSION


class RunResult(BaseModel):
    decisions: list[Decision]
    skipped: list[str]  # bank lines already applied by an earlier run


def _exception(txn: BankTxn, checks: list[Check], candidate: Candidate | None = None) -> Decision:
    return Decision(
        bank_txn_id=txn.id, outcome="EXCEPTION", tier=None, candidate=candidate,
        reason=verify.most_specific([c.reason for c in checks]), checks=checks,
        idem_key=None, model_id=None, prompt_version=None,
    )


def _no(name: str, reason: Reason, detail: str) -> Check:
    return Check(name=name, passed=False, detail=detail, reason=reason)


def _verified(
    txn: BankTxn, candidate: Candidate, conn: sqlite3.Connection, customers: list[Customer],
    learned: dict[str, list[str]], claim: Claim | None = None,
    taught: list[TaughtMatch] | None = None,
) -> Decision:
    checks = verify.check(txn, candidate, conn, customers, learned, claim, taught)
    if not all(c.passed for c in checks):
        return _exception(txn, checks, candidate)  # a failed check ends the line
    return Decision(
        bank_txn_id=txn.id, outcome="AUTO", tier=candidate.tier, candidate=candidate,
        reason=None, checks=checks, model_id=None, prompt_version=None,
        idem_key=erp.idempotency_key(txn, candidate.invoice_ids, candidate.adjustment),
    )


def _model_tier(
    txn: BankTxn, conn: sqlite3.Connection, customers: list[Customer],
    learned: dict[str, list[str]], pool: list[Customer], invoices: list[Invoice],
    why: Check, extractor: Extractor,
) -> Decision:
    """Tier 2. The model reads the memo; code proposes from its claims and verifies."""
    answer = extractor.extract(txn, [c.name for c in customers])
    stamp = {"model_id": answer.model_id, "prompt_version": PROMPT_VERSION, "claim": answer.claim}
    if answer.claim is None:
        failed = _no("model", Reason.MODEL_UNAVAILABLE, answer.error or "no answer")
        decision = _exception(txn, [why, failed])
        if why.reason in (Reason.AMBIGUOUS, Reason.NO_CANDIDATE):  # the model might have helped
            decision = decision.model_copy(update={"reason": Reason.MODEL_UNAVAILABLE})
        return decision.model_copy(update=stamp)

    options = claims.tier2(txn, pool[0].id, invoices, answer.claim, customers, learned)
    if len(options) == 1:
        decision = _verified(txn, options[0], conn, customers, learned, answer.claim)
        if decision.outcome == "EXCEPTION":
            decision = _exception(txn, [why, *decision.checks], options[0])
    elif options:
        listed = ", ".join(rules.describe(o.invoice_ids) for o in options)
        decision = _exception(txn, [_no("unique_fit", Reason.AMBIGUOUS,
                                        f"{len(options)} ways still fit: {listed}")])
    else:
        nothing = Check(name="model", passed=False, detail="the memo names nothing to check")
        decision = _exception(txn, [why, nothing])
    return decision.model_copy(update=stamp)


def decide(
    txn: BankTxn, conn: sqlite3.Connection, customers: list[Customer],
    learned: dict[str, list[str]], extractor: Extractor | None = None,
    taught: list[TaughtMatch] | None = None,
) -> Decision:
    """Decide one line. Reads the ledger, writes nothing."""
    pool = resolve(txn.payer_name, customers, learned)
    if not pool:  # no model call: a memo cannot say whose money this is
        return _exception(txn, [_no("payer", Reason.NO_CANDIDATE,
                                    f"'{txn.payer_name}' matches no customer")])
    payer_ids = [c.id for c in pool]
    terms = {c.id: c.terms for c in customers}
    invoices = erp.open_invoices(conn, payer_ids)

    if chosen := rules.taught_match(txn, pool[0].id, taught or []):
        found = [i for i in invoices if i.id in chosen]
        ok, adjustment = rules.reconcile(txn, found, terms)
        if len(found) == len(chosen) and ok:  # otherwise the rule is stale: carry on
            proposal = Candidate(tier=1, customer_id=pool[0].id, invoice_ids=chosen,
                                 adjustment=adjustment, evidence=["learned from a person"])
            return _verified(txn, proposal, conn, customers, learned, taught=taught)

    exact = rules.tier0(txn, pool[0].id, invoices, terms)
    options = [exact] if exact else rules.tier1(txn, pool[0].id, invoices, terms)
    if len(options) == 1:
        return _verified(txn, options[0], conn, customers, learned)

    if options:
        listed = ", ".join(rules.describe(o.invoice_ids) for o in options)
        why = _no("unique_fit", Reason.AMBIGUOUS, f"{len(options)} ways fit: {listed}")
    else:
        cited = [i for r in rules.invoice_refs(txn.memo) if (i := erp.get_invoice(conn, r))]
        why = rules.near_miss(txn, invoices, cited, payer_ids, terms) or _no(
            "rules", Reason.NO_CANDIDATE, "no open invoices explain this amount")
    if extractor is None:
        return _exception(txn, [why])
    return _model_tier(txn, conn, customers, learned, pool, invoices, why, extractor)


def run(
    conn: sqlite3.Connection, txns: list[BankTxn], customers: list[Customer],
    learned: dict[str, list[str]], log: AuditLog, extractor: Extractor | None = None,
    taught: list[TaughtMatch] | None = None,
) -> RunResult:
    result = RunResult(decisions=[], skipped=[])
    for txn in txns:
        if erp.is_applied(conn, txn.id):
            log.skipped(txn)
            result.skipped.append(txn.id)
            continue
        decision = decide(txn, conn, customers, learned, extractor, taught)
        log.decision(txn, decision)  # recorded first: nothing is booked without a record
        if decision.outcome == "AUTO":
            erp.apply(conn, txn, decision)
        else:
            erp.raise_exception(conn, decision)
        result.decisions.append(decision)
    return result


def report(result: RunResult, txns: list[BankTxn], new_writes: int, console: Console) -> None:
    by_id = {t.id: t for t in txns}
    table = Table(title="clear_Line run")
    for column in ("Bank line", "Payer", "Amount", "Result", "Invoices"):
        table.add_column(column, justify="right" if column == "Amount" else "left")
    for d in result.decisions:
        txn = by_id[d.bank_txn_id]
        outcome = (f"[green]AUTO tier {d.tier}[/]" if d.outcome == "AUTO"
                   else f"[yellow]{d.reason}[/]")
        paid = rules.describe(d.candidate.invoice_ids) if d.candidate else ""
        table.add_row(txn.id, txn.payer_name, format_cents(txn.amount_cents), outcome, paid)
    if result.decisions:
        console.print(table)

    tiers = Counter(d.tier for d in result.decisions if d.outcome == "AUTO")
    reasons = Counter(d.reason for d in result.decisions if d.outcome == "EXCEPTION")
    console.print(f"Auto: {sum(tiers.values())} "
                  + " ".join(f"(tier {t}: {n})" for t, n in sorted(tiers.items())))
    console.print(f"Exceptions: {sum(reasons.values())} "
                  + " ".join(f"({r}: {n})" for r, n in reasons.most_common()))
    console.print(f"New ledger writes: {new_writes}. "
                  f"Skipped as already applied: {len(result.skipped)}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Match bank lines to open invoices.")
    parser.add_argument("--db", type=Path, default=Path("erp.db"))
    parser.add_argument("--audit", type=Path, default=Path("audit.jsonl"))
    parser.add_argument("--no-llm", action="store_true", help="rules only")
    parser.add_argument("--fresh", action="store_true", help="start from an unpaid ledger")
    args = parser.parse_args()
    if args.fresh and args.db.suffix == ".db":
        args.db.unlink(missing_ok=True)

    console = Console()
    extractor = None if args.no_llm else Extractor.from_env()
    customers, txns = loaders.load_customers(), loaders.load_bank_txns()
    conn = erp.connect(args.db)
    erp.seed(conn, customers, loaders.load_invoices())
    before = erp.counts(conn)["decisions"]
    result = run(conn, txns, customers, loaders.load_aliases(), AuditLog(args.audit), extractor,
                 loaders.load_taught())
    report(result, txns, erp.counts(conn)["decisions"] - before, console)
    if extractor:
        stats = extractor.stats
        console.print(f"Model ({extractor.mode}): {stats.api_calls} API calls, "
                      f"{stats.cache_hits} cache hits, {stats.failures} failures, "
                      f"{stats.average_input_tokens:.0f} input tokens per answer.")
    conn.close()


if __name__ == "__main__":
    main()
