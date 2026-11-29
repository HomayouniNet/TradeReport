"""Reject model output that is not a comparable trade or an explicit abstention."""

from __future__ import annotations

from signal_desk.config import (
    ENTRY_MAX_ATR,
    HORIZON_MAX_HOURS,
    HORIZON_MIN_HOURS,
    STOP_MAX_ATR,
    STOP_MIN_ATR,
    TP_MAX_ATR,
    TP_MIN_ATR,
)


def _num(value) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def validate(raw: dict, snapshot_close: float, atr: float) -> tuple[dict | None, str | None]:
    """Return (clean, None) or (None, reason)."""
    if not isinstance(raw, dict):
        return None, "response is not an object"
    action = str(raw.get("action", "")).strip().lower()
    if action not in {"long", "short", "flat"}:
        return None, "action must be long, short, or flat"

    if action == "flat":
        prices = (raw.get("entry"), raw.get("stop"), raw.get("take_profit"), raw.get("horizon_hours"))
        entry_type = raw.get("entry_type")
        if any(item not in (None, "", "null") for item in prices):
            return None, "flat must leave prices and horizon null"
        if entry_type not in (None, "", "null"):
            return None, "flat must leave entry_type null"
        return {
            "action": "flat",
            "entry_type": None,
            "entry": None,
            "stop": None,
            "take_profit": None,
            "horizon_hours": None,
        }, None

    entry_type = str(raw.get("entry_type", "")).strip().lower()
    if entry_type not in {"limit", "market"}:
        return None, "entry_type must be limit or market"

    entry = _num(raw.get("entry"))
    stop = _num(raw.get("stop"))
    take_profit = _num(raw.get("take_profit"))
    horizon = raw.get("horizon_hours")
    try:
        horizon_i = int(horizon)
    except (TypeError, ValueError):
        return None, "horizon_hours must be an integer"
    if horizon_i != horizon and not (isinstance(horizon, float) and horizon_i == horizon):
        # allow 24.0 but not 24.5
        if isinstance(horizon, float) and not horizon.is_integer():
            return None, "horizon_hours must be an integer"
    if not HORIZON_MIN_HOURS <= horizon_i <= HORIZON_MAX_HOURS:
        return None, f"horizon_hours must be {HORIZON_MIN_HOURS}..{HORIZON_MAX_HOURS}"

    if entry_type == "market":
        if entry is not None:
            return None, "market entry must be null; the next bar open is the fill"
        reference = snapshot_close
    else:
        if entry is None or entry <= 0:
            return None, "limit entry must be a positive price"
        reference = entry
        if abs(entry - snapshot_close) > ENTRY_MAX_ATR * atr:
            return None, f"limit entry is more than {ENTRY_MAX_ATR} ATR from the close"

    if stop is None or take_profit is None or stop <= 0 or take_profit <= 0:
        return None, "stop and take_profit must be positive prices"

    if action == "long" and not (stop < reference < take_profit):
        return None, "long requires stop < reference < take_profit"
    if action == "short" and not (take_profit < reference < stop):
        return None, "short requires take_profit < reference < stop"

    stop_distance = abs(reference - stop) / atr
    tp_distance = abs(take_profit - reference) / atr
    if not STOP_MIN_ATR <= stop_distance <= STOP_MAX_ATR:
        return None, f"stop distance must be {STOP_MIN_ATR}..{STOP_MAX_ATR} ATR"
    if not TP_MIN_ATR <= tp_distance <= TP_MAX_ATR:
        return None, f"take-profit distance must be {TP_MIN_ATR}..{TP_MAX_ATR} ATR"

    return {
        "action": action,
        "entry_type": entry_type,
        "entry": None if entry_type == "market" else entry,
        "stop": stop,
        "take_profit": take_profit,
        "horizon_hours": horizon_i,
    }, None
