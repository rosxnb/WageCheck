"""Decides whether pay meets the minimum wage. No LLM, no I/O, no clock: same facts, same answer.

How unknown facts are handled: `check` tries every value an unknown fact could have. If the
verdict is the same each time, the fact does not matter and the verdict stands. If not, the
answer is `needs_info` and names the fact. So an unknown is never treated as "no".

The spec is tests/test_engine.py. The sources are in docs/LEGAL_REFERENCE.md and the reasoning
behind each rule is in docs/RESEARCH_LOG.md.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal
from fractions import Fraction

from wagecheck.models import (
    Classification,
    Decision,
    HealthFacility,
    Industry,
    PayFacts,
    PayUnit,
    Verdict,
)
from wagecheck.places import CITIES, city_jurisdiction
from wagecheck.rates import (
    Rate,
    RateUnknown,
    changes_between,
    rate_on,
    starts_on,
    verified_through,
)

ENGINE_VERSION = "1.0.0"

# 29 CFR 778.113(b): 12 months or 24 half-months over 52 weeks.
PERIODS_PER_YEAR = {
    PayUnit.WEEK: 52,
    PayUnit.BIWEEK: 26,
    PayUnit.SEMIMONTH: 24,
    PayUnit.MONTH: 12,
    PayUnit.YEAR: 1,
}
WEEKS_PER_YEAR = 52
CA_REGULAR_HOURS = 40  # Labor Code 515(d)
CITY_HOURS_TEST = 2  # every city we hold uses two hours a week
HOSPITALITY_RATE_CITIES = {"US-CA-LA", "US-CA-SD", "US-CA-OAK"}

# fmt: off
STATES = frozenset({
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI",
    "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN",
    "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH",
    "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA",
    "WV", "WI", "WY",
})
# fmt: on

HEALTH_RATES = {
    HealthFacility.LARGE_SYSTEM: "US-CA/health-large-system",
    HealthFacility.DIALYSIS: "US-CA/health-dialysis",
    HealthFacility.SAFETY_NET: "US-CA/health-safety-net",
    HealthFacility.COMMUNITY_CLINIC: "US-CA/health-community-clinic",
    HealthFacility.OTHER_COVERED: "US-CA/health-other-covered",
}

# Facts that only matter for one industry. Not worth asking about until the industry is known.
INDUSTRY_DETAILS = {"fast_food_chain_over_60", "health_facility", "agricultural_job_order"}


def check(facts: PayFacts) -> Decision:
    unknown = _next_unknown(facts)
    if unknown is None:
        return _decide(facts)
    name, values = unknown
    return _combine(name, [check(facts.model_copy(update={name: value})) for value in values])


def _next_unknown(facts: PayFacts) -> tuple[str, Iterable[object]] | None:
    if facts.classification is None:
        return "classification", Classification
    if facts.classification is not Classification.NONEXEMPT:
        return None
    if facts.industry is None:
        return "industry", Industry
    if facts.state == "CA":  # tips never count in California, so it is not asked there
        if facts.industry is Industry.FAST_FOOD and facts.fast_food_chain_over_60 is None:
            return "fast_food_chain_over_60", (False, True)
        if facts.industry is Industry.HEALTH_CARE and facts.health_facility is None:
            return "health_facility", HealthFacility
        if facts.industry is Industry.AGRICULTURE and facts.agricultural_job_order is None:
            return "agricultural_job_order", (False, True)
    elif facts.state is not None and facts.tipped is None:
        return "tipped", (False, True)
    return None


def _combine(name: str, branches: list[Decision]) -> Decision:
    verdicts = {b.verdict for b in branches}
    if verdicts == {Verdict.PASS}:
        return max(branches, key=lambda b: b.required_rate or Decimal(0))
    if verdicts == {Verdict.VIOLATION}:
        # The lowest of the rates is the one owed whatever the unknown fact turns out to be.
        return min(branches, key=lambda b: b.required_rate or Decimal(0))
    if verdicts == {Verdict.ESCALATE}:
        return branches[0]

    missing = [m for b in branches for m in b.missing]
    if verdicts != {Verdict.NEEDS_INFO}:
        missing.insert(0, name)
    if name == "industry":
        missing = [m for m in missing if m not in INDUSTRY_DETAILS] or [name]
    missing = list(dict.fromkeys(missing))
    return Decision(
        verdict=Verdict.NEEDS_INFO,
        reason=_needs(missing),
        effective_rate=next((b.effective_rate for b in branches if b.effective_rate), None),
        missing=tuple(missing),
        rule_ids=_unique(r for b in branches for r in b.rule_ids),
    )


def _decide(facts: PayFacts) -> Decision:
    """Every fact with a fixed set of values is known here, unless it cannot matter."""
    if facts.classification is Classification.EXEMPT:
        return _escalate(
            "The employer says this worker is exempt. Job duties decide that, not the job title "
            "or the salary alone.",
            rule_ids=("exempt-duties-test",),
        )
    if facts.classification is Classification.CONTRACTOR:
        return _escalate(
            "The worker is described as a contractor. Whether they are legally an employee "
            "depends on how they actually work.",
            rule_ids=("contractor-fact-specific",),
        )

    needed = ["work_date", "state", "pay_amount", "pay_unit"]
    if facts.pay_unit is not PayUnit.HOUR and facts.pay_unit is not None:
        needed.append("hours_per_week")
    missing = [name for name in needed if getattr(facts, name) is None]
    if missing:
        return Decision(verdict=Verdict.NEEDS_INFO, reason=_needs(missing), missing=tuple(missing))

    assert facts.work_date is not None
    decision = _decide_on(facts, facts.work_date)
    if facts.pay_unit is PayUnit.HOUR:
        return decision  # each hour is judged by the rate on the day it was worked

    # A salary covers a whole week, and we know only one day in it. If a rate changes within
    # reach of that day and the answer depends on which side we are on, we cannot say.
    for day in _days_across_a_change(facts.work_date):
        other = _decide_on(facts, day)
        if other.verdict is not decision.verdict:
            return _escalate(
                f"A rate changes close to {facts.work_date}, and the answer depends on which "
                "days of that week were worked.",
                effective_rate=decision.effective_rate,
                rule_ids=_unique((*decision.rule_ids, *other.rule_ids)),
            )
    return decision


def _days_across_a_change(day: date) -> list[date]:
    week = timedelta(days=6)
    before = [change - timedelta(days=1) for change in changes_between(day - week, day)]
    return before + changes_between(day, day + week)


def _decide_on(facts: PayFacts, day: date) -> Decision:
    if facts.state == "CA":
        return _california(facts, day)
    if facts.state not in STATES:
        return _escalate(f"{facts.state} is not a US state we recognise. Territories are not held.")
    return _federal(facts, day)


# --- Pay ---------------------------------------------------------------------------------------


def _hourly_pay(facts: PayFacts, most_hours: int | None = None) -> Fraction:
    """Exact, so rounding can never decide a verdict."""
    assert facts.pay_amount is not None and facts.pay_unit is not None
    amount = Fraction(facts.pay_amount)
    if facts.pay_unit is PayUnit.HOUR:
        return amount
    assert facts.hours_per_week is not None
    hours = Fraction(facts.hours_per_week)
    if most_hours is not None:
        hours = min(hours, Fraction(most_hours))
    return amount * PERIODS_PER_YEAR[facts.pay_unit] / WEEKS_PER_YEAR / hours


def _cents(value: Fraction) -> Decimal:
    """Rounded down, so pay just under a rate is never displayed as meeting it."""
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    return exact.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def _is_salary(facts: PayFacts) -> bool:
    return facts.pay_unit is not PayUnit.HOUR


def _pay_rules(facts: PayFacts) -> tuple[str, ...]:
    return ("salary-must-meet-hourly-rate", "salary-to-weekly") if _is_salary(facts) else ()


def _pass_assumptions(facts: PayFacts) -> list[str]:
    covered = "The salary covers" if _is_salary(facts) else "The hourly rate is paid for"
    notes = [f"{covered} every hour worked, with none left unpaid."]
    if facts.hours_per_week is not None and facts.hours_per_week > CA_REGULAR_HOURS:
        notes.append("Overtime pay is owed separately and is not checked here.")
    return notes


# --- Federal law, Texas and other states ---------------------------------------------------------


def _federal(facts: PayFacts, day: date) -> Decision:
    paid = _hourly_pay(facts)
    in_texas = facts.state == "TX"
    rules = _pay_rules(facts)
    if in_texas:
        rules += ("tx-adopts-federal-rate", "tx-yields-to-federal", "tx-no-city-rates")
    try:
        federal = rate_on("US", day)
    except RateUnknown as error:
        return _escalate(_stale(error), effective_rate=_cents(paid), rule_ids=rules)
    rules = (federal.id, *rules)

    if paid < Fraction(federal.rate):
        if facts.tipped:
            return _escalate(
                f"Pay is below ${federal.rate}, but this worker gets tips and federal law can "
                "count some tips toward the minimum.",
                effective_rate=_cents(paid),
                rule_ids=(*rules, "flsa-tipped"),
            )
        if facts.industry is Industry.AGRICULTURE:
            return _escalate(
                f"Pay is below ${federal.rate}, but some farm work is exempt and we have not "
                "researched those exemptions.",
                effective_rate=_cents(paid),
                rule_ids=rules,
            )
        assumptions = ["The worker is not under 20 and in their first 90 days on the job."]
        if not in_texas:  # in Texas the state adopts the same rate, so coverage changes nothing
            assumptions.append("Federal wage law covers this employer, as it does most.")
            rules += ("flsa-coverage",)
        return _violation(facts, paid, [federal], (*rules, "flsa-youth-wage"), assumptions)

    if not in_texas:
        return _escalate(
            f"Pay meets the federal rate, but we hold no state or city rates for {facts.state}.",
            effective_rate=_cents(paid),
            rule_ids=rules,
        )
    return _pass(facts, paid, [federal], rules, _pass_assumptions(facts))


# --- California ----------------------------------------------------------------------------------


@dataclass
class _Extra:
    """What the industry adds on top of the general California rate."""

    rate: Rate | None = None
    rules: tuple[str, ...] = ()
    assumptions: list[str] = field(default_factory=list)
    unsettled: str | None = None  # why we cannot say, once the rates we do know are met


def _california(facts: PayFacts, day: date) -> Decision:
    overlong_salary = (
        _is_salary(facts)
        and facts.hours_per_week is not None
        and facts.hours_per_week > CA_REGULAR_HOURS
    )
    paid = _hourly_pay(facts, most_hours=CA_REGULAR_HOURS)
    rules = _pay_rules(facts)
    if _is_salary(facts):
        rules += ("ca-salary-covers-regular-hours",)
    try:
        state = rate_on("US-CA", day)
    except RateUnknown as error:
        return _escalate(_stale(error), effective_rate=_cents(paid), rule_ids=rules)

    extra = _industry_extra(facts, day, paid)
    applicable = [state] + ([extra.rate] if extra.rate else [])
    rules += ("ca-most-protective", *extra.rules)
    city = city_jurisdiction(facts.city) if facts.city else None
    city_assumptions: list[str] = []
    unsettled = extra.unsettled

    if city and facts.hours_in_city is not None and facts.hours_in_city >= CITY_HOURS_TEST:
        rules += (CITIES[city][1],)
        try:
            applicable.append(rate_on(city, day))
        except RateUnknown as error:
            unsettled = unsettled or _stale(error)
        city_assumptions, city_rules = _city_assumptions(city)
        rules += city_rules

    if any(paid < Fraction(rate.rate) for rate in applicable):
        assumptions = ["The worker is not a learner in their first 160 hours."]
        highest = max(applicable, key=lambda r: r.rate)
        if extra.rate and highest is extra.rate:
            assumptions += extra.assumptions
        if highest.jurisdiction in CITIES:
            assumptions += city_assumptions
        return _violation(
            facts,
            paid,
            applicable,
            (*rules, "ca-lower-wage-unlawful", "ca-learners"),
            assumptions,
        )

    rule_ids = (*(r.id for r in applicable), *rules)
    hospitality_rate = facts.industry is Industry.HOSPITALITY and city in HOSPITALITY_RATE_CITIES
    if unsettled is None and hospitality_rate:
        unsettled = f"{facts.city} has separate hotel and hospitality rates that we do not hold."
        rule_ids += ("sd-hospitality",)
    if unsettled is None and overlong_salary:
        unsettled = (
            "This salary is for more than 40 hours a week. California treats a salary as pay for "
            "regular hours only, so the extra hours need a separate overtime check."
        )
    if unsettled is None and facts.city and city is None:
        unsettled = (
            f"Pay meets the California rate, but we hold no rate for {facts.city}, and many "
            "California cities set a higher one."
        )
    if unsettled:
        return _escalate(unsettled, effective_rate=_cents(paid), rule_ids=rule_ids)

    location = ["city", "hours_in_city", "hours_per_week"]
    missing = [name for name in location if getattr(facts, name) is None]
    if missing:
        return Decision(
            verdict=Verdict.NEEDS_INFO,
            reason=_needs(missing),
            effective_rate=_cents(paid),
            missing=tuple(missing),
            rule_ids=_unique(rule_ids),
        )
    assert facts.hours_in_city is not None and facts.hours_per_week is not None
    if facts.hours_in_city < facts.hours_per_week:
        return _escalate(
            f"Some of the week is worked outside {facts.city}. We do not know where, and another "
            "city may set a higher rate.",
            effective_rate=_cents(paid),
            rule_ids=rule_ids,
        )

    assumptions = _pass_assumptions(facts)
    if _is_salary(facts):
        rule_ids += ("ca-no-borrowing",)
    checked_through = verified_through("US")
    if day > checked_through:
        assumptions.append(
            f"The federal rate, last checked {checked_through}, has not risen above California's."
        )
    return _pass(facts, paid, applicable, rule_ids, assumptions)


def _industry_extra(facts: PayFacts, day: date, paid: Fraction) -> _Extra:
    if facts.industry is Industry.FAST_FOOD and facts.fast_food_chain_over_60:
        return _extra_rate(
            "US-CA/fast-food",
            day,
            ("ca-fast-food-chain-size", "ca-fast-food-local-rate", "ca-fast-food-exemptions"),
            "The restaurant is not exempt, for example as a bakery or inside a grocery store, "
            "airport or hotel. The employer has to prove an exemption.",
        )
    if facts.industry is Industry.AGRICULTURE and facts.agricultural_job_order:
        return _extra_rate("US-CA/agriculture", day, ("ca-agriculture-coverage",))
    if facts.industry is Industry.HEALTH_CARE:
        rules = ("ca-health-care-coverage",)
        facility = facts.health_facility
        if facility is HealthFacility.COUNTY_RUN:
            # No county rate is above the large-system rate, so pay at that level settles it.
            top = _extra_rate(HEALTH_RATES[HealthFacility.LARGE_SYSTEM], day, rules)
            if top.rate and paid >= Fraction(top.rate.rate):
                return _Extra(rules=(*rules, top.rate.id))
            return _Extra(
                rules=rules,
                unsettled="County-run facilities have their own rates, which depend on the "
                "county's population.",
            )
        if facility is not None and facility in HEALTH_RATES:
            waiver = "The worker provides care or support services at the facility"
            if facility is HealthFacility.COMMUNITY_CLINIC:
                waiver += ", and the clinic has no state waiver delaying the increase"
            return _extra_rate(HEALTH_RATES[facility], day, rules, waiver + ".")
    return _Extra()


def _extra_rate(
    jurisdiction: str, day: date, rules: tuple[str, ...], assumption: str | None = None
) -> _Extra:
    if day < starts_on(jurisdiction):
        return _Extra(rules=rules)
    try:
        rate = rate_on(jurisdiction, day)
    except RateUnknown as error:
        return _Extra(rules=rules, unsettled=_stale(error))
    return _Extra(rate=rate, rules=rules, assumptions=[assumption] if assumption else [])


def _city_assumptions(city: str) -> tuple[list[str], tuple[str, ...]]:
    name = CITIES[city][0]
    assumptions = [f"No union contract waives the {name} rate."]
    rules: tuple[str, ...] = (
        ("sf-union-waiver", "sf-hours-inside-city") if city == "US-CA-SF" else ()
    )
    if city == "US-CA-SJ":
        assumptions.append("The employer pays San José business tax or has a facility there.")
        rules = ("san-jose-employers",)
    return assumptions, rules


# --- Building decisions --------------------------------------------------------------------------

_LABELS = {
    "work_date": "the date of the work",
    "state": "the state where the work is done",
    "city": "the city where the work is done",
    "hours_per_week": "the hours worked per week",
    "hours_in_city": "the weekly hours worked inside the city",
    "pay_amount": "the pay amount",
    "pay_unit": "what period the pay covers",
    "classification": "whether the worker is nonexempt, exempt or a contractor",
    "tipped": "whether the worker gets tips",
    "industry": "the industry",
    "fast_food_chain_over_60": "whether the chain has more than 60 locations nationally",
    "health_facility": "the type of health care facility",
    "agricultural_job_order": "whether the farm work is under an approved out-of-state job order",
}


def _needs(missing: list[str]) -> str:
    return "The answer depends on " + "; ".join(_LABELS[name] for name in missing) + "."


def _unique(ids: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(ids))


def _stale(error: RateUnknown) -> str:
    return f"We cannot vouch for the rate on this date: {error}."


def _escalate(
    reason: str, effective_rate: Decimal | None = None, rule_ids: Iterable[str] = ()
) -> Decision:
    return Decision(
        verdict=Verdict.ESCALATE,
        reason=reason,
        effective_rate=effective_rate,
        rule_ids=_unique(rule_ids),
    )


def _pass(
    facts: PayFacts,
    paid: Fraction,
    rates: list[Rate],
    rules: tuple[str, ...],
    assumptions: list[str],
) -> Decision:
    highest = max(rates, key=lambda r: r.rate)
    return Decision(
        verdict=Verdict.PASS,
        reason=f"Pay works out to ${_cents(paid)} an hour. The highest rate that applies is "
        f"${highest.rate}.",
        required_rate=highest.rate,
        effective_rate=_cents(paid),
        assumptions=tuple(assumptions),
        rule_ids=_unique((*(r.id for r in rates), *rules)),
    )


def _violation(
    facts: PayFacts,
    paid: Fraction,
    rates: list[Rate],
    rules: tuple[str, ...],
    assumptions: list[str],
) -> Decision:
    highest = max(rates, key=lambda r: r.rate)
    return Decision(
        verdict=Verdict.VIOLATION,
        reason=f"Pay works out to ${_cents(paid)} an hour, below the ${highest.rate} required.",
        required_rate=highest.rate,
        effective_rate=_cents(paid),
        assumptions=tuple(assumptions),
        rule_ids=_unique((*(r.id for r in rates), *rules)),
    )
