"""Daily limits for the public demo, so strangers cannot use up the free model quota.

The total is the real protection. The per-visitor share only keeps one person from using it
all: visitors are told apart by IP address, which a determined one can change.
Counts live in memory and start again each UTC day or on restart, which is enough for a demo.
"""

from collections import Counter
from collections.abc import Callable
from datetime import UTC, date, datetime
from threading import Lock


class LimitReached(Exception):
    pass


def _today() -> date:
    return datetime.now(UTC).date()


class DailyLimit:
    def __init__(
        self, what: str, per_visitor: int, total: int, today: Callable[[], date] = _today
    ) -> None:
        self.what, self.per_visitor, self.total = what, per_visitor, total
        self._today = today
        self._day = today()
        self._used: Counter[str] = Counter()
        self._lock = Lock()  # the API answers requests on several threads

    def take(self, visitor: str) -> None:
        """Counts one use, or raises LimitReached without counting it."""
        with self._lock:
            if (day := self._today()) != self._day:
                self._day, self._used = day, Counter()
            if self._used.total() >= self.total:
                raise LimitReached(
                    f"The public demo has used today's {self.what}. Try again tomorrow (UTC)."
                )
            if self._used[visitor] >= self.per_visitor:
                raise LimitReached(
                    f"You have used your {self.per_visitor} {self.what} for today. "
                    "Try again tomorrow (UTC)."
                )
            self._used[visitor] += 1
