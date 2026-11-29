from __future__ import annotations

import unittest

from signal_desk.validate import validate

CLOSE = 100.0
ATR = 10.0


def trade(**overrides):
    raw = {
        "action": "long",
        "entry_type": "limit",
        "entry": 98,
        "stop": 90,
        "take_profit": 112,
        "horizon_hours": 24,
    }
    raw.update(overrides)
    return raw


class ValidateTests(unittest.TestCase):
    def test_accepts_a_comparable_long(self) -> None:
        clean, reason = validate(trade(), CLOSE, ATR)
        self.assertIsNone(reason)
        self.assertEqual(clean["action"], "long")

    def test_flat_is_empty(self) -> None:
        clean, reason = validate(
            {"action": "flat", "entry_type": None, "entry": None, "stop": None, "take_profit": None, "horizon_hours": None},
            CLOSE,
            ATR,
        )
        self.assertIsNone(reason)
        self.assertEqual(clean["action"], "flat")

    def test_flat_with_a_price_is_rejected(self) -> None:
        _, reason = validate({"action": "flat", "entry": 100}, CLOSE, ATR)
        self.assertIsNotNone(reason)

    def test_entry_far_from_the_close_is_rejected(self) -> None:
        _, reason = validate(trade(entry=130, stop=120, take_profit=150), CLOSE, ATR)
        self.assertIn("ATR", reason or "")

    def test_tiny_stop_is_rejected(self) -> None:
        _, reason = validate(trade(stop=97.5), CLOSE, ATR)
        self.assertIn("stop", reason or "")

    def test_market_uses_the_close_as_reference(self) -> None:
        clean, reason = validate(
            trade(entry_type="market", entry=None, stop=90, take_profit=120),
            CLOSE,
            ATR,
        )
        self.assertIsNone(reason)
        self.assertIsNone(clean["entry"])

    def test_short_geometry(self) -> None:
        clean, reason = validate(
            trade(action="short", entry=102, stop=112, take_profit=90),
            CLOSE,
            ATR,
        )
        self.assertIsNone(reason)
        self.assertEqual(clean["action"], "short")


if __name__ == "__main__":
    unittest.main()
