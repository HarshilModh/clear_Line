import pytest

from clearline.customers import match, normalize, resolve
from clearline.loaders import load_bank_txns, load_customers, load_labels
from clearline.models import Customer

CUSTOMERS = load_customers()


@pytest.mark.parametrize("raw, expected", [
    ("Contoso Labs LLC", "CONTOSO LABS"),
    ("CONTOSO LABS, L.L.C.", "CONTOSO LABS"),
    ("Northwind Hldgs Inc.", "NORTHWIND HOLDINGS"),
    ("Cedar Hollow Foods Co", "CEDAR HOLLOW FOODS"),
    ("INC", ""),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_every_labeled_payer_resolves_to_the_right_customer():
    labels = load_labels()
    for txn in load_bank_txns():
        found = match(txn.payer_name, CUSTOMERS)
        assert (found.id if found else None) == labels[txn.id].payer_id, txn.payer_name


def test_small_typo_is_forgiven():
    assert match("ALDER RIDGE SUPLY", CUSTOMERS).id == "CUST-001"


@pytest.mark.parametrize("payer", [
    "SUPPLY", "LABS", "PARTNERS", "HOLDINGS", "GPB PAYABLES", "ACME HOLDINGS", "", "LLC",
])
def test_partial_or_unknown_names_are_not_guessed(payer):
    assert resolve(payer, CUSTOMERS) == []


def test_learned_alias_resolves():
    learned = {"CUST-008": ["GPB PAYABLES"]}
    assert match("GPB Payables", CUSTOMERS, learned).id == "CUST-008"


def test_a_name_claimed_by_two_customers_is_not_guessed():
    learned = {"CUST-001": ["GPB PAYABLES"], "CUST-008": ["GPB PAYABLES"]}
    assert match("GPB PAYABLES", CUSTOMERS, learned) is None


def test_two_near_equal_names_are_not_guessed():
    """Both score high, neither leads by enough."""
    twins = [
        Customer(id=i, name=name, aliases=[], parent_id=None, terms="NET30")
        for i, name in [("A", "Redwood Freight 10"), ("B", "Redwood Freight 11")]
    ]
    assert match("REDWOOD FREIGHT 1", twins) is None


def ids(payer: str) -> list[str]:
    return [c.id for c in resolve(payer, CUSTOMERS)]


def test_parent_may_pay_for_subsidiaries():
    assert ids("NORTHWIND HLDGS") == ["CUST-012", "CUST-007", "CUST-011"]


def test_subsidiary_sees_its_parent_but_not_its_sister():
    assert ids("CONTOSO LABS") == ["CUST-007", "CUST-012"]
