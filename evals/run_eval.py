"""Score the pipeline: rules only against rules plus the model.

Run: python evals/run_eval.py            (add --no-llm for rules only)

Hand-written cases (holdout.json, learned.json) are a list of objects like this:
  {"date": "2026-12-05", "amount": "1240.00", "payer": "ALDER RIDGE", "memo": "INV 1001",
   "method": "ACH", "expect": "AUTO", "invoices": ["INV-1001"], "adjustment": null}
For an exception use "expect": "EXCEPTION" and "reason": "AMOUNT_MISMATCH".
Each hand-written case runs alone on an unpaid copy of the ledger.
"""

import argparse
import json
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.table import Table  # noqa: E402

from clearline import erp, loaders  # noqa: E402
from clearline.audit import AuditLog  # noqa: E402
from clearline.extract import Extractor  # noqa: E402
from clearline.models import (  # noqa: E402
    BankTxn, Decision, Outcome, Reason, TaughtMatch, to_cents,
)
from clearline.pipeline import run  # noqa: E402
from clearline.resolve import Memory  # noqa: E402
from config import ROOT  # noqa: E402

EVALS = ROOT / "evals"
RULES, MODEL = "Rules only", "Rules + model"

ExtractorFactory = Callable[[], Extractor | None]


class Expected(BaseModel):
    outcome: Outcome
    invoice_ids: list[str] = []
    adjustment: str | None = None  # the kind of adjustment
    adjustment_cents: int | None = None  # checked when known
    reason: Reason | None = None


class Case(BaseModel):
    txn: BankTxn
    expected: Expected


class Score(BaseModel):
    cases: str
    mode: str
    lines: int
    wrong_auto: list[str]
    traps: int
    traps_caught: int
    should_auto: int
    correct_auto: int
    right_reason: int
    model_lines: int = 0
    api_calls: int = 0
    cache_hits: int = 0
    missing_answers: int = 0
    average_input_tokens: float = 0.0

    @property
    def automation_rate(self) -> float:
        return self.correct_auto / self.should_auto if self.should_auto else 0.0


class Report(BaseModel):
    model_id: str | None
    scores: list[Score]


def labeled_cases() -> list[Case]:
    labels = loaders.load_labels()
    return [
        Case(txn=txn, expected=Expected(
            outcome=(label := labels[txn.id]).outcome,
            invoice_ids=label.invoice_ids,
            adjustment=label.adjustment.kind if label.adjustment else None,
            adjustment_cents=label.adjustment.cents if label.adjustment else None,
            reason=label.reason))
        for txn in loaders.load_bank_txns()
    ]


def hand_cases(path: Path) -> list[Case]:
    if not path.exists():
        return []
    cases = []
    for number, raw in enumerate(json.loads(path.read_text()), start=1):
        txn = BankTxn(id=raw.get("id", f"{path.stem}-{number}"), date=raw["date"],
                      amount_cents=to_cents(raw["amount"]), payer_name=raw["payer"],
                      memo=raw["memo"], method=raw["method"])
        expected = Expected(
            outcome=raw["expect"], invoice_ids=sorted(raw.get("invoices", [])),
            adjustment=raw.get("adjustment"), reason=raw.get("reason"))
        cases.append(Case(txn=txn, expected=expected))
    return cases


def is_wrong(decision: Decision, expected: Expected) -> bool:
    """An automatic match that should not have happened, or matched the wrong thing."""
    if decision.outcome != "AUTO":
        return False
    if expected.outcome != "AUTO":
        return True
    adjustment = decision.candidate.adjustment
    kind = adjustment.kind if adjustment else None
    cents = adjustment.cents if adjustment else None
    return (decision.candidate.invoice_ids != expected.invoice_ids
            or kind != expected.adjustment
            or (expected.adjustment_cents is not None and cents != expected.adjustment_cents))


def score(name: str, mode: str, cases: list[Case], decisions: dict[str, Decision]) -> Score:
    pairs = [(c.txn.id, decisions[c.txn.id], c.expected) for c in cases]
    traps = [(d, e) for _, d, e in pairs if e.outcome == "EXCEPTION"]
    autos = [(d, e) for _, d, e in pairs if e.outcome == "AUTO"]
    return Score(
        cases=name, mode=mode, lines=len(cases),
        wrong_auto=[txn_id for txn_id, d, e in pairs if is_wrong(d, e)],
        traps=len(traps), traps_caught=sum(d.outcome == "EXCEPTION" for d, _ in traps),
        should_auto=len(autos),
        correct_auto=sum(d.outcome == "AUTO" and not is_wrong(d, e) for d, e in autos),
        right_reason=sum(d.reason == e.reason for d, e in traps),
        model_lines=sum(d.prompt_version is not None for _, d, _ in pairs),
    )


