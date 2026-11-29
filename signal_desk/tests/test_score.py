from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from signal_desk.score import resolve, score_exit

UTC = timezone.utc
T0 = datetime(2026, 11, 28, 1, 0, tzinfo=UTC)
ATR = 10.0


def bar(minute: int, open_: float, high: float, low: float, close: float) -> dict:
    return {
        "open_time": T0 + timedelta(minutes=minute),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
    }


class ScoreTests(unittest.TestCase):
    def test_limit_stays_pending_until_touched(self) -> None:
        outcome = resolve(
            "long", "limit", 100, 90, 120, T0, T0 + timedelta(hours=8),
            [bar(0, 110, 112, 105, 108)], T0 + timedelta(hours=1), ATR,
        )
        self.assertEqual(outcome["status"], "pending")

    def test_limit_target(self) -> None:
        outcome = resolve(
            "long", "limit", 100, 90, 112, T0, T0 + timedelta(hours=8),
            [bar(0, 104, 113, 99, 111)], T0 + timedelta(hours=1), ATR,
        )
        self.assertEqual(outcome["status"], "target")
        self.assertEqual(outcome["fill_price"], 100)
        self.assertEqual(outcome["exit_price"], 112)

    def test_same_bar_stop_beats_target(self) -> None:
        outcome = resolve(
            "long", "limit", 100, 90, 112, T0, T0 + timedelta(hours=8),
            [bar(0, 104, 113, 89, 111)], T0 + timedelta(hours=1), ATR,
        )
        self.assertEqual(outcome["status"], "stopped")
        self.assertEqual(outcome["exit_price"], 90)

    def test_gap_through_stop_exits_at_open(self) -> None:
        outcome = resolve(
            "long", "limit", 100, 90, 120, T0, T0 + timedelta(hours=8),
            [bar(0, 104, 105, 100, 102), bar(30, 85, 88, 80, 86)],
            T0 + timedelta(hours=2), ATR,
        )
        self.assertEqual(outcome["status"], "stopped")
        self.assertEqual(outcome["exit_price"], 85)

    def test_pending_expires_without_a_result(self) -> None:
        outcome = resolve(
            "long", "limit", 100, 90, 120, T0, T0 + timedelta(hours=2),
            [bar(0, 110, 112, 105, 108)], T0 + timedelta(hours=3), ATR,
        )
        self.assertEqual(outcome["status"], "expired")
        self.assertIsNone(outcome["fill_price"])

    def test_horizon_closes_at_last_bar(self) -> None:
        outcome = resolve(
            "long", "market", None, 90, 130, T0, T0 + timedelta(hours=1),
            [bar(0, 100, 104, 98, 102), bar(30, 102, 106, 101, 105)],
            T0 + timedelta(hours=2), ATR,
        )
        self.assertEqual(outcome["status"], "closed")
        self.assertEqual(outcome["fill_price"], 100)
        self.assertEqual(outcome["exit_price"], 105)

    def test_market_already_through_stop_is_not_scored(self) -> None:
        outcome = resolve(
            "long", "market", None, 90, 120, T0, T0 + timedelta(hours=8),
            [bar(0, 80, 82, 78, 81)], T0 + timedelta(hours=1), ATR,
        )
        self.assertEqual(outcome["status"], "invalid_fill")

    def test_fees_and_funding_reduce_long_r(self) -> None:
        scored = score_exit("long", 100, 90, 110, 10, 0.0001)
        self.assertAlmostEqual(scored["r_price"], 1.0)
        self.assertAlmostEqual(scored["r_net"], (10 - 0.21 - 0.01) / 10)
        self.assertIsNone(score_exit("long", 100, 90, 110, 10, None)["r_net"])

    def test_short_stop(self) -> None:
        outcome = resolve(
            "short", "limit", 100, 110, 88, T0, T0 + timedelta(hours=8),
            [bar(0, 98, 101, 95, 99), bar(30, 99, 111, 97, 108)],
            T0 + timedelta(hours=2), ATR,
        )
        self.assertEqual(outcome["status"], "stopped")
        self.assertEqual(outcome["fill_price"], 100)
        self.assertEqual(outcome["exit_price"], 110)


if __name__ == "__main__":
    unittest.main()
