"""Running the pipeline again must write nothing new."""

import sqlite3

import pytest

from clearline import erp, loaders
from clearline.audit import AuditLog
from clearline.pipeline import run
from tests.fakes import FakeExtractor

CUSTOMERS = loaders.load_customers()
TXNS = loaders.load_bank_txns()


def ledger(conn) -> dict:
    """Everything money-related that a second run must leave alone."""
    tables = ("invoices", "decisions", "applications")
    return {t: [tuple(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY 1, 2")]
            for t in tables}


@pytest.mark.parametrize("extractor", [None, FakeExtractor()], ids=["rules", "with-model"])
def test_running_twice_changes_nothing(tmp_path, extractor):
    log = AuditLog(tmp_path / "audit.jsonl")
    conn = erp.connect(tmp_path / "erp.db")
    erp.seed(conn, CUSTOMERS, loaders.load_invoices())
    first = run(conn, TXNS, CUSTOMERS, {}, log, extractor)
    before, counts = ledger(conn), erp.counts(conn)
    conn.close()

    again = erp.connect(tmp_path / "erp.db")  # a new process: reopen and reseed
    erp.seed(again, CUSTOMERS, loaders.load_invoices())
    second = run(again, TXNS, CUSTOMERS, {}, log, extractor)
    assert ledger(again) == before
    assert erp.counts(again) == counts
    assert all(d.outcome == "EXCEPTION" for d in second.decisions)
    assert len(second.skipped) == sum(d.outcome == "AUTO" for d in first.decisions)
    again.close()


def test_the_database_itself_rejects_a_repeated_key(tmp_path):
    conn = erp.connect(tmp_path / "erp.db")
    conn.execute("INSERT INTO decisions VALUES ('key', 'BNK-1', 0, 'now')")
    for row in [("key", "BNK-2"), ("other", "BNK-1")]:  # same key, then same bank line
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO decisions VALUES (?, ?, 0, 'now')", row)
