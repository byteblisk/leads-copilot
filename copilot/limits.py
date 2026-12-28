"""The three layers of limits from architecture.md that live in our code.

Pure logic with an injected clock, so the tests need no database and no network.
The counters move to Postgres in ticket #1; the rules stay here.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from copilot import settings

TZ = ZoneInfo(settings.TIMEZONE)


def call_cost_usd(model: str, input_tokens: int, output_tokens: int,
                  cache_write_tokens: int = 0, cache_read_tokens: int = 0) -> float:
    """Cost of one model call from its token counts."""
    if model not in settings.PRICES:
        raise ValueError(f"no price for model {model!r}; add it to settings.PRICES")
    p = settings.PRICES[model]
    return (input_tokens * p["input"] + output_tokens * p["output"]
            + cache_write_tokens * p["cache_write"] + cache_read_tokens * p["cache_read"]) / 1_000_000


@dataclass
class Decision:
    allowed: bool
    message: str = ""


class HourlyMessageLimit:
    """30 messages per user per rolling hour (spec.md §6, check 3)."""

    def __init__(self, limit: int = settings.MESSAGES_PER_USER_PER_HOUR):
        self.limit = limit
        self._sent: dict[str, deque[datetime]] = defaultdict(deque)

    def check_and_record(self, user: str, now: datetime) -> Decision:
        window = self._sent[user]
        while window and now - window[0] >= timedelta(hours=1):
            window.popleft()
        if len(window) >= self.limit:
            free_at = (window[0] + timedelta(hours=1)).astimezone(TZ)
            return Decision(False, f"הגעת ל-{self.limit} הודעות בשעה. אפשר להמשיך ב-{free_at:%H:%M}.")
        window.append(now)
        return Decision(True)


class DailyBudget:
    """$3 a day for all model calls together (spec.md §6, check 4).

    The day starts at midnight Israel time.
    """

    QUOTA_MESSAGE = "נגמרה המכסה להיום, נחזור מחר."

    def __init__(self, budget_usd: float = settings.DAILY_BUDGET_USD):
        self.budget_usd = budget_usd
        self._spent: dict[str, float] = defaultdict(float)

    @staticmethod
    def _day(now: datetime) -> str:
        return now.astimezone(TZ).date().isoformat()

    def spent_today(self, now: datetime) -> float:
        return self._spent[self._day(now)]

    def check(self, now: datetime) -> Decision:
        if self.spent_today(now) >= self.budget_usd:
            return Decision(False, self.QUOTA_MESSAGE)
        return Decision(True)

    def record(self, now: datetime, cost_usd: float) -> None:
        self._spent[self._day(now)] += cost_usd
