"""The engine's spec. Expected answers come from docs/LEGAL_REFERENCE.md, not from engine output."""

from datetime import date
from decimal import Decimal

import pytest

from wagecheck.engine import check
from wagecheck.models import (
    Classification,
    HealthFacility,
    Industry,
    PayFacts,
    PayUnit,
    Verdict,
)

# Industry and tips are stated because they can change the answer: fast food pays $20.00 in
# California, and tips can count toward the minimum outside it.
SF_WORKER = PayFacts(
    work_date=date(2026, 12, 12),
    state="CA",
    city="San Francisco",
    hours_per_week=Decimal(40),
    hours_in_city=Decimal(40),
    pay_amount=Decimal("19.61"),
    pay_unit=PayUnit.HOUR,
    classification=Classification.NONEXEMPT,
    tipped=False,
    industry=Industry.OTHER,
)


def but(**changes) -> PayFacts:
    return SF_WORKER.model_copy(update=changes)


def test_exactly_at_the_threshold_passes_and_cites_the_city_rate():
    decision = check(SF_WORKER)
    assert decision.verdict is Verdict.PASS
    assert decision.required_rate == Decimal("19.61")
    assert "us-ca-sf-2026-07-01" in decision.rule_ids


def test_one_cent_below_the_city_rate_is_a_violation_even_though_the_state_rate_is_met():
    assert check(but(pay_amount=Decimal("19.60"))).verdict is Verdict.VIOLATION


def test_texas_worker_is_held_to_the_federal_rate():
    houston = but(state="TX", city="Houston", pay_amount=Decimal("7.25"))
    assert check(houston).verdict is Verdict.PASS
    assert check(houston.model_copy(update={"pay_amount": Decimal("7.24")})).verdict is (
        Verdict.VIOLATION
    )


def test_missing_date_is_asked_for():
    decision = check(but(work_date=None))
    assert decision.verdict is Verdict.NEEDS_INFO
    assert "work_date" in decision.missing


def test_missing_city_only_matters_when_the_state_rate_is_met():
    # Below the state rate is unlawful in every California city, so no city is needed.
    assert check(but(city=None, hours_in_city=None, pay_amount=Decimal("16.00"))).verdict is (
        Verdict.VIOLATION
    )
    decision = check(but(city=None, hours_in_city=None, pay_amount=Decimal("18.00")))
    assert decision.verdict is Verdict.NEEDS_INFO
    assert "city" in decision.missing


def test_city_we_have_not_researched_is_escalated_not_passed():
    # Many California cities set their own rate, and we hold only some of them.
    assert check(but(city="Palo Alto", pay_amount=Decimal("18.00"))).verdict is Verdict.ESCALATE


def test_date_past_the_last_verified_rate_is_escalated():
    assert check(but(work_date=date(2027, 7, 1))).verdict is Verdict.ESCALATE


def test_annual_salary_is_converted_before_comparing():
    # 40,788.80 / 52 weeks / 40 hours = 19.61
    salaried = but(pay_unit=PayUnit.YEAR, pay_amount=Decimal("40788.80"))
    assert check(salaried).verdict is Verdict.PASS
    assert check(salaried.model_copy(update={"pay_amount": Decimal("40788.79")})).verdict is (
        Verdict.VIOLATION
    )


def test_salary_without_hours_cannot_be_judged():
    decision = check(but(pay_unit=PayUnit.YEAR, pay_amount=Decimal(45000), hours_per_week=None))
    assert decision.verdict is Verdict.NEEDS_INFO
    assert "hours_per_week" in decision.missing


def test_claimed_exemption_is_escalated_because_job_duties_decide_it():
    assert check(but(classification=Classification.EXEMPT)).verdict is Verdict.ESCALATE


# --- Edge cases from docs/READING_LIST.md ----------------------------------------------------


def test_1_under_two_hours_in_the_city_does_not_get_the_city_rate():
    one_hour = but(hours_in_city=Decimal(1), pay_amount=Decimal("18.00"))
    decision = check(one_hour)
    assert decision.verdict is Verdict.ESCALATE  # the other 39 hours may be in another city
    assert "us-ca-sf-2026-07-01" not in decision.rule_ids
    # If that one hour is the whole job, the state rate is all that applies.
    assert check(one_hour.model_copy(update={"hours_per_week": Decimal(1)})).verdict is Verdict.PASS


def test_1b_exactly_two_hours_in_the_city_gets_the_city_rate():
    two_hours = but(hours_in_city=Decimal(2), pay_amount=Decimal("18.00"))
    assert check(two_hours).verdict is Verdict.VIOLATION


def test_2_unknown_city_hours_are_asked_for():
    decision = check(but(hours_in_city=None, pay_amount=Decimal("18.00")))
    assert decision.verdict is Verdict.NEEDS_INFO
    assert decision.missing == ("hours_in_city",)


