"""Checks a payroll file: one worker per row, one verdict per row. No model is involved."""

import csv
import io
from collections import Counter

from pydantic import BaseModel, ConfigDict, ValidationError

from wagecheck.engine import check
from wagecheck.models import Decision, PayFacts, Verdict

MAX_ROWS = 2000
WORKER = "worker"
FACT_COLUMNS = tuple(PayFacts.model_fields)


class AuditError(ValueError):
    """The file as a whole cannot be used."""


class AuditRow(BaseModel):
    model_config = ConfigDict(frozen=True)

    line: int
    worker: str
    decision: Decision | None = None
    error: str | None = None  # this row could not be read; the others still count


class Audit(BaseModel):
    model_config = ConfigDict(frozen=True)

    rows: tuple[AuditRow, ...]
    counts: dict[Verdict, int]
    errors: int


def audit_csv(text: str) -> Audit:
    try:
        return _audit(text)
    except csv.Error as error:
        raise AuditError(f"The file is not a readable CSV: {error}.") from error


def _audit(text: str) -> Audit:
    reader = csv.DictReader(io.StringIO(text, newline=""))
    columns = [(name or "").strip() for name in reader.fieldnames or []]
    if WORKER not in columns:
        raise AuditError(f"The file needs a '{WORKER}' column.")
    unknown = sorted(set(columns) - {WORKER, *FACT_COLUMNS})
    if unknown:
        # A misspelled column must not be dropped quietly: its facts would look unknown.
        raise AuditError(f"Unknown columns: {', '.join(unknown)}.")
    if len(columns) != len(set(columns)):
        raise AuditError("A column appears twice.")
    reader.fieldnames = columns

    rows = []
    for values in reader:
        if len(rows) == MAX_ROWS:
            raise AuditError(f"The file has more than {MAX_ROWS:,} rows.")
        rows.append(_audit_row(reader.line_num, values))
    if not rows:
        raise AuditError("The file has no rows.")
    counts = Counter(row.decision.verdict for row in rows if row.decision)
    return Audit(
        rows=tuple(rows),
        counts={verdict: counts[verdict] for verdict in Verdict},
        errors=sum(row.error is not None for row in rows),
    )


def _audit_row(line: int, values: dict) -> AuditRow:
    worker = (values.get(WORKER) or "").strip()
    if None in values:  # csv puts cells beyond the header under None
        return AuditRow(line=line, worker=worker, error="The row has more cells than the header.")
    facts = {
        name: value.strip()
        for name in FACT_COLUMNS
        if (value := values.get(name)) and value.strip()
    }
    try:
        return AuditRow(line=line, worker=worker, decision=check(PayFacts.model_validate(facts)))
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc'])) or 'row'}: {e['msg']}" for e in error.errors()
        )
        return AuditRow(line=line, worker=worker, error=problems)


def audit_to_csv(audit: Audit) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        ["line", WORKER, "verdict", "paid_per_hour", "required_per_hour", "reason", "missing",
         "assumptions", "rule_ids", "error"]
    )  # fmt: skip
    for row in audit.rows:
        d = row.decision
        writer.writerow(
            [
                row.line,
                _safe_cell(row.worker),
                d.verdict if d else "",
                d.effective_rate if d and d.effective_rate is not None else "",
                d.required_rate if d and d.required_rate is not None else "",
                _safe_cell(d.reason) if d else "",
                " ".join(d.missing) if d else "",
                " ".join(d.assumptions) if d else "",
                " ".join(d.rule_ids) if d else "",
                _safe_cell(row.error or ""),
            ]
        )
    return output.getvalue()


def _safe_cell(text: str) -> str:
    """Stops a spreadsheet from running a worker's name as a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text
