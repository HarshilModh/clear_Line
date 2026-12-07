"""The hard gate: no wrong automatic match, every trap escalated."""

import json

import pytest

from clearline.extract import CACHE_DIR, Extractor
from clearline.resolve import Memory
from evals.run_eval import MODEL, RULES, evaluate, hand_cases, to_markdown, warning
from tests.fakes import FakeExtractor

NOWHERE = CACHE_DIR / "no-such-file.json"
EMPTY = Memory(aliases=NOWHERE, rules=NOWHERE, cases=NOWHERE)


def labeled(report, mode):
    return next(s for s in report.scores if s.cases == "Labeled" and s.mode == mode)


def test_rules_only_gate():
    report = evaluate(None, holdout=NOWHERE, memory=EMPTY)
    score = labeled(report, RULES)
    assert score.wrong_auto == []
    assert (score.traps_caught, score.traps) == (9, 9)
    assert (score.correct_auto, score.should_auto) == (20, 25)
    assert score.model_lines == 0


def test_gate_with_a_model_that_reads_correctly():
    report = evaluate(FakeExtractor, holdout=NOWHERE, memory=EMPTY)
    score = labeled(report, MODEL)
    assert score.wrong_auto == []
    assert (score.traps_caught, score.right_reason) == (9, 9)
    assert (score.correct_auto, score.should_auto) == (25, 25)


@pytest.mark.skipif(not (CACHE_DIR / "model.txt").exists(),
                    reason="no recorded model answers yet: run with LLM_MODE=record")
def test_gate_with_the_recorded_model_answers():
    """The real model's recorded answers, replayed offline."""
    report = evaluate(lambda: Extractor(mode="replay"), holdout=NOWHERE, memory=EMPTY)
    score = labeled(report, MODEL)
    assert score.missing_answers == 0, "record again: the prompt or data changed"
    assert score.wrong_auto == []
    assert (score.traps_caught, score.traps) == (9, 9)


def test_missing_answers_are_flagged_not_hidden(tmp_path):
    report = evaluate(lambda: Extractor(mode="replay", cache_dir=tmp_path),
                      holdout=NOWHERE, memory=EMPTY)
    assert labeled(report, MODEL).missing_answers > 0
    assert "NOT real results" in warning(report) and "NOT real results" in to_markdown(report)


def test_hand_written_cases_are_scored_and_the_gate_can_fail(tmp_path):
    """A wrong label must show up as a wrong match, or the gate proves nothing."""
    path = tmp_path / "holdout.json"
    line = {"date": "2026-12-05", "amount": "1240.00", "payer": "ALDER RIDGE",
            "memo": "INV 1001", "method": "ACH"}
    path.write_text(json.dumps([
        {**line, "expect": "AUTO", "invoices": ["INV-1001"]},
        {**line, "expect": "AUTO", "invoices": ["INV-1002"]},
        {**line, "expect": "EXCEPTION", "reason": "AMOUNT_MISMATCH"},
    ]))
    assert len(hand_cases(path)) == 3
    report = evaluate(None, holdout=path, memory=EMPTY)
    score = next(s for s in report.scores if s.cases == "Holdout")
    assert score.wrong_auto == ["holdout-2", "holdout-3"]
    assert (score.correct_auto, score.traps_caught) == (1, 0)