def test_3_other_states_can_fail_the_federal_rate_but_never_pass():
    new_york = but(state="NY", city="New York", pay_amount=Decimal("10.00"))
    assert check(new_york).verdict is Verdict.ESCALATE
    below = check(new_york.model_copy(update={"pay_amount": Decimal("7.00")}))
    assert below.verdict is Verdict.VIOLATION
    assert any("covers this employer" in a for a in below.assumptions)


NEW_YEAR = {"city": "San Diego", "pay_unit": PayUnit.WEEK, "work_date": date(2026, 12, 30)}


def test_4_a_salary_in_a_week_where_the_rate_changes_is_escalated():
    # San Diego goes from 17.75 to 18.35 on 1 January 2027. $720 / 40 = $18.00.
    assert check(but(**NEW_YEAR, pay_amount=Decimal(720))).verdict is Verdict.ESCALATE
    # Enough for both rates, or too little for either, so the change does not matter.
    assert check(but(**NEW_YEAR, pay_amount=Decimal(740))).verdict is Verdict.PASS
    assert check(but(**NEW_YEAR, pay_amount=Decimal(700))).verdict is Verdict.VIOLATION


def test_4b_hourly_pay_is_judged_by_the_rate_on_the_day():
    hourly = but(city="San Diego", pay_amount=Decimal("18.00"), work_date=date(2026, 12, 31))
    assert check(hourly).verdict is Verdict.PASS
    next_day = hourly.model_copy(update={"work_date": date(2027, 1, 1)})
    assert check(next_day).verdict is Verdict.VIOLATION


@pytest.mark.parametrize(
    ("unit", "enough", "short"),
    [
        # 19.61 x 40 = 784.40 a week
        (PayUnit.WEEK, "784.40", "784.39"),
        (PayUnit.BIWEEK, "1568.80", "1568.79"),
        (PayUnit.SEMIMONTH, "1699.54", "1699.53"),  # 784.40 x 52 / 24 = 1699.5333...
        (PayUnit.MONTH, "3399.07", "3399.06"),  # 784.40 x 52 / 12 = 3399.0666...
    ],
)
def test_5_salaries_at_the_threshold(unit, enough, short):
    assert check(but(pay_unit=unit, pay_amount=Decimal(enough))).verdict is Verdict.PASS
    below = check(but(pay_unit=unit, pay_amount=Decimal(short)))
    assert below.verdict is Verdict.VIOLATION
    assert below.effective_rate == Decimal("19.60")  # never displayed as the rate it misses


@pytest.mark.parametrize(
    "bad",
    [
        {"hours_per_week": 0},
        {"hours_per_week": 200},
        {"pay_amount": "-1"},
        {"hours_per_week": 10, "hours_in_city": 20},
        {"state": "California"},
    ],
)
def test_6_impossible_input_is_rejected(bad):
    with pytest.raises(ValueError):
        PayFacts.model_validate(bad)


def test_6b_unpaid_work_is_a_violation_not_bad_input():
    assert check(but(pay_amount=Decimal(0))).verdict is Verdict.VIOLATION


FAST_FOOD = {"industry": Industry.FAST_FOOD, "pay_amount": Decimal("19.61")}


def test_7_fast_food_depends_on_the_size_of_the_chain():
    unknown = check(but(**FAST_FOOD))
    assert unknown.verdict is Verdict.NEEDS_INFO
    assert unknown.missing == ("fast_food_chain_over_60",)
    assert check(but(**FAST_FOOD, fast_food_chain_over_60=False)).verdict is Verdict.PASS
    large = check(but(**FAST_FOOD, fast_food_chain_over_60=True))
    assert large.verdict is Verdict.VIOLATION
    assert large.required_rate == Decimal("20.00")
    assert any("not exempt" in a for a in large.assumptions)


def test_7b_a_city_rate_above_the_fast_food_rate_wins():
    emeryville = but(
        city="Emeryville",
        industry=Industry.FAST_FOOD,
        fast_food_chain_over_60=True,
        pay_amount=Decimal("20.00"),
    )
    decision = check(emeryville)
    assert decision.verdict is Verdict.VIOLATION
    assert decision.required_rate == Decimal("20.34")


def test_8_unstated_classification_is_asked_for():
    decision = check(but(classification=None))
    assert decision.verdict is Verdict.NEEDS_INFO
    assert decision.missing == ("classification",)


@pytest.mark.parametrize(
    "name", ["SF", "san francisco", "San Francisco, CA", "City of San Francisco"]
)
def test_10_spellings_of_the_same_city(name):
    assert check(but(city=name)).required_rate == Decimal("19.61")


def test_10b_south_san_francisco_is_a_different_city():
    assert check(but(city="South San Francisco")).verdict is Verdict.ESCALATE


# --- Industries, tips and contractors --------------------------------------------------------


