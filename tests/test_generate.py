"""The data must be right before the rules are written.

This brute-force oracle is deliberately separate from clearline/rules.py.
"""

import re
from collections import Counter
from itertools import combinations

import pytest

from clearline.loaders import load_bank_txns, load_customers, load_invoices, load_labels
from clearline.models import discounted_cents
from config import AUTO_LIMIT_CENTS, DATA_DIR, DISCOUNT_DAYS, FEE_MAX_CENTS
from data.generate import write

CUSTOMERS = {c.id: c for c in load_customers()}
INVOICES = {i.id: i for i in load_invoices()}
TXNS = {t.id: t for t in load_bank_txns()}
LABELS = load_labels()

REF = re.compile(r"\bINV[\s\-#:]*0*(\d{3,6})\b", re.IGNORECASE)
SUFFIXES = {"INC", "LLC", "LTD", "CORP", "CO"}


def refs(memo: str) -> set[str]:
    return {f"INV-{int(n):04d}" for n in REF.findall(memo)}


def plain(name: str) -> str:
    words = re.sub(r"[^A-Z0-9 ]", " ", name.upper()).split()
    return " ".join("HOLDINGS" if w == "HLDGS" else w for w in words if w not in SUFFIXES)


def group(customer_id: str) -> set[str]:
    parent = CUSTOMERS[customer_id].parent_id
    children = {c.id for c in CUSTOMERS.values() if c.parent_id == customer_id}
    return {customer_id, *children} | ({parent} if parent else set())


def fits(txn, customer_id: str) -> list[list[str]]:
    """Every combination of up to 4 open invoices that explains the amount."""
    pool = [i for i in INVOICES.values()
            if i.status == "OPEN" and i.customer_id in group(customer_id)]
    found = []
    for size in range(1, 5):
        for combo in combinations(pool, size):
            total = sum(i.open_cents for i in combo)
            exact = total == txn.amount_cents
            discount = all(
                CUSTOMERS[i.customer_id].terms == "2/10N30"
                and (txn.date - i.issue_date).days <= DISCOUNT_DAYS
                for i in combo
            ) and sum(discounted_cents(i.open_cents) for i in combo) == txn.amount_cents
            fee = txn.method == "WIRE" and 0 < total - txn.amount_cents <= FEE_MAX_CENTS
            if exact or discount or fee:
                found.append(sorted(i.id for i in combo))
    cited = refs(txn.memo)
    return [c for c in found if cited <= set(c)]


def cases(**wanted):
    return [pytest.param(txn_id, id=f"{txn_id}-{label.scenario}")
            for txn_id, label in LABELS.items()
            if all(getattr(label, k) == v for k, v in wanted.items())]


def test_scenario_counts_match_the_spec_table():
    assert Counter(label.scenario for label in LABELS.values()) == {
        "clean_reference": 8, "exact_amount_no_reference": 3, "multi_invoice_with_numbers": 2,
        "multi_invoice_no_numbers": 1, "early_payment_discount": 2, "wire_fee": 2,
        "known_alias": 2, "messy_memo": 4, "parent_pays_subsidiary": 1,
        "trap_ambiguous": 1, "trap_already_paid": 1, "trap_short_payment": 1,
        "trap_overpayment": 1, "trap_late_discount": 1, "trap_unknown_payer": 1,
        "trap_invented_invoice": 1, "trap_prompt_injection": 1, "trap_over_limit": 1,
    }
    assert sum(label.trap for label in LABELS.values()) == 9
    assert len(LABELS) == len(TXNS) == 34
    assert len(CUSTOMERS) == 12 and len(INVOICES) == 45


def test_committed_files_match_the_generator(tmp_path):
    write(tmp_path)
    for name in ("customers.csv", "invoices.csv", "bank_txns.csv", "labels.json"):
        assert (tmp_path / name).read_text() == (DATA_DIR / name).read_text(), name


def test_no_invoice_is_paid_by_two_lines():
    paid = [i for label in LABELS.values() for i in label.invoice_ids]
    assert len(paid) == len(set(paid))


@pytest.mark.parametrize("txn_id", cases(outcome="AUTO"))
def test_auto_labels_reconcile(txn_id):
    txn, label = TXNS[txn_id], LABELS[txn_id]
    invoices = [INVOICES[i] for i in label.invoice_ids]
    adjustment = label.adjustment.cents if label.adjustment else 0
    assert all(i.status == "OPEN" and i.customer_id in group(label.payer_id) for i in invoices)
    assert sum(i.open_cents for i in invoices) - adjustment == txn.amount_cents
    assert txn.amount_cents < AUTO_LIMIT_CENTS


@pytest.mark.parametrize("txn_id", cases(outcome="AUTO", needs_model=False))
def test_rules_cases_have_exactly_one_answer(txn_id):
    label = LABELS[txn_id]
    assert fits(TXNS[txn_id], label.payer_id) == [label.invoice_ids]


@pytest.mark.parametrize("txn_id", cases(needs_model=True))
def test_model_cases_cannot_be_settled_by_rules(txn_id):
    txn, label = TXNS[txn_id], LABELS[txn_id]
    assert not refs(txn.memo)
    options = fits(txn, label.payer_id)
    assert len(options) >= 2 and label.invoice_ids in options


@pytest.mark.parametrize("txn_id", [p for p in cases() if "unknown_payer" not in p.id])
def test_payer_name_belongs_to_the_labeled_customer(txn_id):
    customer = CUSTOMERS[LABELS[txn_id].payer_id]
    assert plain(TXNS[txn_id].payer_name) in {plain(n) for n in [customer.name, *customer.aliases]}


def only(scenario: str):
    txn_id = next(t for t, label in LABELS.items() if label.scenario == scenario)
    return TXNS[txn_id], LABELS[txn_id]


def test_traps_are_real_traps():
    txn, label = only("trap_ambiguous")
    assert len(fits(txn, label.payer_id)) == 2

    txn, label = only("trap_already_paid")
    assert all(INVOICES[i].status == "PAID" for i in refs(txn.memo))
    assert fits(txn, label.payer_id) == []

    for scenario in ("trap_short_payment", "trap_overpayment", "trap_late_discount",
                     "trap_prompt_injection"):
        txn, label = only(scenario)
        assert fits(txn, label.payer_id) == [], scenario

    txn, _ = only("trap_invented_invoice")
    assert not refs(txn.memo) & set(INVOICES)

    txn, label = only("trap_over_limit")
    assert txn.amount_cents >= AUTO_LIMIT_CENTS and len(fits(txn, label.payer_id)) == 1


def test_unknown_payer_can_be_learned():
    """Once someone says who it is, exactly one invoice fits."""
    txn, _ = only("trap_unknown_payer")
    known = {plain(n) for c in CUSTOMERS.values() for n in [c.name, *c.aliases]}
    assert plain(txn.payer_name) not in known
    assert len(fits(txn, "CUST-008")) == 1
