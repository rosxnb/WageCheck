"""Rules that must hold for any input, not only the examples in test_engine.py."""

import itertools
from datetime import date, timedelta
from decimal import Decimal

import pytest
from hypothesis import assume, event, given, settings
from hypothesis import strategies as st

from wagecheck.engine import check
from wagecheck.models import Classification, HealthFacility, Industry, PayFacts, PayUnit, Verdict
from wagecheck.rates import load_rates
from wagecheck.sources import load_rules

VALUES = {
    "work_date": st.dates(date(2025, 7, 1), date(2027, 7, 31)),
    "state": st.sampled_from(["CA", "CA", "CA", "TX", "NY"]),
    "city": st.sampled_from(
        ["San Francisco", "San Diego", "Emeryville", "Oakland", "Fresno", "Houston"]
    ),
    "hours_per_week": st.sampled_from([Decimal(h) for h in ("1", "20", "37.5", "40", "60")]),
    "hours_in_city": st.sampled_from([Decimal(h) for h in ("0", "1", "2", "20", "40")]),
    "pay_amount": st.one_of(
        st.decimals(min_value=15, max_value=27, places=2),
        st.decimals(min_value=0, max_value=30, places=2),
        st.decimals(min_value=200, max_value=60_000, places=2),
    ),
    "pay_unit": st.sampled_from([PayUnit.HOUR] * 6 + list(PayUnit)),
    # Weighted toward nonexempt, as the other two always escalate and would hide everything else.
    "classification": st.sampled_from([Classification.NONEXEMPT] * 6 + list(Classification)),
    "tipped": st.booleans(),
    "industry": st.sampled_from(Industry),
    "fast_food_chain_over_60": st.booleans(),
    "health_facility": st.sampled_from(HealthFacility),
    "agricultural_job_order": st.booleans(),
}
SETTLED = {Verdict.PASS, Verdict.VIOLATION}


@st.composite
def pay_facts(draw, unknowns: bool = True) -> PayFacts:
    optional = {name: st.none() | value if unknowns else value for name, value in VALUES.items()}
    values = draw(st.fixed_dictionaries(optional))
    week, city = values["hours_per_week"], values["hours_in_city"]
    if week is not None and city is not None and (city > week or draw(st.booleans())):
        values["hours_in_city"] = week  # the common case: all the work is in one city
    return PayFacts(**values)


@settings(max_examples=600, deadline=None)
@given(pay_facts(), st.decimals(min_value="0.01", max_value=1000, places=2))
def test_a_raise_never_turns_a_pass_into_anything_worse(facts, raise_by):
    assume(facts.pay_amount is not None)
    if check(facts).verdict is Verdict.PASS:
        richer = facts.model_copy(update={"pay_amount": facts.pay_amount + raise_by})
        assert check(richer).verdict is Verdict.PASS


@settings(max_examples=3000, deadline=None)
@given(pay_facts(unknowns=False), st.sets(st.sampled_from(sorted(VALUES)), max_size=4))
def test_learning_a_missing_fact_never_reverses_a_settled_verdict(complete, hidden):
    before = check(complete.model_copy(update=dict.fromkeys(hidden)))
    event(f"before: {before.verdict}")
    if before.verdict in SETTLED:
        assert check(complete).verdict is before.verdict


@settings(max_examples=600, deadline=None)
@given(pay_facts())
def test_every_decision_explains_itself(facts):
    decision = check(facts)
    assert decision.reason
    assert (decision.verdict is Verdict.NEEDS_INFO) == bool(decision.missing)
    for name in decision.missing:  # only ask for what we do not know
        assert getattr(facts, name) is None
    known_ids = {r.id for r in load_rates()} | {r.id for r in load_rules()}
    assert set(decision.rule_ids) <= known_ids
    if decision.verdict in SETTLED:
        assert decision.required_rate is not None and decision.effective_rate is not None
        assert decision.rule_ids
        below = decision.effective_rate < decision.required_rate
        assert below == (decision.verdict is Verdict.VIOLATION)


@settings(max_examples=300, deadline=None)
@given(pay_facts(unknowns=False), st.integers(0, 3000))
def test_no_pass_on_a_date_before_our_first_rate(facts, days):
    early = facts.model_copy(update={"work_date": date(2009, 7, 23) - timedelta(days=days)})
    assert check(early).verdict not in SETTLED


INDUSTRY_CASES = [
    {"industry": Industry.OTHER},
    {"industry": Industry.HOSPITALITY},
    *({"industry": Industry.FAST_FOOD, "fast_food_chain_over_60": v} for v in (False, True)),
    *({"industry": Industry.AGRICULTURE, "agricultural_job_order": v} for v in (False, True)),
    *({"industry": Industry.HEALTH_CARE, "health_facility": v} for v in HealthFacility),
]
PAY_LEVELS = ["2.13", "7.24", "7.25", "16.89", "16.90", "18", "19.61", "20", "20.34", "22", "25"]


@pytest.mark.parametrize("hidden", sorted(VALUES))
def test_hiding_any_one_fact_never_settles_a_case_wrongly(hidden):
    """The same rule as above, but exhaustive over a grid, so it does not depend on luck."""
    grid = itertools.product(
        INDUSTRY_CASES,
        PAY_LEVELS,
        [("CA", "San Francisco"), ("CA", "Emeryville"), ("CA", "Fresno"), ("TX", "Houston")],
        Classification,
        (False, True),
    )
    for details, pay, (state, city), classification, tipped in grid:
        complete = PayFacts(
            work_date=date(2026, 12, 12),
            state=state,
            city=city,
            hours_per_week=Decimal(40),
            hours_in_city=Decimal(40),
            pay_amount=Decimal(pay),
            pay_unit=PayUnit.HOUR,
            classification=classification,
            tipped=tipped,
            **details,
        )
        before = check(complete.model_copy(update={hidden: None}))
        if before.verdict in SETTLED:
            assert check(complete).verdict is before.verdict, complete