def test_unknown_industry_is_asked_for_only_when_it_matters():
    asked = check(but(industry=None))
    assert asked.verdict is Verdict.NEEDS_INFO
    assert asked.missing == ("industry",)
    # $25 beats every rate we hold, and $16 is below every one of them.
    assert check(but(industry=None, pay_amount=Decimal("25.00"))).verdict is Verdict.PASS
    assert check(but(industry=None, pay_amount=Decimal("16.00"))).verdict is Verdict.VIOLATION


@pytest.mark.parametrize(
    ("facility", "rate"),
    [
        (HealthFacility.LARGE_SYSTEM, "25.00"),
        (HealthFacility.DIALYSIS, "25.00"),
        (HealthFacility.COMMUNITY_CLINIC, "22.00"),
        (HealthFacility.OTHER_COVERED, "23.00"),
        (HealthFacility.NOT_COVERED, "19.61"),
        (HealthFacility.SAFETY_NET, "19.61"),  # its own rate is 19.28, so the city rate wins
    ],
)
def test_health_care_rate_depends_on_the_facility(facility, rate):
    worker = but(industry=Industry.HEALTH_CARE, health_facility=facility, pay_amount=Decimal(rate))
    assert check(worker).verdict is Verdict.PASS
    assert check(worker).required_rate == Decimal(rate)
    short = worker.model_copy(update={"pay_amount": Decimal(rate) - Decimal("0.01")})
    assert check(short).verdict is Verdict.VIOLATION


def test_county_health_facilities_are_escalated_below_the_top_rate():
    county = but(industry=Industry.HEALTH_CARE, health_facility=HealthFacility.COUNTY_RUN)
    assert check(county).verdict is Verdict.ESCALATE
    assert check(county.model_copy(update={"pay_amount": Decimal(25)})).verdict is Verdict.PASS


def test_the_farm_rate_starts_in_2027():
    farm = but(
        industry=Industry.AGRICULTURE, agricultural_job_order=True, work_date=date(2026, 12, 31)
    )
    assert check(farm).verdict is Verdict.PASS
    later = check(farm.model_copy(update={"work_date": date(2027, 1, 1)}))
    assert later.verdict is Verdict.VIOLATION
    assert later.required_rate == Decimal("20.40")


def test_hotel_work_is_escalated_where_a_hotel_rate_exists():
    hotel = but(industry=Industry.HOSPITALITY, city="Los Angeles")
    assert check(hotel).verdict is Verdict.ESCALATE
    assert check(hotel.model_copy(update={"city": "San Francisco"})).verdict is Verdict.PASS


def test_tips_matter_in_texas_but_not_in_california():
    texas = but(state="TX", city="Houston", pay_amount=Decimal("2.13"))
    assert check(texas.model_copy(update={"tipped": True})).verdict is Verdict.ESCALATE
    unknown = check(texas.model_copy(update={"tipped": None}))
    assert unknown.verdict is Verdict.NEEDS_INFO
    assert unknown.missing == ("tipped",)
    assert check(but(tipped=True, pay_amount=Decimal("19.00"))).verdict is Verdict.VIOLATION


def test_contractors_are_escalated():
    assert check(but(classification=Classification.CONTRACTOR)).verdict is Verdict.ESCALATE


# --- California salaries and dates -----------------------------------------------------------


def test_a_california_salary_is_not_spread_over_overtime_hours():
    # $1,000 / 60 hours looks like $16.67. Over the 40 regular hours it is $25.00.
    sixty = but(pay_unit=PayUnit.WEEK, pay_amount=Decimal(1000), hours_per_week=Decimal(60))
    sixty = sixty.model_copy(update={"hours_in_city": Decimal(60)})
    assert check(sixty).verdict is Verdict.ESCALATE
    # $700 is below the rate even for 40 hours.
    assert check(sixty.model_copy(update={"pay_amount": Decimal(700)})).verdict is Verdict.VIOLATION


def test_a_texas_salary_is_spread_over_all_hours():
    texas = but(state="TX", pay_unit=PayUnit.WEEK, hours_per_week=Decimal(60))
    assert check(texas.model_copy(update={"pay_amount": Decimal("435.00")})).verdict is Verdict.PASS
    assert check(texas.model_copy(update={"pay_amount": Decimal("434.99")})).verdict is (
        Verdict.VIOLATION
    )


def test_a_california_pass_after_the_last_federal_check_says_so():
    decision = check(but(work_date=date(2027, 2, 1)))
    assert decision.verdict is Verdict.PASS
    assert any("federal rate, last checked" in a for a in decision.assumptions)


def test_nothing_known_asks_for_the_basics():
    decision = check(PayFacts())
    assert decision.verdict is Verdict.NEEDS_INFO
    assert {"work_date", "state", "pay_amount", "pay_unit", "classification"} <= set(
        decision.missing
    )
