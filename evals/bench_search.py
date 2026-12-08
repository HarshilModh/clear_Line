"""Time the invoice search: trying every combination vs the pruned search.

Run: uv run python -m evals.bench_search
"""

import time
from datetime import date, timedelta
from itertools import combinations
from math import comb

from clearline.models import BankTxn, Invoice
from clearline.rules import fits, reconcile
from config import MAX_INVOICES_PER_PAYMENT

ISSUED = date(2026, 11, 2)
TERMS = {"C": "2/10N30"}


def pool_of(size: int) -> list[Invoice]:
    """Open invoices between $100 and about $8,000, with repeats, for one customer."""
    return [Invoice(id=f"INV-{n:04d}", customer_id="C", issue_date=ISSUED,
                    due_date=ISSUED + timedelta(days=30), amount_cents=cents, open_cents=cents,
                    status="OPEN", po=None)
            for n, cents in enumerate(100_00 + (n * 7919) % 790_000 for n in range(size))]


def every_combination(txn: BankTxn, pool: list[Invoice]) -> int:
    sizes = range(1, MAX_INVOICES_PER_PAYMENT + 1)
    return sum(reconcile(txn, list(group), TERMS)[0]
               for size in sizes for group in combinations(pool, size))


def seconds(run) -> float:
    start = time.perf_counter()
    run()
    return time.perf_counter() - start


def main() -> None:
    print("| Open invoices | Combinations | Every combination | Pruned search |")
    print("| --- | --- | --- | --- |")
    for size in (20, 50, 100, 200):
        pool = pool_of(size)
        txn = BankTxn(id="BNK-B", date=ISSUED + timedelta(days=5), payer_name="BENCH",
                      memo="", method="WIRE",
                      amount_cents=sum(i.open_cents for i in pool[3:7]) - 25_00)
        total = sum(comb(size, k) for k in range(1, MAX_INVOICES_PER_PAYMENT + 1))
        pruned = seconds(lambda txn=txn, pool=pool: fits(txn, pool, TERMS, []))
        slow = "not run"
        if size <= 100:
            slow = f"{seconds(lambda txn=txn, pool=pool: every_combination(txn, pool)):.2f} s"
        print(f"| {size} | {total:,} | {slow} | {pruned * 1000:.1f} ms |")


if __name__ == "__main__":
    main()
