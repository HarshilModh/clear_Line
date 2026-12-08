"""Deterministic matching: tiers 0 and 1, plus the amount arithmetic everything shares.

Nothing here writes. A tier only proposes candidates; verify.py decides.
"""

import math
import re
from bisect import bisect_left, bisect_right
from decimal import Decimal
from itertools import combinations

from clearline.models import (
    Adjustment, BankTxn, Candidate, Check, Invoice, Reason, TaughtMatch, Terms, discounted_cents,
    format_cents,
)
from config import DISCOUNT_DAYS, DISCOUNT_RATE, FEE_MAX_CENTS, MAX_INVOICES_PER_PAYMENT

INVOICE_RE = re.compile(r"\bINV[\s\-#:]*0*(\d{3,6})\b", re.IGNORECASE)

Fit = tuple[list[Invoice], Adjustment | None]


def invoice_id(number: int) -> str:
    return f"INV-{number:04d}"


def invoice_refs(memo: str) -> list[str]:
    """Invoice numbers written plainly in the memo, in order, without repeats."""
    return list(dict.fromkeys(invoice_id(int(n)) for n in INVOICE_RE.findall(memo)))


def _discount_total(invoices: list[Invoice], terms: dict[str, Terms]) -> int | None:
    """What these invoices cost with the early discount, or None if terms do not offer it."""
    if any(terms[i.customer_id] != "2/10N30" for i in invoices):
        return None
    return sum(discounted_cents(i.open_cents) for i in invoices)


def _in_window(txn: BankTxn, invoices: list[Invoice]) -> bool:
    return all(0 <= (txn.date - i.issue_date).days <= DISCOUNT_DAYS for i in invoices)


def reconcile(
    txn: BankTxn, invoices: list[Invoice], terms: dict[str, Terms]
) -> tuple[bool, Adjustment | None]:
    """Does this payment settle these invoices exactly, or through one allowed adjustment?"""
    total = sum(i.open_cents for i in invoices)
    if total == txn.amount_cents:
        return True, None
    short = total - txn.amount_cents
    if _discount_total(invoices, terms) == txn.amount_cents and _in_window(txn, invoices):
        return True, Adjustment(kind="EARLY_PAY_DISCOUNT", cents=short)
    if txn.method == "WIRE" and 0 < short <= FEE_MAX_CENTS:
        return True, Adjustment(kind="WIRE_FEE", cents=short)
    return False, None


def late_discount(txn: BankTxn, invoices: list[Invoice], terms: dict[str, Terms]) -> bool:
    """The payer took the discount after the window had closed."""
    return (_discount_total(invoices, terms) == txn.amount_cents
            and not _in_window(txn, invoices))


def total_range(txn: BankTxn) -> tuple[int, int]:
    """Lowest and highest open total any allowed reading of this payment could have.

    Every reading pays at least the amount received, since a discount or a fee only ever
    makes the payment smaller than the invoices. The most it can be is the amount plus the
    largest fee, or the amount grossed up for the discount (allowing half a cent of rounding
    per invoice).
    """
    rounding = Decimal(MAX_INVOICES_PER_PAYMENT) / 2
    discounted = math.ceil((txn.amount_cents + rounding) / (1 - DISCOUNT_RATE))
    fee = txn.amount_cents + FEE_MAX_CENTS if txn.method == "WIRE" else txn.amount_cents
    return txn.amount_cents, max(discounted, fee)


def bundles(pool: list[Invoice], low: int, high: int) -> list[list[Invoice]]:
    """Every group of up to 4 invoices whose open total is between low and high.

    Same groups, in the same order, as trying every combination, but it skips any group
    that is already too large: invoices are tried smallest first, so once one is too big,
    every larger one is too. The last invoice of a group is found by binary search.
    """
    if any(i.open_cents < 0 for i in pool):  # the pruning assumes no negative balances
        return [list(group) for size in range(1, MAX_INVOICES_PER_PAYMENT + 1)
                for group in combinations(pool, size)
                if low <= sum(i.open_cents for i in group) <= high]
    order = sorted(range(len(pool)), key=lambda n: pool[n].open_cents)
    values = [pool[n].open_cents for n in order]
    found: list[tuple[int, ...]] = []

    def walk(start: int, chosen: tuple[int, ...], total: int, left: int) -> None:
        if left == 1:
            first = bisect_left(values, low - total, start)
            last = bisect_right(values, high - total, start)
            found.extend(chosen + (n,) for n in range(first, last))
            return
        for n in range(start, len(values)):
            if total + values[n] * left > high:  # the rest are at least this big
                break
            walk(n + 1, chosen + (n,), total + values[n], left - 1)

    for size in range(1, MAX_INVOICES_PER_PAYMENT + 1):
        walk(0, (), 0, size)
    groups = sorted((sorted(order[n] for n in group) for group in found),
                    key=lambda group: (len(group), group))
    return [[pool[n] for n in group] for group in groups]


