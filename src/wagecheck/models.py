"""Inputs and outputs of a check.

Every fact is optional. `None` means "the document did not say", which is different from
zero or false, and the engine must treat it that way.
"""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class PayUnit(StrEnum):
    HOUR = "hour"
    WEEK = "week"
    BIWEEK = "biweek"
    SEMIMONTH = "semimonth"
    MONTH = "month"
    YEAR = "year"


class Classification(StrEnum):
    NONEXEMPT = "nonexempt"
    EXEMPT = "exempt"
    CONTRACTOR = "contractor"


class Industry(StrEnum):
    """Only the industries that can change the answer. Everything else is OTHER."""

    OTHER = "other"
    FAST_FOOD = "fast_food"
    HEALTH_CARE = "health_care"
    AGRICULTURE = "agriculture"
    HOSPITALITY = "hospitality"  # hotels, event centers, amusement parks


class HealthFacility(StrEnum):
    """California's health care rate depends on the type of facility."""

    NOT_COVERED = "not_covered"
    LARGE_SYSTEM = "large_system"  # 10,000 or more full-time employees
    DIALYSIS = "dialysis"
    SAFETY_NET = "safety_net"
    COMMUNITY_CLINIC = "community_clinic"  # includes rural and intermittent clinics
    COUNTY_RUN = "county_run"  # the rate depends on the county's population
    OTHER_COVERED = "other_covered"


HoursInWeek = Annotated[Decimal, Field(gt=0, le=168)]


class PayFacts(BaseModel):
    """What we know about one person's pay for one workweek. Money is always Decimal."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    work_date: date | None = None
    # Two-letter code of where the work is done, not where the employer is.
    state: Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")] | None = None
    city: str | None = None
    hours_per_week: HoursInWeek | None = None
    # Weekly hours physically worked inside `city`.
    hours_in_city: Annotated[Decimal, Field(ge=0, le=168)] | None = None
    # US dollars, before tax, excluding tips. Zero is allowed: unpaid work is a real case.
    pay_amount: Annotated[Decimal, Field(ge=0, le=100_000_000)] | None = None
    pay_unit: PayUnit | None = None
    classification: Classification | None = None  # what the employer claims
    tipped: bool | None = None
    industry: Industry | None = None
    fast_food_chain_over_60: bool | None = None  # more than 60 locations nationally
    health_facility: HealthFacility | None = None
    # Hired under an approved out-of-state job order, or doing the same work beside such workers.
    agricultural_job_order: bool | None = None

    @model_validator(mode="after")
    def city_hours_fit_in_the_week(self) -> "PayFacts":
        if (
            self.hours_in_city is not None
            and self.hours_per_week is not None
            and self.hours_in_city > self.hours_per_week
        ):
            raise ValueError("hours_in_city cannot be more than hours_per_week")
        return self


class Verdict(StrEnum):
    PASS = "pass"
    VIOLATION = "violation"
    NEEDS_INFO = "needs_info"  # a missing fact would settle it
    ESCALATE = "escalate"  # the facts are there, but the law or our rule data does not settle it


class Decision(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    verdict: Verdict
    reason: str
    required_rate: Decimal | None = None
    effective_rate: Decimal | None = None  # rounded down to the cent, for display only
    missing: tuple[str, ...] = ()  # PayFacts field names
    assumptions: tuple[str, ...] = ()  # what would have to be false for the verdict to change
    rule_ids: tuple[str, ...] = ()  # every rate and legal rule relied on, for citing and replay
