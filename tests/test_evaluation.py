"""The evaluation must be trustworthy too: labels, scoring and intervals."""

import pytest

from eval.approaches import Outcome
from eval.documents import build_documents
from eval.hard import FRESH_HARD_DOCUMENTS, HARD_DOCUMENTS
from eval.report import Scored, difference_interval
from wagecheck.engine import check
from wagecheck.models import Verdict

DOCUMENTS = build_documents()


@pytest.mark.parametrize(
    "document", [*DOCUMENTS[::2], *HARD_DOCUMENTS, *FRESH_HARD_DOCUMENTS], ids=lambda d: d.id
)
def test_the_engine_gives_the_labelled_verdict_when_the_facts_are_right(document):
    assert check(document.scenario.facts).verdict is document.scenario.verdict


def test_no_scenario_is_used_for_both_tuning_and_the_result():
    tuning = {d.scenario.id for d in DOCUMENTS if d.development}
    held_out = {d.scenario.id for d in DOCUMENTS if not d.development}
    assert not tuning & (held_out | {d.scenario.id for d in HARD_DOCUMENTS})


def _scored(expected: Verdict, answer: Verdict | None) -> Scored:
    document = next(d for d in DOCUMENTS if d.scenario.verdict is expected)
    return Scored(document, Outcome(verdict=answer))


def test_what_counts_as_confident_and_wrong():
    assert _scored(Verdict.VIOLATION, Verdict.PASS).confidently_wrong
    assert _scored(Verdict.NEEDS_INFO, Verdict.PASS).confidently_wrong
    assert not _scored(Verdict.VIOLATION, Verdict.NEEDS_INFO).confidently_wrong
    assert not _scored(Verdict.PASS, None).confidently_wrong
    uncertain = _scored(Verdict.ESCALATE, Verdict.PASS)
    assert uncertain.decided_an_escalation and not uncertain.confidently_wrong


def test_the_interval_is_exact_when_every_scenario_agrees():
    right = [Scored(d, Outcome(verdict=d.scenario.verdict)) for d in DOCUMENTS]
    wrong = [Scored(d, Outcome(verdict=None)) for d in DOCUMENTS]
    assert difference_interval(right, wrong, lambda s: s.correct) == (1.0, 1.0)
    assert difference_interval(right, right, lambda s: s.correct) == (0.0, 0.0)