def fits(
    txn: BankTxn, pool: list[Invoice], terms: dict[str, Terms], named: list[str]
) -> list[Fit]:
    """Every way the payment can be explained.

    If the memo names invoices, only exactly those are considered. Otherwise every
    combination of up to 4 open invoices in the pool whose total is in range.
    """
    if named:
        by_id = {i.id: i for i in pool}
        if any(n not in by_id for n in named):
            return []
        groups = [[by_id[n] for n in named]]
    else:
        groups = bundles(pool, *total_range(txn))
    found = []
    for group in groups:
        ok, adjustment = reconcile(txn, group, terms)
        if ok:
            found.append((group, adjustment))
    return found


def describe(invoices: list[Invoice] | list[str]) -> str:
    return "+".join(i if isinstance(i, str) else i.id for i in invoices)


def candidate(tier: int, payer_id: str, fit: Fit, evidence: list[str]) -> Candidate:
    invoices, adjustment = fit
    return Candidate(tier=tier, customer_id=payer_id, adjustment=adjustment,
                     invoice_ids=sorted(i.id for i in invoices), evidence=evidence)


def memo_key(memo: str) -> str:
    return " ".join(memo.upper().split())


def taught_match(txn: BankTxn, payer_id: str, taught: list[TaughtMatch]) -> list[str]:
    """Invoices a person chose before for exactly this payer, memo and amount."""
    for rule in taught:
        if (rule.customer_id == payer_id and rule.amount_cents == txn.amount_cents
                and rule.memo == memo_key(txn.memo)):
            return sorted(rule.invoice_ids)
    return []


def tier0(
    txn: BankTxn, payer_id: str, pool: list[Invoice], terms: dict[str, Terms]
) -> Candidate | None:
    """Invoice numbers in the memo and an amount that equals them exactly."""
    refs = invoice_refs(txn.memo)
    if not refs:
        return None
    for invoices, adjustment in fits(txn, pool, terms, refs):
        if adjustment is None:
            return candidate(0, payer_id, (invoices, None), [f"memo cites {r}" for r in refs])
    return None


def tier1(
    txn: BankTxn, payer_id: str, pool: list[Invoice], terms: dict[str, Terms]
) -> list[Candidate]:
    """All explanations of the amount. More than one means a human, or tier 2, must choose."""
    refs = invoice_refs(txn.memo)
    return [
        candidate(1, payer_id, fit,
                  [f"memo cites {r}" for r in refs] or ["amount fits open invoices"])
        for fit in fits(txn, pool, terms, refs)
    ]


def near_miss(
    txn: BankTxn, pool: list[Invoice], cited: list[Invoice], payer_ids: list[str],
    terms: dict[str, Terms],
) -> Check | None:
    """Explain why nothing fit. `cited` are ledger invoices the memo names, any status."""
    def miss(reason: Reason, detail: str) -> Check:
        return Check(name="rules", passed=False, detail=detail, reason=reason)

    refs = invoice_refs(txn.memo)
    paid = [i.id for i in cited if i.status == "PAID" and i.customer_id in payer_ids]
    if paid:
        return miss(Reason.POSSIBLE_DUPLICATE, f"{describe(paid)} is already paid")
    if not refs:
        for group in bundles(pool, *total_range(txn)):
            if late_discount(txn, group, terms):
                return miss(Reason.UNEARNED_DISCOUNT,
                            f"2% discount on {describe(group)} after the window")
        return None
    open_cited = [i for i in pool if i.id in refs]
    if len(open_cited) != len(refs):
        return None
    if late_discount(txn, open_cited, terms):
        return miss(Reason.UNEARNED_DISCOUNT,
                    f"2% discount on {describe(open_cited)} after the {DISCOUNT_DAYS} day window")
    owed = sum(i.open_cents for i in open_cited)
    return miss(Reason.AMOUNT_MISMATCH,
                f"paid {format_cents(txn.amount_cents)}, {describe(open_cited)} "
                f"owes {format_cents(owed)}")
