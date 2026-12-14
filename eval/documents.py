"""Writes two different documents for each scenario, with the same facts and some noise.

The text is synthetic. Wording, order and irrelevant details vary, but it is tidier than real
paperwork, and docs/EVALUATION.md says so.
"""

from collections.abc import Callable
from dataclasses import dataclass

from eval.scenarios import SCENARIOS, Scenario, is_development
from wagecheck.extraction.evidence import STATE_NAMES
from wagecheck.models import Classification, PayUnit

NAMES = ["Dana Whitlock", "Luis Ortega", "Mei Tanaka", "Omar Haddad", "Ruth Adeyemi", "Jo Petrov"]
ROLES = ["assistant", "support associate", "team member", "coordinator"]


@dataclass(frozen=True)
class Document:
    id: str
    scenario: Scenario
    development: bool
    text: str


def _pay(s: Scenario, style: int) -> str:
    if s.pay_text:
        return s.pay_text
    amount = s.facts.pay_amount
    text = f"${amount:,}"
    phrases = {
        PayUnit.HOUR: ("{} per hour", "{}/hr", "{} an hour"),
        PayUnit.WEEK: ("a salary of {} per week", "{} weekly salary", "{} a week, salaried"),
        PayUnit.BIWEEK: ("{} every two weeks", "{} biweekly", "{} every two weeks"),
        PayUnit.SEMIMONTH: ("{} twice a month", "{} semi-monthly", "{} twice a month"),
        PayUnit.MONTH: ("a salary of {} per month", "{}/month salary", "{} a month"),
        PayUnit.YEAR: ("an annual salary of {}", "{} per year", "{} a year"),
    }
    assert s.facts.pay_unit is not None
    return phrases[s.facts.pay_unit][style % 3].format(text)


def _place(s: Scenario, style: int) -> str | None:
    if s.place:
        return s.place
    f = s.facts
    state = STATE_NAMES[f.state] if f.state and style % 2 == 0 else f.state
    if f.city is None:
        return f"You will work at one of our {STATE_NAMES[f.state or 'CA']} offices."
    where = f"{f.city}, {state}" if state else f.city
    if f.hours_in_city is not None and f.hours_in_city != f.hours_per_week:
        unit = "hour" if f.hours_in_city == 1 else "hours"
        return (
            f"Each week, {f.hours_in_city} {unit} will be worked in {where}, and the rest at our "
            "sites in other California towns."
        )
    return [
        f"All of your work will be done at our {where} location.",
        f"Work location: {where} (on site only, no other locations).",
        f"You'd be at our {where} place the whole time.",
    ][style % 3]


def _hours(s: Scenario, style: int) -> str | None:
    hours = s.facts.hours_per_week
    if hours is None:
        return None
    if hours == 40 and style % 3 == 2:
        return "It's 8 hours a day, 5 days a week."
    return [f"The schedule is {hours} hours per week.", f"Hours: {hours} per week."][style % 2]


def _status(s: Scenario, style: int) -> str | None:
    return {
        Classification.NONEXEMPT: ("This is a non-exempt position.", "FLSA status: Nonexempt"),
        Classification.EXEMPT: ("This is an exempt position.", "FLSA status: Exempt"),
        Classification.CONTRACTOR: (
            "You will be engaged as an independent contractor.",
            "Engagement: independent contractor (1099)",
        ),
        None: (None, None),
    }[s.facts.classification][style % 2]


def _tips(s: Scenario) -> str | None:
    return {
        True: "The position also receives tips from customers.",
        False: "The position does not receive tips.",
        None: None,
    }[s.facts.tipped]


def _employer(s: Scenario) -> str:
    if s.locations:
        return f"{s.employer} in a chain with {s.locations:,} locations nationwide"
    return s.employer


def _join(parts: list[str | None], separator: str = " ") -> str:
    return separator.join(p for p in parts if p)


def offer_letter(s: Scenario, name: str, role: str) -> str:
    when = s.facts.work_date
    start = f", starting {when:%B} {when.day}, {when.year}" if when else ""
    return f"""Dear {name},

We are pleased to offer you the position of {role} with {_employer(s)}{start}.

{_join([_place(s, 0), _hours(s, 0), _status(s, 0)])} Your pay will be {_pay(s, 0)}, less the usual \
deductions. {_join([_tips(s), s.extra])}

You will be eligible for a one-time $500 bonus after 90 days and 10 days of paid leave a year. \
Please sign and return this letter within 7 days.

Sincerely,
Human Resources"""


def hiring_record(s: Scenario, name: str, role: str) -> str:
    when = s.facts.work_date
    lines = [
        "EMPLOYEE SETUP FORM",
        f"Employee: {name}",
        f"Title: {role.title()}",
        f"Employer: {_employer(s)}",
        f"First day of work: {when:%m/%d/%Y}" if when else None,
        _place(s, 1),
        _hours(s, 1),
        f"Base pay: {_pay(s, 1)}",
        _status(s, 1),
        _tips(s),
        f"Notes: {s.extra}" if s.extra else None,
        "Health plan: standard, $85.00 employee share",
        "Paperwork returned: yes",
    ]
    return _join(lines, "\n")


def casual_email(s: Scenario, name: str, role: str) -> str:
    when = s.facts.work_date
    start = f" We'd love you to start on {when.day} {when:%B} {when.year}." if when else ""
    return f"""Subject: the {role} job

Hi {name.split()[0]},

Really enjoyed talking last week! This is for {_employer(s)}.{start} Pay is {_pay(s, 2)}. \
{_join([_place(s, 2), _hours(s, 2), _status(s, 0), _tips(s), s.extra])}

I know your last job paid a bit differently, so call me if anything looks off. Parking is $12 a \
day but we cover half.

Thanks!"""


STYLES: list[Callable[[Scenario, str, str], str]] = [offer_letter, hiring_record, casual_email]


def build_documents() -> list[Document]:
    documents = []
    for index, scenario in enumerate(SCENARIOS):
        for copy in range(2):
            style = STYLES[(index + copy) % len(STYLES)]
            name = NAMES[(index * 2 + copy) % len(NAMES)]
            role = ROLES[(index + copy) % len(ROLES)]
            documents.append(
                Document(
                    id=f"{scenario.id}-{copy + 1}",
                    scenario=scenario,
                    development=is_development(index),
                    text=style(scenario, name, role),
                )
            )
    return documents
