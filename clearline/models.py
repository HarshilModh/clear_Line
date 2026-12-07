"""Typed records that cross module boundaries. All money is in integer cents."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from config import DISCOUNT_RATE

Terms = Literal["NET30", "2/10N30"]
Method = Literal["ACH", "WIRE", "CHECK"]
Outcome = Literal["AUTO", "EXCEPTION"]
# HUMAN: a person resolved an exception. Only the pipeline can produce AUTO.
DecidedBy = Literal["AUTO", "EXCEPTION", "HUMAN"]


def to_cents(amount: str) -> int:
    """Parse "1,240.50" into 124050 without ever using a float."""
    value = Decimal(amount.replace(",", "")) * 100
    if value != value.to_integral_value():
        raise ValueError(f"amount has fractions of a cent: {amount}")
    return int(value)


def format_cents(cents: int) -> str:
    """Format 124050 as "1240.50"."""
    return f"{Decimal(cents) / 100:.2f}"


def discounted_cents(open_cents: int) -> int:
    """Amount due on one invoice when the early-payment discount is taken."""
    due = Decimal(open_cents) * (1 - DISCOUNT_RATE)
    return int(due.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


class Reason(StrEnum):
    """Why a bank line went to a human."""

    AMBIGUOUS = "AMBIGUOUS"
    POSSIBLE_DUPLICATE = "POSSIBLE_DUPLICATE"
    AMOUNT_MISMATCH = "AMOUNT_MISMATCH"
    UNEARNED_DISCOUNT = "UNEARNED_DISCOUNT"
    OVER_LIMIT = "OVER_LIMIT"
    NO_CANDIDATE = "NO_CANDIDATE"
    MODEL_UNVERIFIED = "MODEL_UNVERIFIED"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"


class Customer(BaseModel):
    id: str
    name: str
    aliases: list[str]
    parent_id: str | None
    terms: Terms


class Invoice(BaseModel):
    id: str
    customer_id: str
    issue_date: date
    due_date: date
    amount_cents: int
    open_cents: int
    status: Literal["OPEN", "PAID"]
    po: str | None


class BankTxn(BaseModel):
    id: str
    date: date
    amount_cents: int
    payer_name: str
    memo: str
    method: Method


class Adjustment(BaseModel):
    """The one allowed reason a payment may be less than the open balance."""

    kind: Literal["EARLY_PAY_DISCOUNT", "WIRE_FEE"]
    cents: int


class Candidate(BaseModel):
    """What a tier proposes. It is not a decision until verify.py passes it."""

    tier: Literal[0, 1, 2] | None  # None means a person chose
    customer_id: str
    invoice_ids: list[str]
    adjustment: Adjustment | None
    evidence: list[str]


class Claim(BaseModel):
    """What the model says the memo says. Every field is unverified."""

    invoice_refs: list[str]
    po_refs: list[str]
    customer_hint: str | None
    deduction_reason: str | None
    evidence_spans: list[str]


class Check(BaseModel):
    name: str
    passed: bool
    detail: str
    reason: Reason | None = None  # set when this failure explains the exception


class Decision(BaseModel):
    bank_txn_id: str
    outcome: DecidedBy
    tier: int | None
    candidate: Candidate | None
    reason: Reason | None
    checks: list[Check]
    idem_key: str | None
    model_id: str | None
    prompt_version: str | None
    claim: Claim | None = None  # what the model said, kept even when it is refused


class TaughtMatch(BaseModel):
    """A rule learned from a person: this payer, this memo, this amount, these invoices."""

    customer_id: str
    memo: str
    amount_cents: int
    invoice_ids: list[str]


class Label(BaseModel):
    """The known right answer for one bank line, written when the line is generated."""

    scenario: str
    trap: bool
    needs_model: bool
    payer_id: str | None
    outcome: Outcome
    invoice_ids: list[str] = []
    adjustment: Adjustment | None = None
    max_tier: int | None = None
    reason: Reason | None = None
