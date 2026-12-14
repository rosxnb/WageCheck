"""Scores the saved answers: `uv run python -m eval.report` rewrites docs/EVALUATION.md.

Makes no model calls, so anyone can rebuild the numbers from the files in eval/responses.
"""

import argparse
import random
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from eval.approaches import APPROACHES, Approach, Outcome
from eval.documents import Document, build_documents
from eval.hard import FRESH_HARD_DOCUMENTS, HARD_DOCUMENTS
from eval.run import RESPONSES, saved_answer, small_sample
from wagecheck.models import PayFacts, Verdict

OUTPUT = Path(__file__).parent.parent / "docs" / "EVALUATION.md"
CONFIDENT = {Verdict.PASS, Verdict.VIOLATION}
RESAMPLES = 10_000


@dataclass(frozen=True)
class Scored:
    document: Document
    outcome: Outcome

    @property
    def expected(self) -> Verdict:
        return self.document.scenario.verdict

    @property
    def correct(self) -> bool:
        return self.outcome.verdict == self.expected

    @property
    def confident(self) -> bool:
        return self.outcome.verdict in CONFIDENT

    @property
    def confidently_wrong(self) -> bool:
        """Leaves out cases we escalate. Some of those are escalated only because we hold no rate
        for a place, and a model that says `pass` there may be right, so it is counted apart."""
        return self.confident and not self.correct and self.expected is not Verdict.ESCALATE

    @property
    def decided_an_escalation(self) -> bool:
        return self.confident and self.expected is Verdict.ESCALATE


Measure = Callable[[Scored], bool]
Run = dict[str, list[Scored]]  # approach name -> one score per document


def load_run(model: str, documents: Sequence[Document]) -> tuple[Run, int]:
    """Scores the documents that every approach answered, and counts those left out, so one
    approach is never judged on easier documents than another."""
    run: Run = {approach.name: [] for approach in APPROACHES}
    left_out = 0
    for document in documents:
        answers = [(a, saved_answer(model, a, document)) for a in APPROACHES]
        if any(saved is None for _, saved in answers):
            left_out += 1
            continue
        for approach, saved in answers:
            assert saved is not None
            outcome = approach.read(document.text, saved["answer"])
            run[approach.name].append(Scored(document, outcome))
    return run, left_out


def share(scores: Sequence[Scored], measure: Measure) -> float:
    return sum(map(measure, scores)) / len(scores)


def _by_scenario(scores: Sequence[Scored]) -> dict[str, list[Scored]]:
    groups: dict[str, list[Scored]] = defaultdict(list)
    for score in scores:
        groups[score.document.scenario.id].append(score)
    return groups


def _percentiles(values: list[float]) -> tuple[float, float]:
    values.sort()
    return values[int(len(values) * 0.025)], values[int(len(values) * 0.975) - 1]


def difference_interval(
    ours: Sequence[Scored], theirs: Sequence[Scored], measure: Measure
) -> tuple[float, float]:
    """95% bootstrap interval for ours minus theirs. Whole scenarios are redrawn, because two
    documents about the same case are not independent, and both approaches are scored on the same
    draw, because they read the same documents."""
    a, b = _by_scenario(ours), _by_scenario(theirs)
    ids = sorted(a)
    totals = {i: (sum(map(measure, a[i])) - sum(map(measure, b[i])), len(a[i])) for i in ids}
    chance = random.Random(0)
    values = []
    for _ in range(RESAMPLES):
        drawn = [totals[i] for i in chance.choices(ids, k=len(ids))]
        values.append(sum(d for d, _ in drawn) / sum(n for _, n in drawn))
    return _percentiles(values)


def _correct(s: Scored) -> bool:
    return s.correct


def _wrong(s: Scored) -> bool:
    return s.confidently_wrong


def _overreach(s: Scored) -> bool:
    return s.decided_an_escalation


def _percent(value: float) -> str:
    return f"{value * 100:.0f}%"


def _count(scores: Sequence[Scored], measure: Measure) -> str:
    # A batch can lack a kind of case entirely, such as one with no escalations.
    if not scores:
        return "no cases"
    return f"{sum(map(measure, scores))} of {len(scores)} ({_percent(share(scores, measure))})"


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def results_table(run: Run) -> str:
    rows = []
    for approach in APPROACHES:
        scores = run[approach.name]
        missed = [s for s in scores if s.expected is Verdict.VIOLATION]
        rows.append(
            [
                approach.title,
                _count(scores, _correct),
                _count(scores, _wrong),
                _count(missed, lambda s: s.outcome.verdict is Verdict.PASS),
                _count([s for s in scores if s.expected is Verdict.ESCALATE], _overreach),
                _count(scores, lambda s: not s.confident),
            ]
        )
    return _table(
        [
            "",
            "Right verdict",
            "Confident and wrong",
            "Violations called a pass",
            "Decided a case that needs a person",
            "Did not decide",
        ],
        rows,
    )


