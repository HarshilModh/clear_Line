"""The pruned invoice search must give exactly what trying every combination gives."""

import random
from datetime import timedelta
from itertools import combinations

from clearline.models import discounted_cents
from clearline.rules import fits, late_discount, near_miss, reconcile
from config import MAX_INVOICES_PER_PAYMENT
from tests.helpers import ISSUED, invoice, payment

TERMS = {"C": "NET30", "D": "2/10N30"}


def every_combination(pool):
    sizes = range(1, MAX_INVOICES_PER_PAYMENT + 1)
    return [list(group) for size in sizes for group in combinations(pool, size)]


def slow_fits(txn, pool):
    """The original search: try every combination."""
    found = []
    for group in every_combination(pool):
        ok, adjustment = reconcile(txn, group, TERMS)
        if ok:
            found.append((group, adjustment))
    return found


def slow_late_discount(txn, pool):
    return next((g for g in every_combination(pool) if late_discount(txn, g, TERMS)), None)


def ids(found):
    return [([i.id for i in group], adjustment) for group, adjustment in found]


def random_case(rng: random.Random):
    """A pool with repeated amounts, and a payment built to fit it, nearly fit, or not."""
    amounts = [rng.choice([100_00, 250_00, 333_33, 500_00, 999_99]) + rng.choice([0, 0, 1, 37])
               for _ in range(rng.randint(0, 12))]
    pool = [invoice(1000 + n, cents, customer=rng.choice("CD"),
                    issued=ISSUED - timedelta(days=rng.randint(0, 20)))
            for n, cents in enumerate(amounts)]
    picked = rng.sample(pool, k=min(len(pool), rng.randint(1, 5))) if pool else []
    owed = sum(i.open_cents for i in picked)
    amount = rng.choice([
        owed,
        sum(discounted_cents(i.open_cents) for i in picked),
        owed - rng.randint(1, 60),
        owed + rng.randint(1, 60),
        rng.randint(1, 3000_00),
    ])
    method = rng.choice(["ACH", "WIRE"])
    return payment(max(amount, 1), days=rng.randint(0, 25), method=method), pool


def test_same_answers_as_trying_every_combination():
    rng = random.Random(7)
    for _ in range(1500):
        txn, pool = random_case(rng)
        assert ids(fits(txn, pool, TERMS, [])) == ids(slow_fits(txn, pool))


def test_same_late_discount_found():
    rng = random.Random(11)
    for _ in range(1500):
        txn, pool = random_case(rng)
        expected = slow_late_discount(txn, pool)
        miss = near_miss(txn, pool, [], ["C", "D"], TERMS)
        if expected is None:
            assert miss is None
        else:
            assert miss.detail.startswith(f"2% discount on {'+'.join(i.id for i in expected)} ")


def test_large_pool_still_finds_the_bundle():
    """200 open invoices: about 66 million combinations to try the old way."""
    pool = [invoice(1000 + n, 100_00 + n * 37, customer="D") for n in range(200)]
    txn = payment(sum(i.open_cents for i in pool[10:14]), method="WIRE")
    groups = [[i.id for i in group] for group, _ in fits(txn, pool, TERMS, [])]
    assert [i.id for i in pool[10:14]] in groups
