"""Each check passes once and fails once, against the real seeded ledger."""

from datetime import date

import pytest

from clearline import erp
from clearline.claims import spoken_numbers
from clearline.loaders import load_customers, load_invoices
from clearline.models import Adjustment, BankTxn, Candidate, Claim, Reason
from clearline.verify import check, most_specific

CUSTOMERS = load_customers()


@pytest.fixture
def conn(tmp_path):
    connection = erp.connect(tmp_path / "erp.db")
    erp.seed(connection, CUSTOMERS, load_invoices())
    yield connection
    connection.close()


def txn(cents=124_000, memo="INV-1001", payer="ALDER RIDGE", method="ACH") -> BankTxn:
    return BankTxn(id="BNK-T", date=date(2026, 12, 1), amount_cents=cents, payer_name=payer,
                   memo=memo, method=method)


def proposal(*ids, tier=0, adjustment=None) -> Candidate:
    return Candidate(tier=tier, customer_id="CUST-001", invoice_ids=sorted(ids),
                     adjustment=adjustment, evidence=[])


def claim(refs=(), spans=(), pos=(), hint=None) -> Claim:
    return Claim(invoice_refs=list(refs), po_refs=list(pos), customer_hint=hint,
                 deduction_reason=None, evidence_spans=list(spans))


def failures(checks) -> dict:
    return {c.name: c.reason for c in checks if not c.passed}


def test_a_clean_match_passes_every_check(conn):
    checks = check(txn(), proposal("INV-1001"), conn, CUSTOMERS)
    assert failures(checks) == {}
    assert [c.name for c in checks] == [
        "invoices_exist", "invoices_open", "belongs_to_payer", "amount_reconciles",
        "unique_fit", "not_applied", "under_limit"]


def test_invented_invoice(conn):
    checks = check(txn(memo="INV-9999"), proposal("INV-9999"), conn, CUSTOMERS)
    assert most_specific([c.reason for c in checks]) == Reason.MODEL_UNVERIFIED
    assert not next(c for c in checks if c.name == "invoices_exist").passed


def test_another_customers_invoice(conn):
    checks = check(txn(memo="", payer="BLUEFIN LOG"), proposal("INV-1001"), conn, CUSTOMERS)
    assert failures(checks)["belongs_to_payer"] == Reason.MODEL_UNVERIFIED


def test_unknown_payer_owns_nothing(conn):
    checks = check(txn(payer="GPB PAYABLES"), proposal("INV-1001"), conn, CUSTOMERS)
    assert "belongs_to_payer" in failures(checks)


def test_paid_invoice(conn):
    paid = next(i for i in load_invoices() if i.status == "PAID")
    line = txn(cents=paid.amount_cents, memo=paid.id, payer="EVERPINE MED GRP")
    checks = check(line, proposal(paid.id), conn, CUSTOMERS)
    assert failures(checks)["invoices_open"] == Reason.POSSIBLE_DUPLICATE


def test_wrong_amount(conn):
    checks = check(txn(cents=100_000), proposal("INV-1001"), conn, CUSTOMERS)
    assert failures(checks) == {"amount_reconciles": Reason.AMOUNT_MISMATCH}


def test_a_made_up_adjustment_is_refused(conn):
    fee = Adjustment(kind="WIRE_FEE", cents=2_000)
    checks = check(txn(cents=122_000), proposal("INV-1001", adjustment=fee), conn, CUSTOMERS)
    assert "amount_reconciles" in failures(checks)  # ACH payments carry no wire fee


def test_over_the_limit(conn):
    big = next(i for i in load_invoices() if i.amount_cents == 120_000_00)
    line = txn(cents=big.amount_cents, memo=big.id, payer="FALCON CREST")
    checks = check(line, proposal(big.id), conn, CUSTOMERS)
    assert failures(checks) == {"under_limit": Reason.OVER_LIMIT}


def test_two_equal_invoices_are_ambiguous(conn):
    line = txn(cents=512_500, memo="MONTHLY PAYMENT", payer="FALCON CREST")
    pair = [i.id for i in load_invoices() if i.amount_cents == 512_500]
    checks = check(line, proposal(pair[0], tier=1), conn, CUSTOMERS)
    assert failures(checks) == {"unique_fit": Reason.AMBIGUOUS}