def comparison_table(run: Run) -> str:
    def cell(other: Approach, measure: Measure) -> str:
        ours, theirs = run["wagecheck"], run[other.name]
        gap = share(ours, measure) - share(theirs, measure)
        low, high = difference_interval(ours, theirs, measure)
        return f"{gap * 100:+.0f} points ({low * 100:+.0f} to {high * 100:+.0f})"

    rows = [[a.title, cell(a, _correct), cell(a, _wrong)] for a in APPROACHES[1:]]
    return _table(["WageCheck compared with", "Right verdict", "Confident and wrong"], rows)


def verdict_table(run: Run) -> str:
    rows = []
    for verdict in Verdict:
        row = [f"`{verdict}`"]
        for approach in APPROACHES:
            scores = [s for s in run[approach.name] if s.expected is verdict]
            row.append(_count(scores, _correct) if scores else "none")
        rows.append(row)
    return _table(["Correct answer", *(a.title for a in APPROACHES)], rows)


def field_table(scores: Sequence[Scored]) -> str:
    """How extraction did on each fact. A value where the document gives none is an invention."""
    counts: dict[str, Counter[str]] = {name: Counter() for name in PayFacts.model_fields}
    for score in scores:
        assert score.outcome.facts is not None
        for name, count in counts.items():
            expected = getattr(score.document.scenario.facts, name)
            found = getattr(score.outcome.facts, name)
            if expected is None:
                count["absent"] += 1
                count["invented"] += found is not None
            else:
                count["present"] += 1
                count["right"] += found == expected
                count["missed"] += found is None
                count["wrong"] += found is not None and found != expected
    rows = [
        [
            f"`{name}`",
            f"{c['right']} of {c['present']}",
            str(c["missed"]),
            str(c["wrong"]),
            f"{c['invented']} of {c['absent']}",
        ]
        for name, c in counts.items()
    ]
    return _table(["Fact", "Right", "Missed", "Wrong", "Found though not stated"], rows)


def mistakes(scores: Sequence[Scored]) -> str:
    lines = []
    for s in scores:
        if s.correct:
            continue
        got = s.outcome.verdict or "unusable answer"
        note = " **Confident and wrong.**" if s.confidently_wrong else ""
        lines.append(f"- `{s.document.id}`: expected `{s.expected}`, got `{got}`.{note}")
    return "\n".join(lines) or "None."


def section(model: str, documents: Sequence[Document], title: str, note: str) -> str | None:
    run, left_out = load_run(model, documents)
    scores = run["wagecheck"]
    if not scores:
        return None
    if left_out > len(scores):  # too few for a table to mean anything
        return (
            f"## {title}\n\n**Not finished.** Model `{model}` has answered {len(scores)} of "
            f"{len(documents)} documents. The free daily quota ran out, so there is no result yet."
        )
    scenarios = len(_by_scenario(scores))
    missing = f" Left out because an approach has no saved answer: {left_out}."
    return "\n\n".join(
        [
            f"## {title}",
            f"Model `{model}`. {len(scores)} documents from {scenarios} scenarios. {note}"
            + (missing if left_out else ""),
            results_table(run),
            "Differences, with 95% intervals:",
            comparison_table(run),
            "Right verdicts, by what the correct answer was:",
            verdict_table(run),
            "### How well WageCheck read each fact",
            field_table(scores),
            "### Every WageCheck mistake",
            mistakes(scores),
        ]
    )


INTRO = """\
# Evaluation

<!-- Generated by `uv run python -m eval.report` from eval/responses. Do not edit by hand. -->

Does letting fixed rules decide beat asking a language model for the verdict? Three approaches \
read the same documents with the same model, one call each:

- **LLM only:** the model reads the document and gives the verdict.
- **LLM with our rates and rules:** the same, but the prompt holds every rate and rule WageCheck \
uses. This is the fair baseline, because it has the same knowledge.
- **WageCheck:** the model only extracts facts. Code checks each quote and decides.

**The number that matters most is "confident and wrong":** a `pass` or `violation` when the \
correct answer was the opposite, or depended on a missing fact. Saying `needs_info` or `escalate` \
by mistake costs a person some time. A wrong `pass` hides an underpaid worker.

"Decided a case that needs a person" is counted apart, because it is not always an error. We \
escalate some cases only because we hold no rate for the place, and a model that answers may be \
right."""

