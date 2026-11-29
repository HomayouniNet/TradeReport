"""Issue at most one signal per report, market, and model."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from signal_desk.config import (
    FEE_BPS_PER_SIDE,
    MARKETS,
    PERP_LEVERAGE,
    PROMPT_VERSION,
    REPO_ROOT,
    SCORE_VERSION,
    db_path,
    load_env,
    model_ids,
)
from signal_desk.extract import ExtractError, extract_path
from signal_desk.openrouter import OpenRouterError, complete, parse_json_object
from signal_desk.prompt import messages, prompt_hash
from signal_desk.publish import announce_signal
from signal_desk.schedule import block_reason, session_close_utc
from signal_desk.store import Store, iso
from signal_desk.validate import validate

UTC = timezone.utc


def latest_report(root: Path, symbol: str) -> tuple[date, Path] | None:
    folder = root / symbol
    if not folder.is_dir():
        return None
    best: tuple[date, Path] | None = None
    for path in folder.glob("*/reports/market_report.md"):
        try:
            report_date = date.fromisoformat(path.parents[1].name)
        except ValueError:
            continue
        if best is None or report_date > best[0]:
            best = (report_date, path)
    return best


def _symbols(root: Path) -> list[str]:
    listing = root / "symbols.txt"
    if not listing.is_file():
        return list(MARKETS)
    names = []
    for line in listing.read_text(encoding="utf-8").splitlines():
        name = line.split("#", 1)[0].strip()
        if name:
            names.append(name)
    return names


def run(root: Path | None = None, now: datetime | None = None, force: bool = False, only_date: str | None = None) -> int:
    load_env()
    root = root or REPO_ROOT
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    models = model_ids()
    if not models:
        print("signal_desk: SIGNAL_MODELS is empty; nothing was sent")
        return 2
    store = Store(db_path())
    failures = 0
    try:
        for symbol in _symbols(root):
            markets = MARKETS.get(symbol)
            if markets is None:
                print(f"signal_desk: skip {symbol}; no market mapping")
                continue
            found = latest_report(root, symbol)
            if found is None:
                print(f"signal_desk: no market_report.md for {symbol}")
                continue
            report_date, path = found
            if only_date and report_date.isoformat() != only_date:
                print(f"signal_desk: latest {symbol} report is {report_date}, not {only_date}")
                continue
            reason = block_reason(symbol, report_date, now, force=force)
            if reason:
                print(f"signal_desk: skip {symbol} {report_date}: {reason}")
                continue
            try:
                packet = extract_path(path, symbol, report_date)
            except ExtractError as exc:
                print(f"signal_desk: skip {symbol} {report_date}: {exc}")
                continue
            for market in markets:
                for model in models:
                    if store.has_signal(symbol, report_date.isoformat(), market, model, PROMPT_VERSION):
                        continue
                    try:
                        _call(store, packet, symbol, report_date, market, model, now)
                    except OpenRouterError as exc:
                        failures += 1
                        print(f"signal_desk: {symbol} {market} {model}: {exc}")
    finally:
        store.close()
    return 1 if failures else 0


def _call(store: Store, packet: dict, symbol: str, report_date: date, market: str, model: str, now: datetime) -> None:
    payload = messages(packet, market)
    raw = complete(model, payload)
    digest = prompt_hash(packet, market)
    close_at = session_close_utc(symbol, report_date)
    try:
        parsed = parse_json_object(raw)
    except json.JSONDecodeError:
        _store_row(
            store,
            packet,
            symbol,
            report_date,
            market,
            model,
            digest,
            raw,
            None,
            "rejected",
            "response was not JSON",
            now,
            close_at,
        )
        return
    clean, reason = validate(parsed, float(packet["close"]), float(packet["atr"]))
    if clean is None:
        _store_row(
            store,
            packet,
            symbol,
            report_date,
            market,
            model,
            digest,
            raw,
            parsed,
            "rejected",
            reason,
            now,
            close_at,
        )
        print(f"signal_desk: rejected {symbol} {market} {model}: {reason}")
        return
    status = "flat" if clean["action"] == "flat" else "pending"
    row_id = _store_row(
        store,
        packet,
        symbol,
        report_date,
        market,
        model,
        digest,
        raw,
        clean,
        status,
        None,
        now,
        close_at,
        clean,
    )
    print(f"signal_desk: stored {row_id} {symbol} {market} {model} {status}")


def _store_row(
    store: Store,
    packet: dict,
    symbol: str,
    report_date: date,
    market: str,
    model: str,
    digest: str,
    raw: str,
    signal,
    status: str,
    reason: str | None,
    now: datetime,
    close_at: datetime,
    clean: dict | None = None,
) -> int:
    horizon = None if clean is None else clean["horizon_hours"]
    deadline = None if horizon is None else now + timedelta(hours=horizon)
    row = {
        "symbol": symbol,
        "report_date": report_date.isoformat(),
        "market": market,
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "prompt_hash": digest,
        "packet_json": json.dumps(packet, ensure_ascii=False, sort_keys=True),
        "raw_response": raw,
        "signal_json": None if signal is None else json.dumps(signal, ensure_ascii=False, sort_keys=True),
        "status": status,
        "reject_reason": reason,
        "action": None if clean is None else clean["action"],
        "entry_type": None if clean is None else clean["entry_type"],
        "entry": None if clean is None else clean["entry"],
        "stop": None if clean is None else clean["stop"],
        "take_profit": None if clean is None else clean["take_profit"],
        "horizon_hours": horizon,
        "signaled_at": iso(now),
        "session_close_at": iso(close_at),
        "deadline_at": iso(deadline),
        "leverage": PERP_LEVERAGE if market == "perp" else None,
        "score_version": SCORE_VERSION,
    }
    row_id = store.insert_signal(row)
    row["id"] = row_id
    if status in {"pending", "flat"}:
        announce_signal(row)
    return row_id


def fee_bps(market: str) -> float:
    return FEE_BPS_PER_SIDE[market]
