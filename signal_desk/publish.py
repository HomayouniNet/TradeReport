"""Paper notices. Telegram is optional. The ledger is the source of truth."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen

from signal_desk.config import PACKAGE_DIR

_MARKET_FA = {"spot": "اسپات", "perp": "پرپچوال", "futures": "فیوچرز"}
_ACTION_FA = {"long": "خرید", "short": "فروش", "flat": "بدون معامله"}


def _outbox(record: dict) -> None:
    path = PACKAGE_DIR / "data" / "outbox.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _telegram(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = json.dumps({"chat_id": chat, "text": text}).encode("utf-8")
    request = Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=30):
            return
    except (URLError, TimeoutError) as exc:
        print(f"signal_desk: telegram failed: {exc}")


def _fmt(value) -> str:
    if value is None:
        return "-"
    return f"{value:g}"


def announce_signal(row: dict) -> None:
    if row["status"] in {"rejected", "invalid_fill"}:
        return
    market = _MARKET_FA.get(row["market"], row["market"])
    action = _ACTION_FA.get(row["action"], row["action"])
    lines = [
        "کاغذی، نه سفارش",
        f"{row['symbol']} {market}",
        f"مدل: {row['model']}",
        f"گزارش: {row['report_date']}",
        f"اقدام: {action}",
    ]
    if row["action"] != "flat":
        lines.append(f"نوع ورود: {row['entry_type']}")
        lines.append(f"ورود: {_fmt(row['entry'])}")
        lines.append(f"حد ضرر: {_fmt(row['stop'])}")
        lines.append(f"هدف: {_fmt(row['take_profit'])}")
        lines.append(f"افق: {row['horizon_hours']} ساعت")
        if row["market"] == "perp":
            lines.append(f"اهرم ثبت‌شده: {row['leverage']:g} (در امتیاز ضرب نمی‌شود)")
    text = "\n".join(lines)
    _outbox({"kind": "signal", "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "text": text})
    _telegram(text)


def announce_transition(row: dict, status: str, r_net) -> None:
    market = _MARKET_FA.get(row["market"], row["market"])
    lines = [
        "کاغذی، نه سفارش",
        f"{row['symbol']} {market}",
        f"مدل: {row['model']}",
        f"وضعیت: {status}",
    ]
    if r_net is not None:
        lines.append(f"R خالص: {r_net:.3f}")
    text = "\n".join(lines)
    _outbox(
        {
            "kind": "transition",
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "text": text,
        }
    )
    _telegram(text)
