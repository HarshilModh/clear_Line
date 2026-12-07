import pytest

from clearline.models import Reason
from clearline.rules import invoice_refs, near_miss, reconcile, tier0, tier1
from tests.helpers import invoice, payment

TERMS = {"C": "NET30", "D": "2/10N30"}


@pytest.mark.parametrize("memo", [
    "INV1043", "inv #1043", "INV-01043", "PAYMENT INV 1043 THANKS", "REF INV:1043",
])
def test_invoice_number_spellings(memo):
    assert invoice_refs(memo) == ["INV-1043"]


@pytest.mark.parametrize("memo", [
    "INVOICE TEN FORTY THREE", "INVOICE NO. 1043", "PO 1043", "1043", "REINV1043",
])
def test_regex_leaves_the_rest_to_the_model(memo):
    assert invoice_refs(memo) == []


def test_tier0_needs_the_exact_amount():
    pool = [invoice(1001, 500_00), invoice(1002, 700_00)]
    found = tier0(payment(1200_00, "INV-1001 INV-1002"), "C", pool, TERMS)
    assert found.invoice_ids == ["INV-1001", "INV-1002"] and found.tier == 0
    assert tier0(payment(1199_99, "INV-1001 INV-1002"), "C", pool, TERMS) is None
    assert tier0(payment(500_00, "no reference"), "C", pool, TERMS) is None


def test_subset_sum_finds_the_one_combination():
    pool = [invoice(1001, 500_00), invoice(1002, 700_00), invoice(1003, 950_00)]
    [found] = tier1(payment(1450_00), "C", pool, TERMS)
    assert found.invoice_ids == ["INV-1001", "INV-1003"]


def test_two_equal_invoices_give_two_candidates():
    pool = [invoice(1001, 500_00), invoice(1002, 500_00)]
    assert len(tier1(payment(500_00), "C", pool, TERMS)) == 2


def test_a_named_invoice_is_not_ambiguous():
    pool = [invoice(1001, 500_00), invoice(1002, 500_00)]
    [found] = tier1(payment(500_00, "INV-1002"), "C", pool, TERMS)
    assert found.invoice_ids == ["INV-1002"]


def test_extra_money_is_not_spread_onto_an_invoice_the_memo_did_not_name():
    pool = [invoice(1001, 500_00), invoice(1002, 200_00)]
    assert tier1(payment(700_00, "INV-1001"), "C", pool, TERMS) == []


@pytest.mark.parametrize("days, allowed", [(0, True), (10, True), (11, False), (18, False)])
def test_discount_window(days, allowed):
    ok, adjustment = reconcile(payment(980_00, days=days), [invoice(1001, 1000_00, "D")], TERMS)
    assert ok is allowed
    if allowed:
        assert adjustment.kind == "EARLY_PAY_DISCOUNT" and adjustment.cents == 20_00


def test_discount_needs_the_terms():
    assert reconcile(payment(980_00, days=5), [invoice(1001, 1000_00, "C")], TERMS) == (False, None)


@pytest.mark.parametrize("short, method, allowed", [
    (50_00, "WIRE", True), (50_01, "WIRE", False), (51_00, "WIRE", False), (25_00, "ACH", False),
])
def test_wire_fee_limit(short, method, allowed):
    txn = payment(1000_00 - short, method=method)
    assert reconcile(txn, [invoice(1001, 1000_00)], TERMS)[0] is allowed


@pytest.mark.parametrize("cents, memo, reason", [
    (688_00, "INV-1001", Reason.AMOUNT_MISMATCH),
    (1500_00, "INV-1001", Reason.AMOUNT_MISMATCH),
    (980_00, "INV-1001", Reason.UNEARNED_DISCOUNT),
    (980_00, "", Reason.UNEARNED_DISCOUNT),
])
def test_near_misses_explain_the_exception(cents, memo, reason):
    pool = [invoice(1001, 1000_00, "D")]
    cited = pool if memo else []
    assert near_miss(payment(cents, memo, days=18), pool, cited, ["D"], TERMS).reason == reason


def test_paying_a_paid_invoice_looks_like_a_duplicate():
    paid = invoice(1001, 1000_00, status="PAID")
    found = near_miss(payment(1000_00, "INV-1001"), [], [paid], ["C"], TERMS)
    assert found.reason == Reason.POSSIBLE_DUPLICATE
