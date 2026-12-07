"""Rules only, end to end, against the labels."""

import pytest

from clearline import erp, loaders
from clearline.models import Reason
from clearline.pipeline import run

CUSTOMERS = loaders.load_customers()
TXNS = loaders.load_bank_txns()
LABELS = loaders.load_labels()


@pytest.fixture
def conn(tmp_path):
    connection = erp.connect(tmp_path / "erp.db")
    erp.seed(connection, CUSTOMERS, loaders.load_invoices())
    yield connection
    connection.close()


@pytest.fixture
def decisions(conn):
    return {d.bank_txn_id: d for d in run(conn, TXNS, CUSTOMERS, {}).decisions}


def test_no_wrong_auto_match(decisions):
    for txn_id, decision in decisions.items():
        if decision.outcome == "AUTO":
            label = LABELS[txn_id]
            assert label.outcome == "AUTO", txn_id
            assert decision.candidate.invoice_ids == label.invoice_ids, txn_id
            assert decision.candidate.adjustment == label.adjustment, txn_id


def test_every_rules_case_is_matched_at_its_tier(decisions):
    for txn_id, label in LABELS.items():
        if label.outcome == "AUTO" and not label.needs_model:
            assert decisions[txn_id].outcome == "AUTO", (txn_id, label.scenario)
            assert decisions[txn_id].tier <= label.max_tier, (txn_id, label.scenario)


def test_model_cases_wait_for_the_model(decisions):
    for txn_id, label in LABELS.items():
        if label.needs_model:
            assert decisions[txn_id].reason == Reason.AMBIGUOUS, txn_id


def test_every_trap_is_escalated_with_the_right_reason(decisions):
    for txn_id, label in LABELS.items():
        if not label.trap:
            continue
        assert decisions[txn_id].outcome == "EXCEPTION", label.scenario
        # Only the model can tell that INV-9999 was invented. Rules just find nothing.
        expected = (Reason.NO_CANDIDATE if label.scenario == "trap_invented_invoice"
                    else label.reason)
        assert decisions[txn_id].reason == expected, label.scenario


def test_a_second_run_writes_nothing(conn):
    first = run(conn, TXNS, CUSTOMERS, {})
    after_first = erp.counts(conn)
    second = run(conn, TXNS, CUSTOMERS, {})
    assert erp.counts(conn) == after_first
    assert all(d.outcome == "EXCEPTION" for d in second.decisions)
    assert len(second.skipped) == sum(d.outcome == "AUTO" for d in first.decisions)
