"""Pull a numeric snapshot out of market_report.md.

The prose is not sent to models. A missing close, ATR, or 10-day EMA is an
extraction failure: the desk does not call a model for that file.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from signal_desk.config import PACKET_FIELDS

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
N = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"


class ExtractError(ValueError):
    pass


def normalize(text: str) -> str:
    text = text.translate(_PERSIAN_DIGITS)
    text = text.replace("٫", ".").replace("٬", ",")
    text = text.replace("−", "-").replace("–", "-").replace("—", "-")
    text = text.replace("**", "").replace("`", "")
    text = text.replace("\u200c", "").replace("\u200f", "").replace("\u200e", "")
    return text


def parse_num(raw: str) -> float:
    return float(raw.replace("$", "").replace(",", "").replace(" ", ""))


def _search(pattern: str, text: str) -> float | None:
    match = re.search(pattern.replace("{N}", N), text, flags=re.IGNORECASE)
    if not match:
        return None
    return parse_num(match.group(1))


def _search_all(patterns: list[str], text: str) -> float | None:
    for pattern in patterns:
        value = _search(pattern, text)
        if value is not None:
            return value
    return None


def _ohlc(text: str) -> dict[str, float | None]:
    patterns = [
        r"open(?:ed at)?\s+\$?\s*({N})\s*,\s*(?:high|reached)\s+\$?\s*({N})\s*,\s*(?:low|fell to)\s+\$?\s*({N})\s*,?\s*(?:and\s+)?clos(?:e|ed at)\s+\$?\s*({N})",
        r"Open:\s*\$?\s*({N}).{0,80}?High:\s*\$?\s*({N}).{0,80}?Low:\s*\$?\s*({N}).{0,80}?Close:\s*\$?\s*({N})",
        r"بازشدن در\s+({N})\s*،\s*سقف\s+({N})\s+و کف\s+({N})\s*،\s*روی\s+({N})",
    ]
    for pattern in patterns:
        match = re.search(pattern.replace("{N}", N), text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return {
                "open": parse_num(match.group(1)),
                "high": parse_num(match.group(2)),
                "low": parse_num(match.group(3)),
                "close": parse_num(match.group(4)),
            }
    return {"open": None, "high": None, "low": None, "close": None}


def _close(text: str, ohlc_close: float | None) -> float | None:
    verified = _search_all(
        [
            r"latest verified close (?:was|is)\s+\$?\s*({N})",
            r"latest verified daily close is\s+\$?\s*({N})",
            r"verified daily close is\s+\$?\s*({N})",
            r"verified close (?:of|is)\s+\$?\s*({N})",
            r"verified \d{4}-\d{2}-\d{2} close is\s+\$?\s*({N})",
            r"verified \d{1,2} [A-Za-z]+ close is\s+\$?\s*({N})",
            r"verified snapshot reports(?:\s+a)?(?:\s+[A-Za-z0-9=.-]+){0,3}\s+close of\s+\$?\s*({N})",
            r"uses the verified value of\s+\$?\s*({N})",
            r"verified snapshot reports\s+\$?\s*({N})",
            r"latest close is\s+\$?\s*({N})",
            r"closed at\s+\$?\s*({N})\s+in the verified snapshot",
        ],
        text,
    )
    if verified is not None:
        return verified
    if ohlc_close is not None:
        return ohlc_close
    return _search(r"closed at\s+\$?\s*({N})", text[:2500])


def _average(text: str, period: str, kind: str) -> float | None:
    english = (
        rf"\b{period}(?:-day)?\s+{kind}(?:\s*(?:at|of|is))?\s*[:\(]?\s*\$?\s*({N})"
    )
    value = _search(english, text)
    if value is not None:
        return value
    persian = {
        ("10", "EMA"): r"ده\s*روزه[^\d]{0,6}({N})",
        ("50", "SMA"): r"پنجاه\s*روزه[^\d]{0,6}({N})",
        ("200", "SMA"): r"دویست\s*روزه[^\d]{0,6}({N})",
    }
    pattern = persian.get((period, kind))
    if pattern is None:
        return None
    return _search(pattern, text)


def _atr(text: str) -> float | None:
    return _search_all(
        [
            r"verified ATR is\s+\$?\s*({N})",
            r"ATR\s*(?:is|was|:)\s+\$?\s*({N})",
            r"ATR\s*:\s*مقدار\s*({N})",
            r"ATR حدود\s*({N})",
            r"({N})\s+ATR\b",
        ],
        text,
    )


def _rsi(text: str) -> float | None:
    return _search_all(
        [
            r"RSI\s*(?:of|is|was)\s+\$?\s*({N})",
            r"RSI:\s*At\s+\$?\s*({N})",
            r"RSI:\s*\$?\s*({N})",
            r"RSI\s*:\s*مقدار\s*({N})",
        ],
        text,
    )


def _macd(text: str) -> tuple[float | None, float | None, float | None]:
    line = _search_all(
        [
            r"MACD(?:\s+line)?\s*(?:remains\s+)?negative at\s+\$?\s*({N})",
            r"MACD(?:\s+line)?\s*(?:is|was|:)\s+\$?\s*({N})",
            r"MACD\s+برابر\s+\$?\s*({N})",
        ],
        text,
    )
    signal = _search_all(
        [
            r"MACD signal(?:\s+line)?\s*(?:is|was|:)\s+\(?\s*\$?\s*({N})",
            r"signal(?:\s+line)?\s*(?:is|was|at|:)\s+\(?\s*\$?\s*({N})",
            r"signal(?:\s+line)?\s+\(\s*\$?\s*({N})",
            r"({N})\s+signal line",
            r"خط سیگنال\s+\$?\s*({N})",
        ],
        text,
    )
    histogram = _search_all(
        [
            r"histogram\s*(?:is|was|of|at|:)?\s+\$?\s*({N})",
            r"هیستوگرام نیز\s+\$?\s*({N})",
        ],
        text,
    )
    return line, signal, histogram


def _bands(text: str) -> tuple[float | None, float | None, float | None]:
    lower = _search_all(
        [
            r"({N})\s+for the lower band",
            r"lower band(?:\s+is|\s+of|\s+at|:)?\s+\$?\s*({N})",
            r"باند پایین\s*({N})",
        ],
        text,
    )
    middle = _search_all(
        [
            r"({N})\s+for the middle band",
            r"(?:Bollinger )?middle(?:\s+band|\s+line)?(?:\s+is|\s+at|:)?\s+\$?\s*({N})",
        ],
        text,
    )
    upper = _search_all(
        [
            r"({N})\s+for the upper band",
            r"upper band(?:\s+is|\s+of|\s+at|:)?\s+\$?\s*({N})",
            r"باند بالا\s*({N})",
        ],
        text,
    )
    triple = re.search(
        rf"middle\s+\$?\s*({N})\s*,\s*upper\s+\$?\s*({N})\s*,\s*(?:and\s+)?lower\s+\$?\s*({N})",
        text,
        flags=re.IGNORECASE,
    )
    if triple:
        if middle is None:
            middle = parse_num(triple.group(1))
        if upper is None:
            upper = parse_num(triple.group(2))
        if lower is None:
            lower = parse_num(triple.group(3))
    named = re.search(
        rf"middle,\s*upper,\s*and lower values are\s+\$?\s*({N})\s*,\s*\$?\s*({N})\s*,\s*and\s+\$?\s*({N})",
        text,
        flags=re.IGNORECASE,
    )
    if named:
        if middle is None:
            middle = parse_num(named.group(1))
        if upper is None:
            upper = parse_num(named.group(2))
        if lower is None:
            lower = parse_num(named.group(3))
    span = re.search(
        rf"Bollinger bands?\s+\$?\s*({N})\s*-\s*\$?\s*({N})",
        text,
        flags=re.IGNORECASE,
    )
    if span:
        left = parse_num(span.group(1))
        right = parse_num(span.group(2))
        low, high = (left, right) if left < right else (right, left)
        if lower is None:
            lower = low
        if upper is None:
            upper = high
    return middle, upper, lower


def extract_text(text: str, symbol: str, report_date: date) -> dict:
    plain = normalize(text)
    ohlc = _ohlc(plain)
    close = _close(plain, ohlc["close"])
    macd, macd_signal, macd_histogram = _macd(plain)
    boll_mid, boll_ub, boll_lb = _bands(plain)
    packet = {
        "symbol": symbol,
        "report_date": report_date.isoformat(),
        "close": close,
        "open": ohlc["open"],
        "high": ohlc["high"],
        "low": ohlc["low"],
        "close_10_ema": _average(plain, "10", "EMA"),
        "close_50_sma": _average(plain, "50", "SMA"),
        "close_200_sma": _average(plain, "200", "SMA"),
        "rsi": _rsi(plain),
        "macd": macd,
        "macd_signal": macd_signal,
        "macd_histogram": macd_histogram,
        "atr": _atr(plain),
        "boll_mid": boll_mid,
        "boll_ub": boll_ub,
        "boll_lb": boll_lb,
    }
    missing = [
        field
        for field in ("close", "atr", "close_10_ema")
        if packet[field] is None
    ]
    if missing:
        raise ExtractError(f"missing {', '.join(missing)}")
    close_v = float(packet["close"])
    atr_v = float(packet["atr"])
    ratio = atr_v / close_v if close_v else 0.0
    if close_v <= 0 or atr_v <= 0 or not 0.002 <= ratio <= 0.25:
        raise ExtractError(f"close/atr failed the sanity check ({close_v}, {atr_v})")
    return packet


def extract_path(path: Path, symbol: str, report_date: date) -> dict:
    return extract_text(path.read_text(encoding="utf-8"), symbol, report_date)


def prompt_packet(packet: dict) -> dict:
    """Fields the model sees. Null means the report did not state that number."""
    out = {"symbol": packet["symbol"], "report_date": packet["report_date"]}
    for field in PACKET_FIELDS:
        out[field] = packet.get(field)
    return out
