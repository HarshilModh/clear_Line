"""Append-only decision log. Each record carries the hash of the one before it.

Editing, removing or reordering a record breaks the chain from that line on. A small head
file next to the log holds the record count and the last hash, so records cut from the end,
or added without the writer, are caught too. Someone who rewrites both files can still hide
a change; a real system would keep the head where the log's writer cannot change it.

Check a log: python -m clearline.audit audit.jsonl
"""

import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from clearline.cache import canonical
from clearline.models import BankTxn, Decision

GENESIS = "0" * 64
SKIPPED = "SKIPPED_ALREADY_APPLIED"


def record_hash(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256((record["prev_hash"] + canonical(body)).encode()).hexdigest()


def input_hash(txn: BankTxn) -> str:
    return hashlib.sha256(canonical(txn.model_dump(mode="json")).encode()).hexdigest()


def head_path(path: Path) -> Path:
    """Where the record count and last hash of a log are kept: audit.jsonl -> audit.head."""
    return path.with_suffix(".head")


def _write_head(path: Path, records: int, last_hash: str) -> None:
    target = head_path(path)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(canonical({"records": records, "hash": last_hash}) + "\n")
    os.replace(temporary, target)  # whole file or nothing


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.last_hash = GENESIS
        self.records = 0
        if path.exists() and (lines := path.read_text().splitlines()):
            self.last_hash = json.loads(lines[-1])["hash"]
            self.records = len(lines)

    def _append(self, fields: dict) -> dict:
        record = {"ts": datetime.now(UTC).isoformat(), **fields, "prev_hash": self.last_hash}
        record["hash"] = record_hash(record)
        with self.path.open("a") as handle:
            handle.write(canonical(record) + "\n")
        self.last_hash = record["hash"]
        self.records += 1
        _write_head(self.path, self.records, self.last_hash)
        return record

    def decision(self, txn: BankTxn, decision: Decision) -> dict:
        candidate = decision.candidate
        data = decision.model_dump(mode="json")
        return self._append({
            "bank_txn_id": txn.id,
            "outcome": decision.outcome,
            "tier": decision.tier,
            "reason": data["reason"],
            "checks": data["checks"],
            "invoice_ids": candidate.invoice_ids if candidate else [],
            "adjustment": data["candidate"]["adjustment"] if candidate else None,
            "evidence": candidate.evidence if candidate else [],
            "idem_key": decision.idem_key,
            "model_id": decision.model_id,
            "prompt_version": decision.prompt_version,
            "claim": data["claim"],
            "input_hash": input_hash(txn),
        })

    def skipped(self, txn: BankTxn) -> dict:
        return self._append(
            {"bank_txn_id": txn.id, "outcome": SKIPPED, "input_hash": input_hash(txn)})


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify_chain(path: Path) -> tuple[bool, int | None]:
    """(True, None) if intact, else (False, number of the first bad line).

    A log that is shorter or longer than its head says is bad from the first line the
    two disagree on, which can be one past the end when records were cut.
    """
    previous = GENESIS
    lines = path.read_text().splitlines()
    for number, line in enumerate(lines, start=1):
        try:
            record = json.loads(line)
            intact = record["prev_hash"] == previous and record["hash"] == record_hash(record)
        except (ValueError, KeyError, TypeError):
            return False, number
        if not intact:
            return False, number
        previous = record["hash"]

    head = head_path(path)
    if not head.exists():
        return (True, None) if not lines else (False, len(lines) + 1)
    try:
        expected = json.loads(head.read_text())
        records, last_hash = int(expected["records"]), expected["hash"]
    except (ValueError, KeyError, TypeError):
        return False, 1
    if records != len(lines):
        return False, min(records, len(lines)) + 1
    if last_hash != previous:
        return False, max(len(lines), 1)
    return True, None


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "audit.jsonl")
    ok, bad = verify_chain(path)
    count = len(path.read_text().splitlines())
    if ok:
        print(f"{path}: chain intact, {count} records")
    elif bad and bad > count:
        print(f"{path}: BROKEN, records missing after line {count}")
    else:
        print(f"{path}: BROKEN at line {bad}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
