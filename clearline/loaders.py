"""Read the CSV and JSON files in data/ into typed records."""

import csv
import json
from pathlib import Path

from clearline.models import BankTxn, Customer, Invoice, Label, TaughtMatch, to_cents
from config import DATA_DIR


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def load_customers(data_dir: Path = DATA_DIR) -> list[Customer]:
    return [
        Customer(
            id=row["id"],
            name=row["name"],
            aliases=[a for a in row["aliases"].split("|") if a],
            parent_id=row["parent_id"] or None,
            terms=row["terms"],
        )
        for row in _rows(data_dir / "customers.csv")
    ]


def load_invoices(data_dir: Path = DATA_DIR) -> list[Invoice]:
    return [
        Invoice(
            id=row["id"],
            customer_id=row["customer_id"],
            issue_date=row["issue_date"],
            due_date=row["due_date"],
            amount_cents=to_cents(row["amount"]),
            open_cents=to_cents(row["open_amount"]),
            status=row["status"],
            po=row["po"] or None,
        )
        for row in _rows(data_dir / "invoices.csv")
    ]


def load_bank_txns(data_dir: Path = DATA_DIR) -> list[BankTxn]:
    return [
        BankTxn(
            id=row["id"],
            date=row["date"],
            amount_cents=to_cents(row["amount"]),
            payer_name=row["payer_name"],
            memo=row["memo"],
            method=row["method"],
        )
        for row in _rows(data_dir / "bank_txns.csv")
    ]


def load_aliases(data_dir: Path = DATA_DIR) -> dict[str, list[str]]:
    """Payer names learned from human corrections, by customer id."""
    return json.loads((data_dir / "aliases.json").read_text())


def load_taught(data_dir: Path = DATA_DIR) -> list[TaughtMatch]:
    """Rules learned from human corrections."""
    path = data_dir / "learned_rules.json"
    return [TaughtMatch.model_validate(r) for r in json.loads(path.read_text())]


def load_labels(data_dir: Path = DATA_DIR) -> dict[str, Label]:
    raw = json.loads((data_dir / "labels.json").read_text())
    return {txn_id: Label.model_validate(value) for txn_id, value in raw.items()}
