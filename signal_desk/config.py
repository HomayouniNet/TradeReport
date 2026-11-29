"""Desk constants. Bump PROMPT_VERSION when the prompt or a validity gate changes."""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent

PROMPT_VERSION = "1"
SCORE_VERSION = "1"

# A signal issued later than this is refused. The tracker clock starts at
# generation time, so a late call is not the same experiment as the session call.
STALE_HOURS = 36

# Rank nothing until this many closed trades exist for that model, symbol, and market.
MIN_CLOSED_FOR_RANK = 30

# Recorded on perpetual rows. R is price R and is not multiplied by this.
PERP_LEVERAGE = 3

# Taker fee per side, in basis points. Round trip is twice this.
FEE_BPS_PER_SIDE = {
    "spot": 10.0,
    "perp": 5.0,
    "futures": 2.0,
}

# Validity gates, in ATR units of the snapshot. The prompt states the same numbers.
ENTRY_MAX_ATR = 1.5
STOP_MIN_ATR = 0.4
STOP_MAX_ATR = 2.5
TP_MIN_ATR = 0.4
TP_MAX_ATR = 4.0
HORIZON_MIN_HOURS = 8
HORIZON_MAX_HOURS = 72

# Fill-to-stop smaller than this is not a usable risk unit.
MIN_RISK_ATR = 0.05

BAR_MINUTES = 30

MARKETS = {
    "BTC-USD": ("spot", "perp"),
    "XRP-USD": ("spot", "perp"),
    "GC=F": ("futures",),
}

# (venue, venue symbol). GC=F is the front continuous contract.
PRICE_FEED = {
    ("BTC-USD", "spot"): ("binance-spot", "BTCUSDT"),
    ("BTC-USD", "perp"): ("binance-perp", "BTCUSDT"),
    ("XRP-USD", "spot"): ("binance-spot", "XRPUSDT"),
    ("XRP-USD", "perp"): ("binance-perp", "XRPUSDT"),
    ("GC=F", "futures"): ("yahoo", "GC=F"),
}

PACKET_FIELDS = (
    "close",
    "open",
    "high",
    "low",
    "close_10_ema",
    "close_50_sma",
    "close_200_sma",
    "rsi",
    "macd",
    "macd_signal",
    "macd_histogram",
    "atr",
    "boll_mid",
    "boll_ub",
    "boll_lb",
)


def db_path() -> Path:
    override = os.environ.get("SIGNAL_DB", "").strip()
    if override:
        return Path(override)
    return PACKAGE_DIR / "data" / "desk.db"


def model_ids() -> list[str]:
    raw = os.environ.get("SIGNAL_MODELS", "")
    return [part.strip() for part in raw.split(",") if part.strip()]


def load_env() -> None:
    """Fill unset variables from the server env file and an optional local file.

    Existing process environment wins. Values are never printed.
    """
    candidates = [
        Path.home() / ".config" / "trade-reports.env",
        REPO_ROOT / "signal_desk.env",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if key and key not in os.environ:
                os.environ[key] = value
