"""When the morning digest may run (architecture.md, Flows: morning digest, step 2).

Railway Cron calls POST /jobs/digest at 04:30 and 05:30 UTC on Sunday to Thursday
(`30 4,5 * * 0-4`). One of the two calls is 07:30 in Israel in winter, the other
in summer. This function decides, so a second call on the same date does nothing.
"""
from __future__ import annotations

import hmac
from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

from copilot import settings

TZ = ZoneInfo(settings.TIMEZONE)
DIGEST_TIME = time(7, 30)
WORKDAYS = {6, 0, 1, 2, 3}  # Python weekday(): Sunday=6, Monday=0 ... Thursday=3


@dataclass
class DigestDecision:
    run: bool
    status: int
    reason: str
    date: str = ""


def decide(now_utc: datetime, given_secret: str | None, cron_secret: str, existing_dates: set[str]) -> DigestDecision:
    if not cron_secret or not given_secret or not hmac.compare_digest(given_secret, cron_secret):
        return DigestDecision(False, 401, "wrong or missing cron secret")
    local = now_utc.astimezone(TZ)
    date = local.date().isoformat()
    if local.weekday() not in WORKDAYS:
        return DigestDecision(False, 200, "not a working day", date)
    if local.time() < DIGEST_TIME:
        return DigestDecision(False, 200, "before 07:30 in Israel", date)
    if date in existing_dates:
        return DigestDecision(False, 200, "already created for this date", date)
    return DigestDecision(True, 200, "create", date)