def test_already_applied_line(conn):
    with conn:
        conn.execute("INSERT INTO decisions VALUES ('k', 'BNK-T', 0, 'now')")
    checks = check(txn(), proposal("INV-1001"), conn, CUSTOMERS)
    assert failures(checks) == {"not_applied": Reason.POSSIBLE_DUPLICATE}


# --- Tier 2: the claim has to be backed by the memo ----------------------------------------

DUNMORE = "PAYMENT FOR INVOICE TEN TWENTY SIX"


def dunmore(memo=DUNMORE) -> BankTxn:
    return txn(cents=275_000, memo=memo, payer="DUNMORE DATA")


def test_a_quoted_number_breaks_the_tie(conn):
    said = claim(refs=["INV-1026"], spans=["INVOICE TEN TWENTY SIX"])
    checks = check(dunmore(), proposal("INV-1026", tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks) == {}


def test_fabricated_quote_is_rejected(conn):
    said = claim(refs=["INV-1026"], spans=["INV-1026"])
    checks = check(dunmore(), proposal("INV-1026", tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks)["evidence_real"] == Reason.MODEL_UNVERIFIED


@pytest.mark.parametrize("span", ["THANKS", "PAYMENT"])
def test_a_real_but_unrelated_quote_cannot_pick_an_invoice(conn, span):
    said = claim(refs=["INV-1026"], spans=[span])
    line = dunmore("PAYMENT FOR TWO ITEMS, THANKS")
    checks = check(line, proposal("INV-1026", tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks)["evidence_supports"] == Reason.MODEL_UNVERIFIED


def test_claim_and_candidate_must_agree(conn):
    said = claim(refs=["INV-1026"], spans=["TEN TWENTY SIX"])
    checks = check(dunmore(), proposal("INV-1025", tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks)["unique_fit"] == Reason.MODEL_UNVERIFIED


def test_tier2_without_a_claim_fails(conn):
    checks = check(dunmore(), proposal("INV-1026", tier=2), conn, CUSTOMERS)
    assert "evidence_real" in failures(checks)


def parent_payment(memo: str) -> BankTxn:
    return txn(cents=620_000, memo=memo, payer="NORTHWIND HLDGS")


def contoso_invoice() -> str:
    return next(i.id for i in load_invoices()
                if i.amount_cents == 620_000 and i.customer_id == "CUST-007")


def test_a_quoted_customer_name_narrows_the_group(conn):
    said = claim(hint="Contoso Labs LLC", spans=["CONTOSO LABS"])
    checks = check(parent_payment("NOV SERVICES FOR CONTOSO LABS"),
                   proposal(contoso_invoice(), tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks) == {}


def test_an_unquoted_customer_hint_is_ignored(conn):
    said = claim(hint="Contoso Labs LLC", spans=["NOV SERVICES"])
    checks = check(parent_payment("NOV SERVICES"), proposal(contoso_invoice(), tier=2),
                   conn, CUSTOMERS, claim=said)
    assert failures(checks) == {"unique_fit": Reason.AMBIGUOUS}


@pytest.mark.parametrize("words, number", [
    ("TEN TWENTY SIX", 1026), ("ten-forty-two", 1042), ("ONE ZERO TWO SIX", 1026),
    ("TEN OH FIVE", 1005), ("invoice TWELVE FIFTEEN please", 1215),
])
def test_spoken_numbers(words, number):
    assert number in spoken_numbers(words)


@pytest.mark.parametrize("memo, span", [
    ("REF 10260", "1026"),                  # a slice of a longer number
    ("ACCT 4410265", "1026"),
    ("TEN TWENTY SIXTEEN", "TEN TWENTY SIX"),  # a slice of a longer word
])
def test_a_slice_of_a_longer_number_supports_nothing(conn, memo, span):
    said = claim(refs=["INV-1026"], spans=[span])
    checks = check(dunmore(memo), proposal("INV-1026", tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks)["evidence_supports"] == Reason.MODEL_UNVERIFIED


def test_a_slice_of_a_longer_name_does_not_narrow(conn):
    said = claim(hint="Contoso Labs LLC", spans=["CONTOSO"])
    checks = check(parent_payment("DINNER AT CONTOSOLAND PARK"),
                   proposal(contoso_invoice(), tier=2), conn, CUSTOMERS, claim=said)
    assert failures(checks) == {"unique_fit": Reason.AMBIGUOUS}
