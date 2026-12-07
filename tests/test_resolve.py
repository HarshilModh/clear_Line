import pytest

from clearline import erp, loaders
from clearline.audit import AuditLog, read, verify_chain
from clearline.pipeline import run
from clearline.resolve import CannotResolve, Memory, resolve_exception
from evals.run_eval import MODEL, RULES, evaluate
from tests.fakes import FakeExtractor

CUSTOMERS = loaders.load_customers()
TXNS = {t.id: t for t in loaders.load_bank_txns()}
LABELS = loaders.load_labels()


def line(scenario: str):
    return next(TXNS[i] for i, label in LABELS.items() if label.scenario == scenario)


def invoices_for(cents: int) -> list[str]:
    return [i.id for i in loaders.load_invoices() if i.open_cents == cents]


class World:
    """A ledger, a log and a memory in a temporary folder."""

    def __init__(self, folder):
        self.folder = folder
        self.memory = Memory(aliases=folder / "aliases.json", rules=folder / "rules.json",
                             cases=folder / "learned.json")
        self.log = AuditLog(folder / "audit.jsonl")
        self.runs = 0

    def run(self, extractor=None):
        """Process the statement on a clean ledger using what has been learned."""
        self.runs += 1
        self.conn = erp.connect(self.folder / f"erp{self.runs}.db")
        erp.seed(self.conn, CUSTOMERS, loaders.load_invoices())
        result = run(self.conn, list(TXNS.values()), CUSTOMERS, self.memory.load_aliases(),
                     self.log, extractor, self.memory.load_rules())
        return {d.bank_txn_id: d for d in result.decisions}

    def resolve(self, txn, invoice_ids, customer_id):
        return resolve_exception(self.conn, txn, invoice_ids, customer_id, CUSTOMERS,
                                 self.log, self.memory)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_an_unknown_payer_is_learned_and_then_matched_by_rule(world):
    txn = line("trap_unknown_payer")
    assert world.run()[txn.id].reason == "NO_CANDIDATE"
    [invoice] = invoices_for(txn.amount_cents)
    open_before = erp.counts(world.conn)["open_exceptions"]

    result = world.resolve(txn, [invoice], "CUST-008")
    assert result.decision.outcome == "HUMAN" and result.learned_alias == "GPB PAYABLES"
    assert not result.learned_rule  # the alias is enough
    assert erp.get_invoice(world.conn, invoice).status == "PAID"
    assert erp.counts(world.conn)["open_exceptions"] == open_before - 1
    assert read(world.log.path)[-1]["outcome"] == "HUMAN"
    assert verify_chain(world.log.path) == (True, None)

    model = FakeExtractor()
    again = world.run(model)[txn.id]
    assert (again.outcome, again.tier, again.candidate.invoice_ids) == ("AUTO", 1, [invoice])
    assert txn.id not in model.asked


def test_a_broken_tie_becomes_a_narrow_rule(world):
    txn = line("trap_ambiguous")
    world.run()
    first, second = invoices_for(txn.amount_cents)
    result = world.resolve(txn, [second], "CUST-006")
    assert result.learned_rule and result.learned_alias is None
    assert "no model call" in result.next_run

    model = FakeExtractor()
    again = world.run(model)[txn.id]
    assert (again.tier, again.candidate.invoice_ids) == (1, [second])
    assert txn.id not in model.asked

    # Only that payer, memo and amount: another memo is still a tie.
    other = txn.model_copy(update={"id": "BNK-NEW", "memo": "QUARTERLY PAYMENT"})
    conn = erp.connect(":memory:")
    erp.seed(conn, CUSTOMERS, loaders.load_invoices())
    [decision] = run(conn, [other], CUSTOMERS, {}, world.log, None,
                     world.memory.load_rules()).decisions
    assert decision.reason == "AMBIGUOUS"


def test_a_person_may_approve_a_large_payment_but_the_limit_stays(world):
    txn = line("trap_over_limit")
    world.run()
    [invoice] = invoices_for(txn.amount_cents)
    result = world.resolve(txn, [invoice], "CUST-006")
    assert result.decision.outcome == "HUMAN" and not result.learned_rule
    assert "OVER_LIMIT" in result.next_run
    assert world.run()[txn.id].reason == "OVER_LIMIT"


@pytest.mark.parametrize("scenario, invoice, customer, why", [
    ("trap_short_payment", None, "CUST-009", "amount_reconciles"),
    ("trap_unknown_payer", "INV-1001", "CUST-008", "belongs_to_payer"),
    ("trap_invented_invoice", "INV-9999", "CUST-008", "invoices_exist"),
    ("trap_ambiguous", None, "CUST-001", "already means"),
    ("trap_ambiguous", None, "CUST-999", "no customer"),
])
def test_a_person_cannot_override_the_ledger(world, scenario, invoice, customer, why):
    txn = line(scenario)
    world.run()
    if invoice:
        cited = invoice
    elif txn.memo.startswith("INV-"):
        cited = txn.memo
    else:
        cited = invoices_for(txn.amount_cents)[0]
    before = erp.counts(world.conn)
    with pytest.raises(CannotResolve, match=why):
        world.resolve(txn, [cited], customer)
    assert erp.counts(world.conn) == before
    assert world.memory.load_aliases() == {} and world.memory.load_rules() == []


def test_only_an_open_exception_can_be_resolved(world):
    txn = line("trap_ambiguous")
    world.run()
    first, second = invoices_for(txn.amount_cents)
    world.resolve(txn, [first], "CUST-006")
    with pytest.raises(CannotResolve, match="no open exception"):
        world.resolve(txn, [second], "CUST-006")


def test_corrections_become_eval_cases_and_never_touch_the_base_scores(world):
    txn = line("trap_unknown_payer")
    world.run()
    world.resolve(txn, invoices_for(txn.amount_cents), "CUST-008")
    report = evaluate(None, holdout=world.folder / "none.json", memory=world.memory)
    scores = {s.cases: s for s in report.scores if s.mode == RULES}
    assert (scores["Learned"].correct_auto, scores["Learned"].wrong_auto) == (1, [])
    assert (scores["Labeled"].traps_caught, scores["Labeled"].wrong_auto) == (9, [])
    assert MODEL not in {s.mode for s in report.scores}


def test_forget_clears_everything_learned(world):
    txn = line("trap_unknown_payer")
    world.run()
    world.resolve(txn, invoices_for(txn.amount_cents), "CUST-008")
    world.memory.forget()
    assert world.run()[txn.id].reason == "NO_CANDIDATE"
