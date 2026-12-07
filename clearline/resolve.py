"""A person resolves an exception, and the system learns from it.

A person may break a tie or approve a large payment. They cannot override the arithmetic,
the ledger or who owns an invoice.

Run: python -m clearline.resolve BNK-0031 --invoice INV-1041 --customer CUST-008
"""

import argparse
import json
import sqlite3
from pathlib import Path

from pydantic import BaseModel

from clearline import erp, loaders, verify
from clearline.audit import AuditLog
from clearline.customers import group, match, normalize
from clearline.models import (
    BankTxn, Candidate, Check, Customer, Decision, Reason, TaughtMatch, format_cents,
)
from clearline.pipeline import decide
from clearline.rules import memo_key, reconcile
from config import AUTO_LIMIT_CENTS, DATA_DIR, ROOT

HUMAN_MAY_OVERRIDE = {"unique_fit", "under_limit"}


class CannotResolve(ValueError):
    """The choice does not hold up against the ledger. Nothing was written."""


class Memory(BaseModel):
    """Where learned fixes live."""

    aliases: Path = DATA_DIR / "aliases.json"
    rules: Path = DATA_DIR / "learned_rules.json"
    cases: Path = ROOT / "evals" / "learned.json"

    @staticmethod
    def _read(path: Path, empty: object) -> object:
        return json.loads(path.read_text()) if path.exists() else empty

    @staticmethod
    def _write(path: Path, value: object) -> None:
        path.write_text(json.dumps(value, indent=2) + "\n")

    def load_aliases(self) -> dict[str, list[str]]:
        return self._read(self.aliases, {})

    def load_rules(self) -> list[TaughtMatch]:
        return [TaughtMatch.model_validate(r) for r in self._read(self.rules, [])]

    def add_alias(self, customer_id: str, payer_name: str) -> None:
        aliases = self.load_aliases()
        aliases.setdefault(customer_id, []).append(payer_name)
        self._write(self.aliases, aliases)

    def add_rule(self, rule: TaughtMatch) -> None:
        self._write(self.rules, [*(r.model_dump() for r in self.load_rules()), rule.model_dump()])

    def add_case(self, case: dict) -> None:
        cases = [c for c in self._read(self.cases, []) if c["id"] != case["id"]]
        self._write(self.cases, [*cases, case])

    def forget(self) -> None:
        """Back to a system that has learned nothing."""
        self._write(self.aliases, {})
        self._write(self.rules, [])
        self._write(self.cases, [])


class Resolution(BaseModel):
    decision: Decision
    learned_alias: str | None
    learned_rule: bool
    next_run: str  # what a rerun from a clean ledger does with this line


def _is_open_exception(conn: sqlite3.Connection, txn_id: str) -> bool:
    query = "SELECT 1 FROM exceptions WHERE bank_txn_id = ? AND status = 'OPEN'"
    return conn.execute(query, (txn_id,)).fetchone() is not None


def _human_decision(
    conn: sqlite3.Connection, txn: BankTxn, invoice_ids: list[str], customer: Customer,
    customers: list[Customer], aliases: dict[str, list[str]],
) -> Decision:
    """Run the same checks as always. Only a tie or the size limit can be overridden."""
    invoices = [i for n in sorted(set(invoice_ids)) if (i := erp.get_invoice(conn, n))]
    terms = {c.id: c.terms for c in customers}
    adjustment = reconcile(txn, invoices, terms)[1] if invoices else None
    candidate = Candidate(
        tier=None, customer_id=customer.id, invoice_ids=sorted(set(invoice_ids)),
        adjustment=adjustment, evidence=["chosen by a person"])
    checks = verify.check(txn, candidate, conn, customers, aliases)
    blocking = [c for c in checks if not c.passed and c.name not in HUMAN_MAY_OVERRIDE]
    if blocking:
        raise CannotResolve("; ".join(f"{c.name}: {c.detail}" for c in blocking))
    checks = [
        c if c.passed else
        Check(name=c.name, passed=True, detail=f"a person decided ({c.detail})")
        for c in checks
    ]
    return Decision(
        bank_txn_id=txn.id, outcome="HUMAN", tier=None, candidate=candidate, reason=None,
        checks=checks, model_id=None, prompt_version=None,
        idem_key=erp.idempotency_key(txn, candidate.invoice_ids, adjustment))


