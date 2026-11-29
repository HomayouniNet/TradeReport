"""When a report date is allowed to become a signal.

Crypto daily bars used by this repo close at 00:00 UTC. The report job is
dated with America/New_York, and 00:20 UTC is still the previous New York
evening, so the folder date matches the candle that just closed.

COMEX gold's electronic halt is 17:00 America/New_York, which is 21:00 UTC
in summer and 22:00 UTC in winter. 22:00 UTC on the report date is therefore
after the halt in both seasons.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from signal_desk.config import STALE_HOURS

UTC = timezone.utc


def session_close_utc(symbol: str, report_date: date) -> datetime:
    if symbol == "GC=F":
        return datetime(report_date.year, report_date.month, report_date.day, 22, 0, tzinfo=UTC)
    nxt = report_date + timedelta(days=1)
    return datetime(nxt.year, nxt.month, nxt.day, 0, 0, tzinfo=UTC)


def block_reason(symbol: str, report_date: date, now: datetime, force: bool = False) -> str | None:
    """Return a refusal string, or None when generation is allowed."""
    close = session_close_utc(symbol, report_date)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)
    if now < close:
        return "session bar is still open"
    if not force and now > close + timedelta(hours=STALE_HOURS):
        return f"report is older than {STALE_HOURS}h after the session close"
    return None
