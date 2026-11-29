"""Mark open paper signals against closed 30-minute bars."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from signal_desk.config import PRICE_FEED, SCORE_VERSION, db_path, load_env
from signal_desk.generate import fee_bps
from signal_desk.prices import PriceError, binance_funding, fetch_bars
from signal_desk.publish import announce_transition
from signal_desk.score import resolve, score_exit
from signal_desk.store import Store, iso, parse_iso

UTC = timezone.utc
_TERMINAL = {"target", "stopped", "expired", "closed", "invalid_fill"}


def run(now: datetime | None = None) -> int:
    load_env()
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    store = Store(db_path())
    failures = 0
    try:
        for row in store.active_signals():
            if row["score_version"] != SCORE_VERSION:
                print(f"signal_desk: skip {row['id']}; score version {row['score_version']}")
                continue
            try:
                _track_one(store, row, now)
            except PriceError as exc:
                failures += 1
                print(f"signal_desk: price failed for {row['id']}: {exc}")
    finally:
        store.close()
    return 1 if failures else 0


def _track_one(store: Store, row, now: datetime) -> None:
    venue, venue_symbol = PRICE_FEED[(row["symbol"], row["market"])]
    signaled_at = parse_iso(row["signaled_at"])
    deadline = parse_iso(row["deadline_at"])
    assert signaled_at is not None and deadline is not None
    bars = fetch_bars(venue, venue_symbol, signaled_at, now)
    packet = json.loads(row["packet_json"])
    outcome = resolve(
        action=row["action"],
        entry_type=row["entry_type"],
        entry=row["entry"],
        stop=row["stop"],
        take_profit=row["take_profit"],
        signaled_at=signaled_at,
        deadline=deadline,
        bars=bars,
        now=now,
        atr=float(packet["atr"]),
    )
    fields = {
        "status": outcome["status"],
        "fill_price": outcome["fill_price"],
        "fill_at": iso(outcome["fill_at"]),
        "exit_price": outcome["exit_price"],
        "exit_at": iso(outcome["exit_at"]),
        "last_checked_at": iso(now),
    }
    funding_note = None
    if outcome["status"] in {"target", "stopped", "closed"} and outcome["fill_price"] is not None:
        funding_sum, funding_note = _funding(row, venue_symbol, outcome)
        scored = score_exit(
            action=row["action"],
            fill=float(outcome["fill_price"]),
            stop=float(row["stop"]),
            exit_price=float(outcome["exit_price"]),
            fee_bps_per_side=fee_bps(row["market"]),
            funding_rate_sum=funding_sum,
        )
        fields.update(scored)
        fields["funding_note"] = funding_note
    note = outcome["status"]
    if funding_note:
        note = f"{note}; {funding_note}"
    store.update_signal(int(row["id"]), fields)
    store.add_check(int(row["id"]), iso(now) or "", outcome["status"], note)
    if outcome["status"] != row["status"] and outcome["status"] in _TERMINAL:
        announce_transition(row, outcome["status"], fields.get("r_net"))
        print(f"signal_desk: {row['id']} {row['symbol']} {row['model']} -> {outcome['status']}")


def _funding(row, venue_symbol: str, outcome: dict) -> tuple[float | None, str | None]:
    if row["market"] != "perp":
        return 0.0, None
    start = outcome["fill_at"]
    end = outcome["exit_at"]
    if start is None or end is None:
        return None, "funding window missing"
    try:
        return binance_funding(venue_symbol, start, end + timedelta(seconds=1)), None
    except PriceError as exc:
        return None, f"funding missing: {exc}"
