from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from signal_desk.store import Store


class StoreTests(unittest.TestCase):
    def test_unique_signal(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "desk.db")
            row = {
                "symbol": "BTC-USD",
                "report_date": "2026-11-27",
                "market": "spot",
                "model": "example/model",
                "prompt_version": "1",
                "prompt_hash": "abc",
                "packet_json": "{}",
                "status": "flat",
                "signaled_at": "2026-11-28T00:30:00Z",
                "session_close_at": "2026-11-28T00:00:00Z",
                "score_version": "1",
            }
            store.insert_signal(row)
            with self.assertRaises(Exception):
                store.insert_signal(row)
            self.assertTrue(store.has_signal("BTC-USD", "2026-11-27", "spot", "example/model", "1"))
            store.close()


if __name__ == "__main__":
    unittest.main()
