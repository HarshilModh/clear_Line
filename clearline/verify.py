"""The one gate. Every candidate from every tier passes these checks or goes to a human."""

import sqlite3

from clearline import erp
from clearline.claims import named_invoices, real_spans, supported_hint, unsupported_refs
from clearline.customers import resolve
from clearline.models import (
    BankTxn, Candidate, Check, Claim, Customer, Reason, TaughtMatch, Terms, format_cents,
)
from clearline.rules import describe, fits, late_discount, reconcile, taught_match
from config import AUTO_LIMIT_CENTS

# When several checks fail, the exception is filed under the first of these that applies.
PRIORITY = [
    Reason.OVER_LIMIT, Reason.POSSIBLE_DUPLICATE, Reason.UNEARNED_DISCOUNT, Reason.AMBIGUOUS,
    Reason.AMOUNT_MISMATCH, Reason.MODEL_UNVERIFIED, Reason.MODEL_UNAVAILABLE, Reason.NO_CANDIDATE,
]


def most_specific(reasons: list[Reason | None]) -> Reason:
    found = [r for r in reasons if r]
    return min(found, key=PRIORITY.index) if found else Reason.NO_CANDIDATE


def _result(name: str, passed: bool, reason: Reason, ok: str, bad: str) -> Check:
    return Check(name=name, passed=passed, detail=ok if passed else bad,
                 reason=None if passed else reason)


def _skipped(name: str, why: str) -> Check:
    """Could not be evaluated. Blocks the match without claiming a reason of its own."""
    return Check(name=name, passed=False, detail=f"not checked: {why}")


def _evidence(txn: BankTxn, claim: Claim) -> list[Check]:
    fake = [s for s in claim.evidence_spans if s not in real_spans(claim, txn.memo)]
    loose = unsupported_refs(claim, txn.memo)
    return [
        _result("evidence_real", not fake, Reason.MODEL_UNVERIFIED,
                "every quote is in the memo", f"not in the memo: {fake}"),
        _result("evidence_supports", not loose, Reason.MODEL_UNVERIFIED,
                "every claimed number is quoted", f"no quote contains: {loose}"),
    ]


def check(
    txn: BankTxn, candidate: Candidate, conn: sqlite3.Connection, customers: list[Customer],
    learned: dict[str, list[str]] | None = None, claim: Claim | None = None,
    taught: list[TaughtMatch] | None = None,
) -> list[Check]:
    """Run every check. Nothing here trusts the candidate or the claim."""
    checks: list[Check] = []
    if candidate.tier == 2:
        if claim is None:
            checks.append(Check(name="evidence_real", passed=False, detail="no claim given",
                                reason=Reason.MODEL_UNVERIFIED))
        else:
            checks.extend(_evidence(txn, claim))

    pool = resolve(txn.payer_name, customers, learned)
    payer_ids = [c.id for c in pool]
    terms = {c.id: c.terms for c in customers}
    found = {i: erp.get_invoice(conn, i) for i in candidate.invoice_ids}
    missing = [i for i, invoice in found.items() if invoice is None]
    invoices = [invoice for invoice in found.values() if invoice]

    checks.append(_result(
        "invoices_exist", bool(invoices) and not missing, Reason.MODEL_UNVERIFIED,
        f"{describe(invoices)} in the ledger", f"not in the ledger: {missing}"))

    if missing or not invoices:
        checks += [_skipped(n, "invoice not found") for n in
                   ("invoices_open", "belongs_to_payer", "amount_reconciles", "unique_fit")]
    else:
        paid = [i.id for i in invoices if i.status != "OPEN"]
        checks.append(_result("invoices_open", not paid, Reason.POSSIBLE_DUPLICATE,
                              "all open", f"already paid: {paid}"))
        foreign = [i.id for i in invoices if i.customer_id not in payer_ids]
        checks.append(_result(
            "belongs_to_payer", not foreign, Reason.MODEL_UNVERIFIED,
            f"owed by {txn.payer_name} or its group", f"not owed by this payer: {foreign}"))

        if paid or foreign:
            checks += [_skipped(n, "invoices are not this payer's open items")
                       for n in ("amount_reconciles", "unique_fit")]
        else:
            ok, adjustment = reconcile(txn, invoices, terms)
            late = late_discount(txn, invoices, terms)
            how = adjustment.kind if adjustment else "exact"
            checks.append(_result(
                "amount_reconciles", ok and adjustment == candidate.adjustment,
                Reason.UNEARNED_DISCOUNT if late else Reason.AMOUNT_MISMATCH,
                f"{format_cents(txn.amount_cents)} settles it ({how})",
                "discount window has passed" if late else
                f"{format_cents(txn.amount_cents)} does not settle {describe(invoices)}"))
            rule = taught_match(txn, payer_ids[0], taught or []) if payer_ids else []
            if rule == candidate.invoice_ids:
                checks.append(Check(name="unique_fit", passed=True,
                                    detail="a person chose these for this payer, memo and amount"))
            else:
                checks.append(_unique(
                    txn, candidate, conn, customers, learned, claim, payer_ids, terms))

    checks.append(_result(
        "not_applied", not erp.is_applied(conn, txn.id), Reason.POSSIBLE_DUPLICATE,
        "bank line is new", "bank line was already applied"))
    checks.append(_result(
        "under_limit", txn.amount_cents < AUTO_LIMIT_CENTS, Reason.OVER_LIMIT,
        f"under {format_cents(AUTO_LIMIT_CENTS)}",
        f"{format_cents(txn.amount_cents)} is at or over {format_cents(AUTO_LIMIT_CENTS)}"))
    return checks


def _unique(
    txn: BankTxn, candidate: Candidate, conn: sqlite3.Connection, customers: list[Customer],
    learned: dict[str, list[str]] | None, claim: Claim | None, payer_ids: list[str],
    terms: dict[str, Terms],
) -> Check:
    """No other reading of the payment fits."""
    pool = erp.open_invoices(conn, payer_ids)
    named = named_invoices(txn.memo, claim, pool)
    if named and sorted(named) != candidate.invoice_ids:
        return _result("unique_fit", False, Reason.MODEL_UNVERIFIED, "",
                       f"memo names {named}, candidate pays {candidate.invoice_ids}")
    hint = supported_hint(claim, txn.memo, customers, learned) if claim else None
    if hint:
        pool = [i for i in pool if i.customer_id == hint.id]
    others = [describe(invoices) for invoices, _ in fits(txn, pool, terms, named)
              if sorted(i.id for i in invoices) != candidate.invoice_ids]
    return _result("unique_fit", not others, Reason.AMBIGUOUS,
                   "no other combination fits", f"also fits: {', '.join(others)}")
