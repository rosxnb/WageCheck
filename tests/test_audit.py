import csv
import io

import pytest

from wagecheck.audit import MAX_ROWS, AuditError, audit_csv, audit_to_csv
from wagecheck.models import Verdict

HEADER = "worker,work_date,state,city,hours_per_week,hours_in_city,pay_amount,pay_unit,classification,industry\n"
ROW = "{},2026-12-01,CA,San Francisco,40,40,{},hour,nonexempt,other\n"


def test_each_row_gets_its_own_verdict_and_bad_rows_do_not_stop_the_file():
    audit = audit_csv(
        HEADER + ROW.format("A", "19.61") + ROW.format("B", "19.60") + ROW.format("C", "abc")
        + ROW.format("D", "")
    )  # fmt: skip
    assert [r.decision.verdict if r.decision else None for r in audit.rows] == [
        Verdict.PASS, Verdict.VIOLATION, None, Verdict.NEEDS_INFO,
    ]  # fmt: skip
    assert "pay_amount" in (audit.rows[2].error or "")
    assert audit.rows[2].line == 4
    assert audit.errors == 1
    assert audit.counts[Verdict.VIOLATION] == 1


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "worker"),
        ("name,state\nA,CA\n", "worker"),
        ("worker,payamount\nA,12\n", "Unknown columns: payamount"),
        ("worker,state,state\nA,CA,TX\n", "twice"),
        ("worker,state\n", "no rows"),
        ("worker\n" + "A\n" * (MAX_ROWS + 1), "more than"),
    ],
)
def test_a_file_that_would_mislead_is_refused(text, message):
    with pytest.raises(AuditError, match=message):
        audit_csv(text)


def test_extra_cells_are_an_error_not_silently_dropped():
    assert "more cells" in (audit_csv("worker,state\nA,CA,oops\n").rows[0].error or "")


def test_export_cannot_carry_a_formula():
    audit = audit_csv(HEADER + ROW.format('"=HYPERLINK(""http://x"")"', "19.61"))
    row = next(csv.DictReader(io.StringIO(audit_to_csv(audit))))
    assert row["worker"].startswith("'=")
    assert row["verdict"] == "pass"
    assert row["required_per_hour"] == "19.61"


def test_a_file_the_csv_reader_rejects_gets_a_clear_error():
    with pytest.raises(AuditError, match="not a readable CSV"):
        audit_csv(f'worker\n"{"x" * 200_000}"\n')
