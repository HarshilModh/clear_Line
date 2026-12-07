"""SQLite mock ERP (the accounting system of record).

Writes are idempotent: the same payment applied twice changes nothing the second time.
"""

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from clearline.models import Adjustment, BankTxn, Customer, Decision, Invoice, discounted_cents

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, parent_id TEXT, terms TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invoices (
  id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
  issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
  amount_cents INTEGER NOT NULL, open_cents INTEGER NOT NULL CHECK (open_cents >= 0),
  status TEXT NOT NULL CHECK (status IN ('OPEN', 'PAID')), po TEXT);
CREATE TABLE IF NOT EXISTS decisions (
  idem_key TEXT PRIMARY KEY,
  bank_txn_id TEXT NOT NULL UNIQUE,
  tier INTEGER,
  created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS applications (
  idem_key TEXT NOT NULL REFERENCES decisions(idem_key),
  invoice_id TEXT NOT NULL REFERENCES invoices(id),
  applied_cents INTEGER NOT NULL, adjustment_kind TEXT, adjustment_cents INTEGER NOT NULL,
  PRIMARY KEY (idem_key, invoice_id));
CREATE TABLE IF NOT EXISTS exceptions (
  bank_txn_id TEXT PRIMARY KEY, reason TEXT NOT NULL, detail_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'OPEN', resolution_json TEXT);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def seed(conn: sqlite3.Connection, customers: list[Customer], invoices: list[Invoice]) -> None:
    """Load the ledger. Existing rows are kept, so reseeding never reopens a paid invoice."""
    with conn:
        conn.executemany(
            "INSERT OR IGNORE INTO customers VALUES (?, ?, ?, ?)",
            [(c.id, c.name, c.parent_id, c.terms) for c in customers],
        )
        conn.executemany(
            "INSERT OR IGNORE INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(i.id, i.customer_id, i.issue_date.isoformat(), i.due_date.isoformat(),
              i.amount_cents, i.open_cents, i.status, i.po) for i in invoices],
        )


def get_invoice(conn: sqlite3.Connection, invoice_id: str) -> Invoice | None:
    row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    return Invoice(**dict(row)) if row else None


def open_invoices(conn: sqlite3.Connection, customer_ids: list[str]) -> list[Invoice]:
    marks = ",".join("?" * len(customer_ids))
    rows = conn.execute(
        f"SELECT * FROM invoices WHERE status = 'OPEN' AND customer_id IN ({marks}) ORDER BY id",
        customer_ids,
    )
    return [Invoice(**dict(row)) for row in rows]


def is_applied(conn: sqlite3.Connection, bank_txn_id: str) -> bool:
    query = "SELECT 1 FROM decisions WHERE bank_txn_id = ?"
    return conn.execute(query, (bank_txn_id,)).fetchone() is not None


def idempotency_key(txn: BankTxn, invoice_ids: list[str], adjustment: Adjustment | None) -> str:
    parts = [txn.id, ",".join(sorted(invoice_ids)), str(txn.amount_cents),
             str(adjustment.cents if adjustment else 0)]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def _split(invoices: list[Invoice], adjustment: Adjustment | None) -> list[tuple[Invoice, int]]:
    """Pair each invoice with its share of the adjustment."""
    if adjustment is None:
        return [(i, 0) for i in invoices]
    if adjustment.kind == "EARLY_PAY_DISCOUNT":
        return [(i, i.open_cents - discounted_cents(i.open_cents)) for i in invoices]
    largest = max(invoices, key=lambda i: i.open_cents)  # one wire fee, booked once
    return [(i, adjustment.cents if i.id == largest.id else 0) for i in invoices]


def apply(conn: sqlite3.Connection, txn: BankTxn, decision: Decision) -> bool:
    """Write one verified match in a single transaction.

    Returns False and changes nothing if this bank line was already applied.
    Raises ValueError, and writes nothing, if the match does not hold against the ledger.
    """
    candidate = decision.candidate
    if decision.outcome not in ("AUTO", "HUMAN") or candidate is None:
        raise ValueError(f"{txn.id}: only a verified match can be applied")
    if any(not check.passed for check in decision.checks):
        raise ValueError(f"{txn.id}: a check failed, refusing to write")

    key = idempotency_key(txn, candidate.invoice_ids, candidate.adjustment)
    kind = candidate.adjustment.kind if candidate.adjustment else None
    with conn:  # commits on success, rolls back on any error
        inserted = conn.execute(
            "INSERT OR IGNORE INTO decisions VALUES (?, ?, ?, ?)",
            (key, txn.id, candidate.tier, datetime.now(UTC).isoformat()),
        ).rowcount
        if not inserted:
            return False

        invoices = [get_invoice(conn, i) for i in sorted(set(candidate.invoice_ids))]
        if not invoices or any(i is None or i.status != "OPEN" for i in invoices):
            raise ValueError(f"{txn.id}: every invoice must exist and be open")
        shares = _split(invoices, candidate.adjustment)
        stated = candidate.adjustment.cents if candidate.adjustment else 0
        if sum(share for _, share in shares) != stated:
            raise ValueError(f"{txn.id}: adjustment does not match the invoices")
        cash = sum(invoice.open_cents - share for invoice, share in shares)
        if cash != txn.amount_cents:
            raise ValueError(f"{txn.id}: would book {cash} cents, bank received {txn.amount_cents}")

        for invoice, share in shares:
            conn.execute(
                "INSERT INTO applications VALUES (?, ?, ?, ?, ?)",
                (key, invoice.id, invoice.open_cents - share, kind if share else None, share),
            )
            conn.execute(
                "UPDATE invoices SET open_cents = 0, status = 'PAID' WHERE id = ?", (invoice.id,)
            )
        # A booked line is no longer waiting for anyone.
        conn.execute("UPDATE exceptions SET status = 'RESOLVED' WHERE bank_txn_id = ?", (txn.id,))
    return True


def raise_exception(conn: sqlite3.Connection, decision: Decision) -> None:
    """Queue a line for a human. Rerunning replaces the entry instead of adding one."""
    if decision.reason is None:
        raise ValueError(f"{decision.bank_txn_id}: an exception needs a reason code")
    detail = json.dumps(decision.model_dump(mode="json"))
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO exceptions (bank_txn_id, reason, detail_json) VALUES (?, ?, ?)",
            (decision.bank_txn_id, decision.reason.value, detail),
        )


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    queries = {
        "decisions": "SELECT COUNT(*) FROM decisions",
        "applications": "SELECT COUNT(*) FROM applications",
        "open_exceptions": "SELECT COUNT(*) FROM exceptions WHERE status = 'OPEN'",
        "open_invoices": "SELECT COUNT(*) FROM invoices WHERE status = 'OPEN'",
    }
    return {name: conn.execute(sql).fetchone()[0] for name, sql in queries.items()}
