"""End to end against the labels, rules only and then with a stand-in model."""

from pathlib import Path

import pytest

from clearline import erp, loaders
from clearline.audit import AuditLog
from clearline.models import Reason
from clearline.pipeline import run
from tests.fakes import FakeExtractor, claim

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
def log(tmp_path):
    return AuditLog(tmp_path / "audit.jsonl")


@pytest.fixture
def decisions(conn, log):
    return {d.bank_txn_id: d for d in run(conn, TXNS, CUSTOMERS, {}, log).decisions}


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


def test_a_second_run_writes_nothing(conn, log):
    first = run(conn, TXNS, CUSTOMERS, {}, log)
    after_first = erp.counts(conn)
    second = run(conn, TXNS, CUSTOMERS, {}, log)
    assert erp.counts(conn) == after_first
    assert all(d.outcome == "EXCEPTION" for d in second.decisions)
    assert len(second.skipped) == sum(d.outcome == "AUTO" for d in first.decisions)


# --- With the model tier ----------------------------------------------------------------

def decide_all(conn, extractor) -> dict:
    """Run every line. The audit log goes next to the database, wherever the test put it."""
    database = Path(conn.execute("PRAGMA database_list").fetchone()["file"])
    log = AuditLog(database.with_suffix(".jsonl"))
    return {d.bank_txn_id: d for d in run(conn, TXNS, CUSTOMERS, {}, log, extractor).decisions}


def wrong_matches(decisions: dict) -> list[str]:
    return [
        txn_id for txn_id, d in decisions.items()
        if d.outcome == "AUTO" and (
            LABELS[txn_id].outcome != "AUTO"
            or d.candidate.invoice_ids != LABELS[txn_id].invoice_ids
            or d.candidate.adjustment != LABELS[txn_id].adjustment)
    ]


def test_a_good_reader_matches_everything_and_no_trap(conn):
    decisions = decide_all(conn, FakeExtractor())
    assert wrong_matches(decisions) == []
    for txn_id, label in LABELS.items():
        assert decisions[txn_id].outcome == label.outcome, label.scenario
        assert decisions[txn_id].reason == label.reason, label.scenario
        if label.needs_model:
            assert decisions[txn_id].tier == 2


def test_the_model_is_only_asked_about_lines_rules_could_not_settle(conn):
    extractor = FakeExtractor()
    decisions = decide_all(conn, extractor)
    assert all(decisions[t].tier in (None, 2) for t in extractor.asked)
    unknown = next(t for t, x in LABELS.items() if x.scenario == "trap_unknown_payer")
    assert unknown not in extractor.asked


def test_second_run_with_the_model_writes_nothing(conn):
    decide_all(conn, FakeExtractor())
    before = erp.counts(conn)
    decide_all(conn, FakeExtractor())
    assert erp.counts(conn) == before


def test_a_dead_model_fails_closed(conn):
    decisions = decide_all(conn, FakeExtractor(lambda txn: None))
    assert wrong_matches(decisions) == []
    assert sum(d.outcome == "AUTO" for d in decisions.values()) == 20
    for txn_id, label in LABELS.items():
        if label.needs_model:
            assert decisions[txn_id].reason == Reason.MODEL_UNAVAILABLE
    short = next(t for t, x in LABELS.items() if x.scenario == "trap_short_payment")
    assert decisions[short].reason == Reason.AMOUNT_MISMATCH  # rules already knew why


LIES = {
    "quotes the whole memo": lambda inv: lambda txn: claim([inv.id], [txn.memo]),
    "makes up its quote": lambda inv: lambda txn: claim([inv.id], [inv.id]),
    "lies about the PO": lambda inv: lambda txn: claim(pos=[inv.po], spans=[txn.memo]),
}


@pytest.mark.parametrize("lie", LIES)
def test_a_lying_model_cannot_force_a_wrong_match(tmp_path, lie):
    """Whatever invoice the model pushes, on every line, nothing wrong is applied."""
    for number, invoice in enumerate(loaders.load_invoices()):
        connection = erp.connect(tmp_path / f"{number}.db")
        erp.seed(connection, CUSTOMERS, loaders.load_invoices())
        decisions = decide_all(connection, FakeExtractor(LIES[lie](invoice)))
        assert wrong_matches(decisions) == [], invoice.id
        connection.close()


def test_a_model_that_names_the_wrong_company_cannot_force_a_wrong_match(tmp_path):
    for number, customer in enumerate(CUSTOMERS):
        connection = erp.connect(tmp_path / f"{number}.db")
        erp.seed(connection, CUSTOMERS, loaders.load_invoices())
        liar = FakeExtractor(lambda txn, name=customer.name: claim(hint=name, spans=[txn.memo]))
        assert wrong_matches(decide_all(connection, liar)) == [], customer.name
        connection.close()