def _rerun(
    txn: BankTxn, customers: list[Customer], memory: Memory
) -> Decision:
    """What the rules alone would now do, starting from an unpaid ledger."""
    conn = erp.connect(":memory:")
    erp.seed(conn, customers, loaders.load_invoices())
    decision = decide(txn, conn, customers, memory.load_aliases(), None, memory.load_rules())
    conn.close()
    return decision


def _learn(
    txn: BankTxn, decision: Decision, customers: list[Customer], memory: Memory,
    new_alias_for: str | None,
) -> Resolution:
    chosen = decision.candidate.invoice_ids
    if new_alias_for:
        memory.add_alias(new_alias_for, txn.payer_name)

    def settled(after: Decision) -> bool:
        return after.outcome == "AUTO" and after.candidate.invoice_ids == chosen

    after = _rerun(txn, customers, memory)
    needs_rule = not settled(after) and after.reason != Reason.OVER_LIMIT
    if needs_rule:
        payer = match(txn.payer_name, customers, memory.load_aliases())
        memory.add_rule(TaughtMatch(customer_id=payer.id, memo=memo_key(txn.memo),
                                    amount_cents=txn.amount_cents, invoice_ids=chosen))
        after = _rerun(txn, customers, memory)

    over = txn.amount_cents >= AUTO_LIMIT_CENTS
    adjustment = decision.candidate.adjustment
    memory.add_case({
        "id": txn.id, "date": txn.date.isoformat(), "amount": format_cents(txn.amount_cents),
        "payer": txn.payer_name, "memo": txn.memo, "method": txn.method,
        "expect": "EXCEPTION" if over else "AUTO", "invoices": [] if over else chosen,
        "adjustment": adjustment.kind if adjustment and not over else None,
        "reason": Reason.OVER_LIMIT.value if over else None,
    })
    next_run = (f"matches at tier {after.tier} with no model call" if settled(after)
                else f"still goes to a person: {after.reason}")
    return Resolution(
        decision=decision, learned_alias=txn.payer_name if new_alias_for else None,
        learned_rule=needs_rule, next_run=next_run)


def resolve_exception(
    conn: sqlite3.Connection, txn: BankTxn, invoice_ids: list[str], customer_id: str,
    customers: list[Customer], log: AuditLog, memory: Memory,
) -> Resolution:
    if not _is_open_exception(conn, txn.id):
        raise CannotResolve(f"{txn.id} has no open exception")
    customer = next((c for c in customers if c.id == customer_id), None)
    if customer is None:
        raise CannotResolve(f"no customer {customer_id}")
    if not normalize(txn.payer_name):
        raise CannotResolve("the bank line has no usable payer name")

    aliases = memory.load_aliases()
    known = match(txn.payer_name, customers, aliases)
    if known and customer.id not in {c.id for c in group(known, customers)}:
        raise CannotResolve(f"the bank name already means {known.name}")
    if known is None:
        aliases = {**aliases, customer.id: [*aliases.get(customer.id, []), txn.payer_name]}

    decision = _human_decision(conn, txn, invoice_ids, customer, customers, aliases)
    log.decision(txn, decision)
    erp.apply(conn, txn, decision)
    with conn:
        conn.execute(
            "UPDATE exceptions SET resolution_json = ? WHERE bank_txn_id = ?",
            (decision.model_dump_json(), txn.id))
    return _learn(txn, decision, customers, memory, None if known else customer.id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve an exception by hand.")
    parser.add_argument("txn_id")
    parser.add_argument("--invoice", action="append", required=True, help="repeat for several")
    parser.add_argument("--customer", required=True)
    parser.add_argument("--db", type=Path, default=Path("erp.db"))
    parser.add_argument("--audit", type=Path, default=Path("audit.jsonl"))
    args = parser.parse_args()

    txn = next((t for t in loaders.load_bank_txns() if t.id == args.txn_id), None)
    if txn is None:
        raise SystemExit(f"no bank line {args.txn_id}")
    conn = erp.connect(args.db)
    try:
        result = resolve_exception(
            conn, txn, args.invoice, args.customer, loaders.load_customers(),
            AuditLog(args.audit), Memory())
    except CannotResolve as error:
        raise SystemExit(f"Not resolved. {error}") from error
    finally:
        conn.close()
    learned = [f"alias '{result.learned_alias}'"] if result.learned_alias else []
    learned += ["a rule for this payer, memo and amount"] if result.learned_rule else []
    print(f"Resolved {txn.id}. Learned: {', '.join(learned) or 'nothing new'}. "
          f"On a clean rerun it {result.next_run}.")


if __name__ == "__main__":
    main()
