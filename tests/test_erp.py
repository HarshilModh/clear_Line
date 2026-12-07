from datetime import date

import pytest

from clearline import erp
from clearline.loaders import load_customers, load_invoices
from clearline.models import Adjustment, BankTxn, Candidate, Check, Decision


@pytest.fixture
def conn(tmp_path):
    connection = erp.connect(tmp_path / "erp.db")
    erp.seed(connection, load_customers(), load_invoices())
    yield connection
    connection.close()


def payment(cents: int, txn_id: str = "BNK-T1") -> BankTxn:
    return BankTxn(id=txn_id, date=date(2026, 12, 1), amount_cents=cents,
                   payer_name="ALDER RIDGE", memo="", method="WIRE")


def auto(txn: BankTxn, invoice_ids: list[str], adjustment=None, passed=True) -> Decision:
    candidate = Candidate(tier=1, customer_id="CUST-001", invoice_ids=invoice_ids,
                          adjustment=adjustment, evidence=[])
    return Decision(bank_txn_id=txn.id, outcome="AUTO", tier=1, candidate=candidate, reason=None,
                    checks=[Check(name="t", passed=passed, detail="")], idem_key=None,
                    model_id=None, prompt_version=None)


def test_seed_loads_the_ledger(conn):
    assert erp.counts(conn) == {
        "decisions": 0, "applications": 0, "open_exceptions": 0, "open_invoices": 44}


def test_apply_pays_the_invoice_once(conn):
    txn = payment(124_000)
    assert erp.apply(conn, txn, auto(txn, ["INV-1001"])) is True
    after_first = erp.counts(conn)
    assert erp.apply(conn, txn, auto(txn, ["INV-1001"])) is False
    assert erp.counts(conn) == after_first
    assert erp.get_invoice(conn, "INV-1001").status == "PAID"
    assert erp.is_applied(conn, txn.id)


def test_the_same_bank_line_cannot_pay_something_else(conn):
    txn = payment(124_000)
    erp.apply(conn, txn, auto(txn, ["INV-1001"]))
    assert erp.apply(conn, txn, auto(txn, ["INV-1002"])) is False
    assert erp.get_invoice(conn, "INV-1002").status == "OPEN"


def test_reseeding_does_not_reopen_a_paid_invoice(conn):
    txn = payment(124_000)
    erp.apply(conn, txn, auto(txn, ["INV-1001"]))
    erp.seed(conn, load_customers(), load_invoices())
    assert erp.get_invoice(conn, "INV-1001").status == "PAID"


def test_wire_fee_closes_the_invoice_and_is_booked(conn):
    txn = payment(121_500)
    erp.apply(conn, txn, auto(txn, ["INV-1001"], Adjustment(kind="WIRE_FEE", cents=2_500)))
    row = conn.execute("SELECT * FROM applications").fetchone()
    assert (row["applied_cents"], row["adjustment_cents"]) == (121_500, 2_500)
    assert erp.get_invoice(conn, "INV-1001").open_cents == 0


@pytest.mark.parametrize("cents, invoice_ids, passed", [
    (124_001, ["INV-1001"], True),    # cash does not add up
    (124_000, ["INV-9999"], True),    # no such invoice
    (124_000, ["INV-1001"], False),   # a check failed
    (124_000, [], True),              # nothing to pay
])
def test_bad_matches_write_nothing(conn, cents, invoice_ids, passed):
    txn = payment(cents)
    with pytest.raises(ValueError):
        erp.apply(conn, txn, auto(txn, invoice_ids, passed=passed))
    assert erp.counts(conn)["decisions"] == 0
    assert erp.get_invoice(conn, "INV-1001").status == "OPEN"


def test_a_paid_invoice_cannot_be_paid_again(conn):
    first, second = payment(124_000, "BNK-A"), payment(124_000, "BNK-B")
    erp.apply(conn, first, auto(first, ["INV-1001"]))
    with pytest.raises(ValueError):
        erp.apply(conn, second, auto(second, ["INV-1001"]))
    assert erp.counts(conn)["decisions"] == 1


def test_exceptions_do_not_pile_up_on_rerun(conn):
    decision = Decision(bank_txn_id="BNK-X", outcome="EXCEPTION", tier=None, candidate=None,
                        reason="NO_CANDIDATE", checks=[], idem_key=None, model_id=None,
                        prompt_version=None)
    erp.raise_exception(conn, decision)
    erp.raise_exception(conn, decision)
    assert erp.counts(conn)["open_exceptions"] == 1