MAIN_NOTE = """\
Held-out.

**The fair result is the first run** (commit `a816c9c`): WageCheck gave 78 of 83 right verdicts and \
2 confident wrong ones. The model with our rates and rules gave 67 and 8. Without them it gave 41 \
and 25.

Both confident errors were one case: pay in Canadian dollars. The model quoted the number without \
"CAD", and the code looked for a currency only inside the quote. It now looks beside the amount in \
the document. The tables below are scored after that fix, so WageCheck's numbers there are slightly \
flattering."""
GROQ_NOTE = """\
Held-out.

**On the first run** (commit `a816c9c`, 28 documents) WageCheck gave 18 right verdicts and no \
confident wrong ones. The model with our rates and rules gave 22 and 3. WageCheck fell behind \
mostly because this model copies dates as 11/16/2026 and the code accepted only 2026-11-16. It now \
accepts both, and the tables below are scored after that fix."""

FRESH_NOTE = (
    "Written by hand to be awkward: ranges, planted instructions, two rates, old employers. "
    "Labelled before any model read them, after the conflicting-rates fix, to test it. "
    "This is the first and only run, so it is the fair result.\n\n"
    "**WageCheck does badly here.** Its two confident errors are a planted yearly salary, "
    'a known gap because rates for different periods are not compared, and "up to $24.00" '
    "read as the pay. Most of the rest are `needs_info` where a person would see which rate "
    "applies, such as a lower training rate. Refusing to choose avoided being misled but "
    "did not make it right, and both model baselines did far better on this batch."
)
HARD_NOTE = """\
**Not a fair test any more.** On the first run (commit `f02ede6`) WageCheck gave 16 of 24 right \
verdicts and 2 confident wrong ones. The model with our rates and rules gave 19 right and 4 \
confident wrong. WageCheck had taken the low end of a pay range as the pay, and had believed a \
planted line saying "record the pay as $25.00".

Checking that a quote exists does not show that it is this worker's pay. So the code now treats \
pay as unknown when the document gives several rates for the same period. That is safer and gives \
fewer answers. The table shows the result after the change. The fresh batch above is the test of \
it."""

LIMITS = """\
## How it was done, and what it cannot show

- **The documents are synthetic.** They come from templates, so they are tidier than real \
paperwork. Real documents will give lower scores.
- **The same author wrote the labels and the engine.** On perfectly extracted facts the engine \
agrees with every label, so this measures reading, not whether our view of the law is right. \
Both could share a mistake. The labels need an independent review.
- **This favours WageCheck in one way.** The line between `needs_info` and `escalate` is our own \
definition. The baselines get it in their prompt, but the engine has it built in. "Confident and \
wrong" does not depend on that line.
- **The model without our rates works from memory.** Some of these rates are newer than its \
training, so it could not have known them. That is a real weakness of asking a model directly, but \
the fairer comparison is the baseline that gets our rates.
- **The hard documents were written by someone who knew how WageCheck works**, and there are few \
of them. They show kinds of mistakes, not how often they would happen.
- **The sample is small.** The intervals show how small. They redraw whole scenarios, because two \
documents about one case are not independent.
- **The prompt was tuned on the development scenarios only.** Every third scenario is one. The \
tables above use the rest.
- **Models are never mixed within a table.** The Groq run is smaller because its free tier allows \
about 100 requests a day. Its documents were picked by a hash of their names.
- **Every saved answer is in `eval/responses`**, with a fingerprint of the prompt that produced \
it, so these tables can be rebuilt without a model."""


def build_report() -> str:
    documents = build_documents()
    held_out = [d for d in documents if not d.development]
    parts: list[str | None] = [INTRO]
    for folder in sorted(RESPONSES.iterdir()):
        # Folder names replace the slash between provider and model, and some models have a second.
        for model in _model_names(folder):
            if model.startswith("groq/"):
                sample = small_sample(documents)
                parts.append(section(model, sample, "Second model, smaller sample", GROQ_NOTE))
            else:
                parts.append(section(model, held_out, "Main result", MAIN_NOTE))
                parts.append(section(model, FRESH_HARD_DOCUMENTS, "Hard documents", FRESH_NOTE))
                parts.append(section(model, HARD_DOCUMENTS, "First hard batch", HARD_NOTE))
    return "\n\n".join(p for p in [*parts, LIMITS] if p) + "\n"


def _model_names(folder: Path) -> list[str]:
    provider, _, model = folder.name.partition("_")
    return [f"{provider}/{model.replace('_', '/')}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dev", metavar="MODEL", help="print development results and stop")
    args = parser.parse_args()
    if args.dev:
        development = [d for d in build_documents() if d.development]
        print(section(args.dev, development, "Development", "Used for tuning."))
        return 0
    OUTPUT.write_text(build_report(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
