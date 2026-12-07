"""Small builders shared by the tests."""

from datetime import date, timedelta

from clearline.models import BankTxn, Invoice

ISSUED = date(2026, 11, 2)


def invoice(number: int, cents: int, customer: str = "C", issued: date = ISSUED,
            status: str = "OPEN") -> Invoice:
    return Invoice(id=f"INV-{number:04d}", customer_id=customer, issue_date=issued,
                   due_date=issued + timedelta(days=30), amount_cents=cents,
                   open_cents=0 if status == "PAID" else cents, status=status, po=None)


def payment(cents: int, memo: str = "", days: int = 20, method: str = "ACH",
            payer: str = "ALDER RIDGE") -> BankTxn:
    return BankTxn(id="BNK-T", date=ISSUED + timedelta(days=days), amount_cents=cents,
                   payer_name=payer, memo=memo, method=method)
