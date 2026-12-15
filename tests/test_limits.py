from datetime import date

import pytest

from wagecheck.limits import DailyLimit, LimitReached


def test_each_visitor_gets_a_share_and_the_total_caps_everyone():
    limit = DailyLimit("reads", per_visitor=2, total=3, today=lambda: date(2026, 12, 15))
    limit.take("a")
    limit.take("a")
    with pytest.raises(LimitReached, match="your 2 reads"):
        limit.take("a")
    limit.take("b")
    with pytest.raises(LimitReached, match="today's reads"):
        limit.take("c")


def test_a_refused_use_is_not_counted():
    limit = DailyLimit("reads", per_visitor=1, total=2, today=lambda: date(2026, 12, 15))
    limit.take("a")
    for _ in range(3):
        with pytest.raises(LimitReached):
            limit.take("a")
    limit.take("b")  # a's refusals did not use up the total


def test_counts_start_again_each_day():
    day = [date(2026, 12, 15)]
    limit = DailyLimit("reads", per_visitor=1, total=1, today=lambda: day[0])
    limit.take("a")
    with pytest.raises(LimitReached):
        limit.take("a")
    day[0] = date(2026, 12, 16)
    limit.take("a")
