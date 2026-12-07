"""Stand-ins for the model, so no test touches the network."""

from collections.abc import Callable

from clearline.extract import Extraction
from clearline.models import BankTxn, Claim
from clearline.rules import invoice_refs


def claim(refs=(), spans=(), pos=(), hint=None) -> Claim:
    return Claim(invoice_refs=list(refs), po_refs=list(pos), customer_hint=hint,
                 deduction_reason=None, evidence_spans=list(spans))


# What a model that reads correctly would say about each hand-written messy memo.
READINGS = {
    "PAYMENT FOR INVOICE TEN TWENTY SIX": claim(["INV-1026"], ["INVOICE TEN TWENTY SIX"]),
    "REMIT PER PURCHASE ORDER 5528": claim(pos=["PO-5528"], spans=["PURCHASE ORDER 5528"]),
    "SETTLING INVOICE NO. 1030 FOR NOVEMBER DYE LOT THANKS":
        claim(["INV-1030"], ["INVOICE NO. 1030"]),
    "INVOICE NUMBER 1032 LESS CM-22": claim(["INV-1032"], ["INVOICE NUMBER 1032"]),
    "NOV SERVICES FOR CONTOSO LABS": claim(hint="Contoso Labs LLC", spans=["CONTOSO LABS"]),
}


def reads_correctly(txn: BankTxn) -> Claim:
    if txn.memo in READINGS:
        return READINGS[txn.memo]
    refs = invoice_refs(txn.memo)
    return claim(refs, refs)


class FakeExtractor:
    def __init__(self, answer: Callable[[BankTxn], Claim | None] = reads_correctly) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def extract(self, txn: BankTxn, customer_names: list[str]) -> Extraction:
        self.asked.append(txn.id)
        found = self.answer(txn)
        return Extraction(claim=found, model_id="fake-model",
                          error=None if found else "TimeoutError: no answer")
