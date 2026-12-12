from datetime import date
from decimal import Decimal

import pytest

from wagecheck.rates import RateUnknown, load_rates, rate_on, validate_table


@pytest.mark.parametrize(
    ("jurisdiction", "day", "expected"),
    [
        ("US", date(2026, 12, 12), "7.25"),
        ("US-CA", date(2026, 12, 31), "16.90"),
        ("US-CA", date(2027, 1, 1), "17.40"),
        ("US-CA-SF", date(2026, 6, 30), "19.18"),
        ("US-CA-SF", date(2026, 7, 1), "19.61"),
    ],
)
def test_rate_changes_on_its_effective_date(jurisdiction, day, expected):
    assert rate_on(jurisdiction, day).rate == Decimal(expected)


@pytest.mark.parametrize(
    ("jurisdiction", "day"),
    [
        ("US-CA-SF", date(2027, 7, 1)),  # next rate not announced yet
        ("US-CA", date(2024, 12, 31)),  # before our first row
        ("US-NY", date(2026, 12, 12)),  # not covered
    ],
)
def test_unknown_rates_raise_instead_of_guessing(jurisdiction, day):
    with pytest.raises(RateUnknown):
        rate_on(jurisdiction, day)


def test_table_rejects_a_latest_row_without_an_expiry():
    latest = rate_on("US-CA", date(2027, 1, 1)).model_copy(update={"known_through": None})
    with pytest.raises(ValueError, match="known_through"):
        validate_table([latest])


def test_table_rejects_two_rates_starting_the_same_day():
    row = load_rates()[0]
    with pytest.raises(ValueError, match="same day"):
        validate_table([row, row.model_copy(update={"id": "copy"})])
