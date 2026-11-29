from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from signal_desk.extract import ExtractError, extract_path

ROOT = Path(__file__).resolve().parents[2]

# close, ema10, sma50, sma200, atr. None means the report does not state it.
EXPECTED = {
    ("BTC-USD", "2026-11-22"): (60784.79, 63674.72, 76656.38, 72324.19, 2944.47),
    ("BTC-USD", "2026-11-23"): (61380.27, 63313.65, 76161.92, 72232.93, 3025.85),
    ("BTC-USD", "2026-11-24"): (59946.24, 62676.21, 75641.73, 72130.88, 2991.82),
    ("BTC-USD", "2026-11-25"): (60158.36, 62188.89, 75129.77, 72027.36, 3007.11),
    ("BTC-USD", "2026-11-26"): (60384.36, 61893.50, 74676.34, 71919.69, 2873.75),
    ("BTC-USD", "2026-11-27"): (59730.65, 61516.67, 74239.63, 71810.25, 2931.59),
    ("XRP-USD", "2026-11-25"): (0.9343, 0.952149, 1.18976, 1.23175, 0.0571227),
    ("XRP-USD", "2026-11-26"): (0.9424, 0.95077, 1.18024, 1.22911, 0.05507),
    ("XRP-USD", "2026-11-27"): (0.9454, 0.94987, 1.17157, 1.22646, 0.05466),
    ("GC=F", "2026-11-22"): (3515.40, 3805.41, 4110.86, 4444.68, 101.15),
    ("GC=F", "2026-11-23"): (3635.30, 3774.48, 4096.53, None, 102.92),
    ("GC=F", "2026-11-24"): (3555.10, 3736.99, 4081.30, 4430.42, 105.78),
    ("GC=F", "2026-11-25"): (3599.30, 3712.97, 4065.67, 4423.29, 104.65),
    ("GC=F", "2026-11-26"): (3593.50, 3681.80, 4048.28, 4415.45, 111.26),
    ("GC=F", "2026-11-27"): (3668.50, 3695.44, 4049.78, 4415.82, 116.83),
}


def _close_enough(got: float, want: float) -> bool:
    tol = 0.02 if abs(want) >= 50 else 1e-4
    return abs(got - want) <= tol


class ExtractTests(unittest.TestCase):
    def test_every_shipped_report(self) -> None:
        for (symbol, report_date), expected in EXPECTED.items():
            path = ROOT / symbol / report_date / "reports" / "market_report.md"
            packet = extract_path(path, symbol, date.fromisoformat(report_date))
            close, ema, sma50, sma200, atr = expected
            self.assertTrue(_close_enough(packet["close"], close), packet)
            self.assertTrue(_close_enough(packet["close_10_ema"], ema), packet)
            self.assertTrue(_close_enough(packet["close_50_sma"], sma50), packet)
            if sma200 is None:
                self.assertIsNone(packet["close_200_sma"], packet)
            else:
                self.assertTrue(_close_enough(packet["close_200_sma"], sma200), packet)
            self.assertTrue(_close_enough(packet["atr"], atr), packet)

    def test_xrp_ohlc_and_refuses_a_hollow_file(self) -> None:
        path = ROOT / "XRP-USD" / "2026-11-27" / "reports" / "market_report.md"
        packet = extract_path(path, "XRP-USD", date(2026, 11, 27))
        self.assertTrue(_close_enough(packet["open"], 0.942926))
        self.assertTrue(_close_enough(packet["high"], 0.983527))
        self.assertTrue(_close_enough(packet["low"], 0.935094))
        with self.assertRaises(ExtractError):
            from signal_desk.extract import extract_text

            extract_text("no numbers here", "BTC-USD", date(2026, 11, 27))

    def test_optional_levels_that_are_phrased_differently(self) -> None:
        cases = [
            ("BTC-USD", "2026-11-24", "rsi", 25.18),
            ("BTC-USD", "2026-11-23", "macd_signal", -4265.04),
            ("BTC-USD", "2026-11-26", "macd_signal", -4461.03),
            ("XRP-USD", "2026-11-26", "macd", -0.07706),
            ("XRP-USD", "2026-11-26", "boll_ub", 1.13193),
            ("XRP-USD", "2026-11-26", "boll_lb", 0.847343),
            ("GC=F", "2026-11-26", "boll_ub", 4239.39),
            ("GC=F", "2026-11-26", "boll_lb", 3459.58),
            ("GC=F", "2026-11-22", "macd", -120.96),
            ("GC=F", "2026-11-22", "macd_signal", -82.49),
            ("GC=F", "2026-11-25", "macd_histogram", -31.5902),
        ]
        for symbol, report_date, field, want in cases:
            path = ROOT / symbol / report_date / "reports" / "market_report.md"
            packet = extract_path(path, symbol, date.fromisoformat(report_date))
            self.assertIsNotNone(packet[field], (symbol, report_date, field, packet))
            self.assertTrue(_close_enough(packet[field], want), (symbol, report_date, field, packet[field]))


if __name__ == "__main__":
    unittest.main()
