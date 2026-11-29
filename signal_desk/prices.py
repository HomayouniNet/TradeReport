"""Public price reads. No key. A failed read must not change a signal."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen

UTC = timezone.utc
_TIMEOUT = 30
_UA = "signal-desk/1"


class PriceError(RuntimeError):
    pass


def _get(url: str) -> dict | list:
    request = Request(url, headers={"User-Agent": _UA, "Accept": "application/json"})
    try:
        with urlopen(request, timeout=_TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise PriceError(str(exc)) from exc


def _ms(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return int(value.timestamp() * 1000)


def _bar(open_ms: int, open_: str, high: str, low: str, close: str) -> dict:
    return {
        "open_time": datetime.fromtimestamp(open_ms / 1000, tz=UTC),
        "open": float(open_),
        "high": float(high),
        "low": float(low),
        "close": float(close),
    }


def binance_klines(venue: str, symbol: str, start: datetime) -> list[dict]:
    host = "https://api.binance.com" if venue == "binance-spot" else "https://fapi.binance.com"
    path = "/api/v3/klines" if venue == "binance-spot" else "/fapi/v1/klines"
    url = f"{host}{path}?symbol={symbol}&interval=30m&startTime={_ms(start)}&limit=1000"
    payload = _get(url)
    if not isinstance(payload, list):
        raise PriceError("unexpected kline payload")
    return [_bar(row[0], row[1], row[2], row[3], row[4]) for row in payload]


def binance_funding(symbol: str, start: datetime, end: datetime) -> float:
    url = (
        "https://fapi.binance.com/fapi/v1/fundingRate"
        f"?symbol={symbol}&startTime={_ms(start)}&endTime={_ms(end)}&limit=1000"
    )
    payload = _get(url)
    if not isinstance(payload, list):
        raise PriceError("unexpected funding payload")
    total = 0.0
    for row in payload:
        total += float(row["fundingRate"])
    return total


def yahoo_klines(symbol: str, start: datetime, end: datetime) -> list[dict]:
    start_s = int(start.timestamp())
    end_s = int(end.timestamp()) + 60
    quoted = symbol.replace("=", "%3D")
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{quoted}?interval=30m&period1={start_s}&period2={end_s}"
    )
    payload = _get(url)
    result = payload["chart"]["result"]
    if not result:
        raise PriceError("yahoo returned no chart")
    block = result[0]
    stamps = block.get("timestamp") or []
    quote = block["indicators"]["quote"][0]
    bars = []
    for index, stamp in enumerate(stamps):
        values = (
            quote["open"][index],
            quote["high"][index],
            quote["low"][index],
            quote["close"][index],
        )
        if any(item is None for item in values):
            continue
        bars.append(
            {
                "open_time": datetime.fromtimestamp(stamp, tz=UTC),
                "open": float(values[0]),
                "high": float(values[1]),
                "low": float(values[2]),
                "close": float(values[3]),
            }
        )
    return bars


def fetch_bars(venue: str, symbol: str, start: datetime, end: datetime) -> list[dict]:
    if venue in {"binance-spot", "binance-perp"}:
        return binance_klines(venue, symbol, start)
    if venue == "yahoo":
        return yahoo_klines(symbol, start, end)
    raise PriceError(f"unknown venue {venue}")