def decide_cases(
    cases: list[Case], extractor: Extractor | None, aliases: dict[str, list[str]],
    isolated: bool, taught: list[TaughtMatch],
) -> dict[str, Decision]:
    """Run cases on a clean ledger: one shared statement, or one ledger per case."""
    customers, invoices = loaders.load_customers(), loaders.load_invoices()
    batches = [[c.txn] for c in cases] if isolated else [[c.txn for c in cases]]
    decisions: dict[str, Decision] = {}
    with tempfile.TemporaryDirectory() as folder:
        log = AuditLog(Path(folder) / "audit.jsonl")
        for batch in batches:
            conn = erp.connect(":memory:")
            erp.seed(conn, customers, invoices)
            result = run(conn, batch, customers, aliases, log, extractor, taught)
            decisions.update({d.bank_txn_id: d for d in result.decisions})
            conn.close()
    return decisions


def evaluate(
    make_extractor: ExtractorFactory | None = Extractor.from_env,
    holdout: Path = EVALS / "holdout.json", memory: Memory | None = None,
) -> Report:
    memory = memory or Memory()
    sets = [("Labeled", labeled_cases(), False, {}, [])]
    if cases := hand_cases(holdout):
        sets.append(("Holdout", cases, True, {}, []))
    if cases := hand_cases(memory.cases):
        sets.append(("Learned", cases, True, memory.load_aliases(), memory.load_rules()))
    modes = [(RULES, lambda: None)]
    if make_extractor:
        modes.append((MODEL, make_extractor))

    report = Report(model_id=None, scores=[])
    for name, cases, isolated, aliases, taught in sets:  # base cases never see learned fixes
        for mode, factory in modes:
            extractor = factory()
            decisions = decide_cases(cases, extractor, aliases, isolated, taught)
            result = score(name, mode, cases, decisions)
            if extractor is not None and hasattr(extractor, "stats"):
                stats = extractor.stats
                result.api_calls, result.cache_hits = stats.api_calls, stats.cache_hits
                result.missing_answers = stats.failures
                result.average_input_tokens = round(stats.average_input_tokens, 1)
                report.model_id = extractor.model_id or report.model_id
            report.scores.append(result)
    return report


COLUMNS = ["Cases", "Mode", "Wrong auto", "Traps caught", "Automation", "Right reason",
           "Model lines", "API calls", "Cache hits", "Tokens/answer"]


def row(s: Score) -> list[str]:
    return [s.cases, s.mode, str(len(s.wrong_auto)), f"{s.traps_caught}/{s.traps}",
            f"{s.automation_rate:.0%} ({s.correct_auto}/{s.should_auto})",
            f"{s.right_reason}/{s.traps}", str(s.model_lines), str(s.api_calls),
            str(s.cache_hits), f"{s.average_input_tokens:.0f}"]


def warning(report: Report) -> str | None:
    missing = sum(s.missing_answers for s in report.scores)
    if not missing:
        return None
    return (f"{missing} model answers are missing, so the model rows are NOT real results. "
            "Record them with LLM_MODE=record.")


def to_markdown(report: Report) -> str:
    lines = ["# Evaluation results", "",
             f"Model: `{report.model_id or 'none'}`. Synthetic data only.", ""]
    if note := warning(report):
        lines += [f"**{note}**", ""]
    lines += ["| " + " | ".join(COLUMNS) + " |", "|" + " --- |" * len(COLUMNS)]
    lines += ["| " + " | ".join(row(s)) + " |" for s in report.scores]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the matcher.")
    parser.add_argument("--no-llm", action="store_true", help="rules only")
    args = parser.parse_args()
    report = evaluate(None if args.no_llm else Extractor.from_env)

    table = Table(title="clear_Line evaluation")
    for column in COLUMNS:
        table.add_column(column)
    for s in report.scores:
        table.add_row(*row(s))
    console = Console()
    console.print(table)
    if note := warning(report):
        console.print(f"[yellow]{note}[/]")
    if not args.no_llm:
        (EVALS / "results.md").write_text(to_markdown(report))
        (EVALS / "results.json").write_text(report.model_dump_json(indent=2) + "\n")
    sys.exit(1 if any(s.wrong_auto for s in report.scores) else 0)


if __name__ == "__main__":
    main()
