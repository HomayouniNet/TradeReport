from __future__ import annotations

import unittest
from datetime import date, datetime, timedelta, timezone

from signal_desk.schedule import block_reason, session_close_utc

UTC = timezone.utc


class ScheduleTests(unittest.TestCase):
    def test_crypto_bar_closes_at_the_next_utc_midnight(self) -> None:
        close = session_close_utc("BTC-USD", date(2026, 11, 27))
        self.assertEqual(close, datetime(2026, 11, 28, 0, 0, tzinfo=UTC))

    def test_gold_bar_is_closed_by_22_utc(self) -> None:
        close = session_close_utc("GC=F", date(2026, 11, 27))
        self.assertEqual(close, datetime(2026, 11, 27, 22, 0, tzinfo=UTC))

    def test_window(self) -> None:
        report = date(2026, 11, 27)
        close = session_close_utc("XRP-USD", report)
        self.assertIsNotNone(block_reason("XRP-USD", report, close - timedelta(minutes=1)))
        self.assertIsNone(block_reason("XRP-USD", report, close))
        self.assertIsNone(block_reason("XRP-USD", report, close + timedelta(hours=36)))
        self.assertIsNotNone(block_reason("XRP-USD", report, close + timedelta(hours=36, minutes=1)))
        self.assertIsNone(block_reason("XRP-USD", report, close + timedelta(days=5), force=True))


if __name__ == "__main__":
    unittest.main()
