"""Loads the rate table and answers one question: which rate applied on this day?"""

from datetime import date
from decimal import Decimal
from functools import cache
from itertools import pairwise

from wagecheck.sources import Source, read_rules_file


class Rate(Source):
    jurisdiction: str
    rate: Decimal
    effective: date
    known_through: date | None = None


class RateUnknown(LookupError):
    """We have no rate we can vouch for on that date."""


def validate_table(rates: list[Rate]) -> None:
    ids = [r.id for r in rates]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate rate id")
    for jurisdiction in {r.jurisdiction for r in rates}:
        rows = sorted(
            (r for r in rates if r.jurisdiction == jurisdiction), key=lambda r: r.effective
        )
        for earlier, later in pairwise(rows):
            if earlier.effective == later.effective:
                raise ValueError(f"{earlier.id} and {later.id} start on the same day")
        if rows[-1].known_through is None:
            raise ValueError(f"{rows[-1].id} is the latest row and needs known_through")


@cache
def load_rates() -> tuple[Rate, ...]:
    rates = [Rate.model_validate(row) for row in read_rules_file("minimum_wage.toml")["rate"]]
    validate_table(rates)
    return tuple(rates)


def rate_on(jurisdiction: str, day: date) -> Rate:
    """The rate in force on `day`. Raises RateUnknown rather than guess."""
    rows = [r for r in load_rates() if r.jurisdiction == jurisdiction and r.effective <= day]
    if not rows:
        raise RateUnknown(f"no {jurisdiction} rate on record for {day}")
    rate = max(rows, key=lambda r: r.effective)
    if rate.known_through is not None and day > rate.known_through:
        raise RateUnknown(f"{rate.id} is only verified through {rate.known_through}")
    return rate


def starts_on(jurisdiction: str) -> date:
    """First day we hold a rate for. Industry rates did not exist before it."""
    return min(r.effective for r in load_rates() if r.jurisdiction == jurisdiction)


def changes_between(start: date, end: date) -> list[date]:
    """Days after `start`, up to and including `end`, on which any rate changes."""
    return sorted({r.effective for r in load_rates() if start < r.effective <= end})


def verified_through(jurisdiction: str) -> date:
    """Last day we can vouch for. `validate_table` guarantees the latest row has one."""
    ends = [r.known_through for r in load_rates() if r.jurisdiction == jurisdiction]
    return max(day for day in ends if day is not None)
