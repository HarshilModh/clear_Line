"""Turn the payer name the bank shows into a customer. When unsure, return nothing."""

import re

from rapidfuzz import fuzz

from clearline.models import Customer
from config import NAME_MATCH_MIN_LEAD, NAME_MATCH_MIN_SCORE

SUFFIXES = {"INC", "LLC", "LTD", "CORP", "CO"}
REWRITES = {"HLDGS": "HOLDINGS"}


def normalize(name: str) -> str:
    """Uppercase, drop punctuation and trailing legal suffixes."""
    text = re.sub(r"[.']", "", name.upper())  # so "L.L.C." reads as "LLC"
    words = [REWRITES.get(w, w) for w in re.sub(r"[^A-Z0-9]+", " ", text).split()]
    while words and words[-1] in SUFFIXES:
        words.pop()
    return " ".join(words)


def match(
    payer_name: str, customers: list[Customer], learned: dict[str, list[str]] | None = None
) -> Customer | None:
    """The one customer this payer name means, or None."""
    payer = normalize(payer_name)
    if not payer:
        return None
    learned = learned or {}
    names = {
        c.id: {normalize(n) for n in [c.name, *c.aliases, *learned.get(c.id, [])]}
        for c in customers
    }
    by_id = {c.id: c for c in customers}

    exact = [cid for cid, known in names.items() if payer in known]
    if exact:
        return by_id[exact[0]] if len(exact) == 1 else None

    # token_sort_ratio, not token_set_ratio: the latter scores "SUPPLY" 100 against
    # "ALDER RIDGE SUPPLY", which would be guessing.
    scores = sorted(
        ((max(fuzz.token_sort_ratio(payer, n) for n in known), cid)
         for cid, known in names.items()),
        reverse=True,
    )
    best, best_id = scores[0]
    second = scores[1][0] if len(scores) > 1 else 0
    if best >= NAME_MATCH_MIN_SCORE and best - second >= NAME_MATCH_MIN_LEAD:
        return by_id[best_id]
    return None


def group(customer: Customer, customers: list[Customer]) -> list[Customer]:
    """The customers whose invoices this payer may settle, the payer first.

    That is the payer, its parent company, and its subsidiaries. Never a sister company.
    """
    related = [c for c in customers
               if c.id == customer.parent_id or c.parent_id == customer.id]
    return [customer, *related]


def resolve(
    payer_name: str, customers: list[Customer], learned: dict[str, list[str]] | None = None
) -> list[Customer]:
    """Candidate pool for a payer name. Empty when the name is not clearly known."""
    found = match(payer_name, customers, learned)
    return group(found, customers) if found else []
