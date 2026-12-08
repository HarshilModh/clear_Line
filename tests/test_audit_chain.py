import json

import pytest

from clearline import erp, loaders
from clearline.audit import (
    GENESIS, SKIPPED, AuditLog, head_path, read, record_hash, verify_chain,
)
from clearline.pipeline import run
from tests.fakes import FakeExtractor

CUSTOMERS = loaders.load_customers()
TXNS = loaders.load_bank_txns()


@pytest.fixture
def conn(tmp_path):
    connection = erp.connect(tmp_path / "erp.db")
    erp.seed(connection, CUSTOMERS, loaders.load_invoices())
    yield connection
    connection.close()


@pytest.fixture
def path(tmp_path, conn):
    target = tmp_path / "audit.jsonl"
    run(conn, TXNS, CUSTOMERS, {}, AuditLog(target), FakeExtractor())
    return target


def test_every_line_is_recorded_and_the_chain_holds(path):
    records = read(path)
    assert [r["bank_txn_id"] for r in records] == [t.id for t in TXNS]
    assert records[0]["prev_hash"] == GENESIS
    assert verify_chain(path) == (True, None)


def test_a_model_match_records_what_an_auditor_needs(path):
    record = next(r for r in read(path) if r["tier"] == 2)
    assert record["model_id"] == "fake-model" and record["prompt_version"] == "extract_v1"
    assert record["evidence"] and record["idem_key"] and len(record["input_hash"]) == 64
    assert all(c["passed"] for c in record["checks"])


def test_a_later_run_continues_the_same_chain(path, conn):
    first = len(read(path))
    run(conn, TXNS, CUSTOMERS, {}, AuditLog(path), FakeExtractor())
    records = read(path)
    assert len(records) == first + len(TXNS)
    assert sum(r["outcome"] == SKIPPED for r in records) == 25
    assert verify_chain(path) == (True, None)


def rewrite(path, change) -> None:
    lines = path.read_text().splitlines()
    path.write_text("".join(line + "\n" for line in change(lines)))


def edit_outcome(lines):
    record = json.loads(lines[4])
    record["invoice_ids"] = ["INV-9999"]
    return [*lines[:4], json.dumps(record), *lines[5:]]


@pytest.mark.parametrize("change, bad_line", [
    (edit_outcome, 5),
    (lambda lines: lines[:4] + lines[5:], 5),                          # one removed
    (lambda lines: lines[:4] + [lines[5], lines[4]] + lines[6:], 5),   # two swapped
    (lambda lines: lines[:4] + ["not json"] + lines[5:], 5),
])
def test_tampering_is_caught_at_the_first_bad_line(path, change, bad_line):
    rewrite(path, change)
    assert verify_chain(path) == (False, bad_line)


def test_the_head_file_tracks_the_log(path):
    head = json.loads(head_path(path).read_text())
    assert head == {"records": len(TXNS), "hash": read(path)[-1]["hash"]}


def test_records_cut_from_the_end_are_caught(path):
    """Every remaining line still chains correctly. Only the head can tell."""
    rewrite(path, lambda lines: lines[:-3])
    assert verify_chain(path) == (False, len(TXNS) - 2)


def test_a_record_added_without_the_writer_is_caught(path):
    def forge(lines):
        record = {**json.loads(lines[-1]), "bank_txn_id": "BNK-FAKE"}
        record["prev_hash"] = record.pop("hash")
        record["hash"] = record_hash(record)
        return [*lines, json.dumps(record)]

    rewrite(path, forge)
    assert verify_chain(path) == (False, len(TXNS) + 1)


def test_a_missing_head_is_not_trusted(path):
    head_path(path).unlink()
    assert verify_chain(path) == (False, len(TXNS) + 1)


def test_an_empty_log_needs_no_head(tmp_path):
    empty = tmp_path / "audit.jsonl"
    empty.write_text("")
    assert verify_chain(empty) == (True, None)
