"""Append-only decision log. Each record carries the hash of the one before it.

Editing, removing or reordering a record breaks the chain from that line on. The chain
cannot see records cut from the end, or a whole file rebuilt from scratch.

Check a log: python -m clearline.audit audit.jsonl
"""

import hashlib
import json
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


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.last_hash = GENESIS
        if path.exists() and (lines := path.read_text().splitlines()):
            self.last_hash = json.loads(lines[-1])["hash"]

    def _append(self, fields: dict) -> dict:
        record = {"ts": datetime.now(UTC).isoformat(), **fields, "prev_hash": self.last_hash}
        record["hash"] = record_hash(record)
        with self.path.open("a") as handle:
            handle.write(canonical(record) + "\n")
        self.last_hash = record["hash"]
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
    """(True, None) if intact, else (False, number of the first bad line)."""
    previous = GENESIS
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        try:
            record = json.loads(line)
            intact = record["prev_hash"] == previous and record["hash"] == record_hash(record)
        except (ValueError, KeyError, TypeError):
            return False, number
        if not intact:
            return False, number
        previous = record["hash"]
    return True, None


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "audit.jsonl")
    ok, bad = verify_chain(path)
    count = len(path.read_text().splitlines())
    print(f"{path}: chain intact, {count} records" if ok else f"{path}: BROKEN at line {bad}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
