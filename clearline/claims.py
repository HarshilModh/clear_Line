"""Read the model's claims strictly: a claim counts only if the memo text backs it up."""

import re

from clearline.customers import normalize
from clearline.models import BankTxn, Candidate, Claim, Customer, Invoice, Terms
from clearline.rules import candidate, fits, invoice_id, invoice_refs, reconcile

_UNITS = {w: n for n, w in enumerate(
    ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
     "fourteen fifteen sixteen seventeen eighteen nineteen").split())} | {"oh": 0}
_TENS = {w: n * 10 for n, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split(), start=2)}


def spoken_numbers(text: str) -> set[int]:
    """Numbers said in words: "ten twenty six" -> {1026}, "one zero two six" -> {1026}."""
    words = re.findall(r"[a-z]+", text.lower())
    numbers, digits, i = set(), "", 0
    while i < len(words):
        word = words[i]
        if word in _TENS:
            value = _TENS[word]
            if i + 1 < len(words) and 0 < _UNITS.get(words[i + 1], 0) < 10:
                value += _UNITS[words[i + 1]]
                i += 1
            digits += str(value)
        elif word in _UNITS:
            digits += str(_UNITS[word])
        elif digits:
            numbers.add(int(digits))
            digits = ""
        i += 1
    if digits:
        numbers.add(int(digits))
    return numbers


def numbers_in(text: str) -> set[int]:
    return {int(n) for n in re.findall(r"\d+", text)} | spoken_numbers(text)


def claimed_number(ref: str) -> int | None:
    """The number inside "INV-1026", "1026" or "PO-5528"."""
    found = re.findall(r"\d+", ref)
    return int(found[-1]) if found else None


def real_spans(claim: Claim, memo: str) -> list[str]:
    return [s for s in claim.evidence_spans if s.strip() and s.lower() in memo.lower()]


def unsupported_refs(claim: Claim, memo: str) -> list[str]:
    """Invoice and PO claims whose number appears in none of the real quotes.

    The number must also be a whole number in the memo, so quoting "1026" out of "10260"
    supports nothing.
    """
    quoted: set[int] = set()
    for span in real_spans(claim, memo):
        quoted |= numbers_in(span)
    quoted &= numbers_in(memo)
    refs = [*claim.invoice_refs, *claim.po_refs]
    return [r for r in refs if claimed_number(r) not in quoted]


def supported_hint(
    claim: Claim, memo: str, customers: list[Customer], learned: dict[str, list[str]] | None = None
) -> Customer | None:
    """The hinted customer, only if a real quote contains its name or an alias.

    A hint with no such quote is ignored. It can narrow a choice, never prove ownership.
    """
    customer = next((c for c in customers if c.name == claim.customer_hint), None)
    if customer is None:
        return None
    names = [customer.name, *customer.aliases, *(learned or {}).get(customer.id, [])]
    quotes = [f" {normalize(s)} " for s in real_spans(claim, memo)]
    whole = f" {normalize(memo)} "  # the name must be whole words in the memo too
    wanted = [f" {n} " for name in names if (n := normalize(name))]
    if any(n in whole and n in q for n in wanted for q in quotes):
        return customer
    return None


def named_invoices(memo: str, claim: Claim | None, ledger: list[Invoice]) -> list[str]:
    """Invoices the memo points at: written plainly, or claimed by number or PO."""
    named = invoice_refs(memo)
    if claim:
        for ref in claim.invoice_refs:
            number = claimed_number(ref)
            named.append(invoice_id(number) if number is not None else ref)
        for ref in claim.po_refs:
            matches = [i.id for i in ledger if i.po and claimed_number(i.po) == claimed_number(ref)]
            named.extend(matches or [ref])  # an unknown PO stays, and fails "invoices exist"
    return list(dict.fromkeys(named))


def tier2(
    txn: BankTxn, payer_id: str, pool: list[Invoice], claim: Claim, customers: list[Customer],
    learned: dict[str, list[str]] | None = None,
) -> list[Candidate]:
    """Turn claims into candidates. Empty when the claim adds nothing to go on.

    A named invoice is proposed even if it is missing, paid or does not add up, so that
    verify.py can say exactly why it is refused.
    """
    terms: dict[str, Terms] = {c.id: c.terms for c in customers}
    quotes = real_spans(claim, txn.memo)
    named = named_invoices(txn.memo, claim, pool)
    if named:
        found = [i for i in pool if i.id in named]
        adjustment = reconcile(txn, found, terms)[1] if len(found) == len(named) else None
        return [Candidate(tier=2, customer_id=payer_id, invoice_ids=sorted(named),
                          adjustment=adjustment, evidence=quotes)]
    hint = supported_hint(claim, txn.memo, customers, learned)
    if hint is None:
        return []
    narrowed = [i for i in pool if i.customer_id == hint.id]
    return [candidate(2, payer_id, fit, quotes) for fit in fits(txn, narrowed, terms, [])]
