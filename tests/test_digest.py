"""Ticket #13: morning digest endpoint, once per date."""
from datetime import datetime, timezone

from copilot.digest import decide

SECRET = "s3cret-for-tests"


def utc(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=timezone.utc)


def test_without_the_cron_secret_it_is_401():
    assert decide(utc(2026, 12, 28, 5, 30), None, SECRET, set()).status == 401
    assert decide(utc(2026, 12, 28, 5, 30), "wrong", SECRET, set()).status == 401


def test_winter_the_0530_utc_call_runs_and_the_0430_call_waits():
    # 28 Dec 2026 is a Monday; Israel is UTC+2 in winter.
    assert not decide(utc(2026, 12, 28, 4, 30), SECRET, SECRET, set()).run  # 06:30 local
    d = decide(utc(2026, 12, 28, 5, 30), SECRET, SECRET, set())             # 07:30 local
    assert d.run and d.date == "2026-12-28"


def test_summer_the_0430_utc_call_runs_and_the_0530_call_does_not_repeat_it():
    # 15 Jul 2027 is a Thursday; Israel is UTC+3 in summer.
    first = decide(utc(2027, 7, 15, 4, 30), SECRET, SECRET, set())           # 07:30 local
    assert first.run
    second = decide(utc(2027, 7, 15, 5, 30), SECRET, SECRET, {first.date})  # 08:30 local
    assert not second.run and second.reason == "already created for this date"


def test_a_second_call_on_the_same_date_creates_nothing():
    assert not decide(utc(2026, 12, 28, 5, 31), SECRET, SECRET, {"2026-12-28"}).run


def test_friday_and_saturday_are_skipped():
    assert decide(utc(2027, 1, 1, 5, 30), SECRET, SECRET, set()).reason == "not a working day"  # Friday
    assert decide(utc(2027, 1, 2, 5, 30), SECRET, SECRET, set()).reason == "not a working day"  # Saturday


def test_sunday_is_a_working_day():
    assert decide(utc(2027, 1, 3, 5, 30), SECRET, SECRET, set()).run
