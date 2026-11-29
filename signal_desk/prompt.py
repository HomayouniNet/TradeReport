"""The v1 prompt. Do not edit the wording without bumping PROMPT_VERSION."""

from __future__ import annotations

import hashlib
import json

from signal_desk.config import (
    ENTRY_MAX_ATR,
    HORIZON_MAX_HOURS,
    HORIZON_MIN_HOURS,
    PERP_LEVERAGE,
    PROMPT_VERSION,
    STOP_MAX_ATR,
    STOP_MIN_ATR,
    TP_MAX_ATR,
    TP_MIN_ATR,
)
from signal_desk.extract import prompt_packet

_BLURB = {
    "spot": "Spot. No leverage and no funding. Prices are in the same units as the snapshot.",
    "perp": (
        f"USDT-M perpetual. The desk records {PERP_LEVERAGE}x leverage; you do not choose it. "
        "Stops and targets are prices, not return on equity. Funding is applied later by the desk."
    ),
    "futures": (
        "COMEX gold futures, front continuous contract, USD per troy ounce. "
        "This is not spot gold. No funding."
    ),
}


def messages(packet: dict, market: str) -> list[dict[str, str]]:
    body = {
        "market": market,
        "market_note": _BLURB[market],
        "snapshot": prompt_packet(packet),
        "rules": {
            "flat": "entry_type, entry, stop, take_profit, and horizon_hours are null",
            "long_limit": "stop < entry < take_profit",
            "short_limit": "take_profit < entry < stop",
            "market": "entry_type is market and entry is null. Use close as the reference instead of entry.",
            "entry_limit_atr": ENTRY_MAX_ATR,
            "stop_atr": [STOP_MIN_ATR, STOP_MAX_ATR],
            "take_profit_atr": [TP_MIN_ATR, TP_MAX_ATR],
            "horizon_hours": [HORIZON_MIN_HOURS, HORIZON_MAX_HOURS],
        },
    }
    user = (
        "You are a signal function. Reply with one JSON object and no other text.\n"
        "You may abstain with action \"flat\". Abstaining is valid. Do not invent a trade to look decisive.\n"
        "Use only the snapshot. A null field is unknown; do not assume a value for it.\n"
        "The close is the last completed daily bar, not a live quote.\n"
        "Return exactly these keys: "
        "action (long|short|flat), entry_type (limit|market|null), entry, stop, take_profit, horizon_hours.\n\n"
        + json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    )
    return [
        {
            "role": "system",
            "content": (
                f"prompt_version={PROMPT_VERSION}. "
                "Output one JSON object. No markdown, no prose."
            ),
        },
        {"role": "user", "content": user},
    ]


def prompt_hash(packet: dict, market: str) -> str:
    payload = json.dumps(messages(packet, market), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
