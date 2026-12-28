"""Ticket #3: 30 messages per user per hour and a $3 daily model budget."""
from datetime import datetime, timedelta, timezone

import pytest

from copilot.limits import DailyBudget, HourlyMessageLimit, call_cost_usd

T0 = datetime(2026, 12, 28, 8, 0, tzinfo=timezone.utc)  # 10:00 in Israel


def test_31st_message_in_the_hour_is_refused_with_the_time_it_frees_up():
    limit = HourlyMessageLimit()
    for i in range(30):
        assert limit.check_and_record("ella", T0 + timedelta(minutes=i)).allowed
    decision = limit.check_and_record("ella", T0 + timedelta(minutes=31))
    assert not decision.allowed
    assert "11:00" in decision.message  # first message at 10:00 Israel time frees up at 11:00


def test_the_window_rolls_after_an_hour():
    limit = HourlyMessageLimit()
    for i in range(30):
        limit.check_and_record("ella", T0 + timedelta(minutes=i))
    assert limit.check_and_record("ella", T0 + timedelta(hours=1)).allowed


def test_another_user_is_not_affected():
    limit = HourlyMessageLimit()
    for i in range(30):
        limit.check_and_record("ella", T0 + timedelta(minutes=i))
    assert limit.check_and_record("yossi", T0 + timedelta(minutes=31)).allowed


def test_cost_from_tokens_uses_the_model_price():
    # 3,000 input and 300 output tokens on Sonnet 5.5: 3000*2 + 300*10 = 9,000 per million
    assert call_cost_usd("claude-sonnet-5-5", 3000, 300) == pytest.approx(0.009)


def test_cached_tokens_are_cheaper():
    full = call_cost_usd("claude-sonnet-5-5", 3000, 300)
    cached = call_cost_usd("claude-sonnet-5-5", 500, 300, cache_read_tokens=2500)
    assert cached < full


def test_unknown_model_is_an_error_not_a_free_call():
    with pytest.raises(ValueError):
        call_cost_usd("claude-unknown", 10, 10)


def test_budget_stops_the_chat_at_three_dollars():
    budget = DailyBudget()
    budget.record(T0, 2.99)
    assert budget.check(T0).allowed
    budget.record(T0, 0.02)
    decision = budget.check(T0)
    assert not decision.allowed
    assert decision.message == DailyBudget.QUOTA_MESSAGE


def test_budget_resets_at_midnight_israel_time():
    budget = DailyBudget()
    late = datetime(2026, 12, 28, 21, 59, tzinfo=timezone.utc)  # 23:59 in Israel
    budget.record(late, 3.50)
    assert not budget.check(late).allowed
    after_midnight = late + timedelta(minutes=2)  # 00:01 in Israel, still the 28th in UTC
    assert budget.check(after_midnight).allowed
