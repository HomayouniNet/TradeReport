"""Walk 30-minute bars after the signal. The model does not grade itself.

Rules:
- Only bars that have fully closed are used.
- A limit fills at its price. Favourable gap improvement is not credited.
- A market order fills at the open of the first closed bar at or after the signal.
- If stop and take-profit are both inside one bar, the stop wins.
- A gap through the stop, after a fill that was still on the valid side of the stop,
  exits at the open when that open is beyond the stop.
- A fill that is already through the stop is invalid_fill and is not scored.
- A gap through the take-profit on entry is capped at the take-profit.
- An unfilled signal at the deadline is expired and is not a win or a loss.
- R uses the fill-to-stop distance. Fees are charged on the way in and out.
- Positive funding is paid by longs and received by shorts. A missing funding
  print leaves r_net empty; it is not treated as zero.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from signal_desk.config import BAR_MINUTES, MIN_RISK_ATR

UTC = timezone.utc


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def bar_is_closed(bar: dict, now: datetime) -> bool:
    opened = _aware(bar["open_time"])
    return opened + timedelta(minutes=BAR_MINUTES) <= _aware(now)


def _risk_ok(fill: float, stop: float, atr: float, action: str) -> bool:
    if action == "long" and not stop < fill:
        return False
    if action == "short" and not fill < stop:
        return False
    return abs(fill - stop) >= MIN_RISK_ATR * atr


def resolve(
    action: str,
    entry_type: str,
    entry: float | None,
    stop: float,
    take_profit: float,
    signaled_at: datetime,
    deadline: datetime,
    bars: list[dict],
    now: datetime,
    atr: float,
) -> dict:
    """Return status and prices. R is applied by score_exit after funding is known."""
    signaled_at = _aware(signaled_at)
    deadline = _aware(deadline)
    now = _aware(now)
    pre_deadline = [
        bar
        for bar in bars
        if signaled_at <= _aware(bar["open_time"]) < deadline
    ]
    pre_deadline.sort(key=lambda bar: _aware(bar["open_time"]))
    closed = [bar for bar in pre_deadline if bar_is_closed(bar, now)]
    waiting_for_bar = len(closed) < len(pre_deadline)

    base = {
        "status": "pending",
        "fill_price": None,
        "fill_at": None,
        "exit_price": None,
        "exit_at": None,
    }
    if not closed:
        if now >= deadline and not waiting_for_bar:
            base["status"] = "expired"
        return base

    fill_index = None
    fill_price = None
    if entry_type == "market":
        fill_index = 0
        fill_price = float(closed[0]["open"])
    else:
        assert entry is not None
        for index, bar in enumerate(closed):
            if action == "long" and float(bar["low"]) <= entry:
                fill_index = index
                fill_price = entry
                break
            if action == "short" and float(bar["high"]) >= entry:
                fill_index = index
                fill_price = entry
                break
        if fill_index is None:
            if now >= deadline and not waiting_for_bar:
                base["status"] = "expired"
            return base

    assert fill_price is not None and fill_index is not None
    if not _risk_ok(fill_price, stop, atr, action):
        base["status"] = "invalid_fill"
        base["fill_price"] = fill_price
        base["fill_at"] = _aware(closed[fill_index]["open_time"])
        return base

    fill_at = _aware(closed[fill_index]["open_time"])
    outcome = _walk_from_fill(action, fill_price, stop, take_profit, closed[fill_index:])
    if outcome is not None:
        outcome["fill_price"] = fill_price
        outcome["fill_at"] = fill_at
        return outcome

    if now >= deadline:
        last = None
        for bar in closed[fill_index:]:
            if _aware(bar["open_time"]) < deadline:
                last = bar
        if last is None:
            return {
                "status": "open",
                "fill_price": fill_price,
                "fill_at": fill_at,
                "exit_price": None,
                "exit_at": None,
            }
        return {
            "status": "closed",
            "fill_price": fill_price,
            "fill_at": fill_at,
            "exit_price": float(last["close"]),
            "exit_at": _aware(last["open_time"]) + timedelta(minutes=BAR_MINUTES),
        }
    return {
        "status": "open",
        "fill_price": fill_price,
        "fill_at": fill_at,
        "exit_price": None,
        "exit_at": None,
    }


def _walk_from_fill(action: str, fill: float, stop: float, take_profit: float, bars: list[dict]) -> dict | None:
    first = bars[0]
    opened = float(first["open"])
    opened_at = _aware(first["open_time"])
    # The fill bar's open can gap through a level before the bar's range is managed.
    if action == "long" and opened <= stop:
        return {"status": "stopped", "exit_price": opened, "exit_at": opened_at}
    if action == "short" and opened >= stop:
        return {"status": "stopped", "exit_price": opened, "exit_at": opened_at}
    if action == "long" and opened >= take_profit:
        return {"status": "target", "exit_price": take_profit, "exit_at": opened_at}
    if action == "short" and opened <= take_profit:
        return {"status": "target", "exit_price": take_profit, "exit_at": opened_at}

    for bar in bars:
        high = float(bar["high"])
        low = float(bar["low"])
        opened_at = _aware(bar["open_time"])
        stop_hit = low <= stop if action == "long" else high >= stop
        target_hit = high >= take_profit if action == "long" else low <= take_profit
        if stop_hit:
            bar_open = float(bar["open"])
            if action == "long" and bar_open <= stop:
                exit_price = bar_open
            elif action == "short" and bar_open >= stop:
                exit_price = bar_open
            else:
                exit_price = stop
            return {"status": "stopped", "exit_price": exit_price, "exit_at": opened_at}
        if target_hit:
            return {"status": "target", "exit_price": take_profit, "exit_at": opened_at}
    return None


def score_exit(
    action: str,
    fill: float,
    stop: float,
    exit_price: float,
    fee_bps_per_side: float,
    funding_rate_sum: float | None,
) -> dict:
    risk = abs(fill - stop)
    raw = (exit_price - fill) if action == "long" else (fill - exit_price)
    fee_price = (fill + exit_price) * (fee_bps_per_side / 10_000.0)
    funding_price = None
    if funding_rate_sum is not None:
        sign = 1.0 if action == "long" else -1.0
        funding_price = sign * funding_rate_sum * fill
    r_price = raw / risk
    fee_r = fee_price / risk
    if funding_price is None:
        return {
            "r_price": r_price,
            "r_net": None,
            "fee_r": fee_r,
            "funding_r": None,
        }
    funding_r = funding_price / risk
    return {
        "r_price": r_price,
        "r_net": (raw - fee_price - funding_price) / risk,
        "fee_r": fee_r,
        "funding_r": funding_r,
    }
