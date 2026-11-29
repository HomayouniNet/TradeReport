"""Text summary. A model is unranked until it has enough closed trades."""

from __future__ import annotations

from collections import defaultdict

from signal_desk.config import MIN_CLOSED_FOR_RANK, db_path, load_env
from signal_desk.store import Store

_CLOSED = {"target", "stopped", "closed"}
_IGNORED = {"flat", "rejected", "expired", "invalid_fill", "pending", "open"}


def run() -> int:
    load_env()
    store = Store(db_path())
    try:
        rows = store.all_signals()
    finally:
        store.close()
    if not rows:
        print("signal_desk: no signals")
        return 0
    groups: dict[tuple, list] = defaultdict(list)
    for row in rows:
        groups[(row["model"], row["symbol"], row["market"])].append(row)

    print(
        f"{'model':<28} {'symbol':<10} {'market':<8} {'closed':>6} "
        f"{'mean_R':>8} {'flat':>5} {'reject':>6} {'expired':>7} {'open':>5} rank"
    )
    ranked = []
    for key, items in sorted(groups.items()):
        model, symbol, market = key
        closed = [item for item in items if item["status"] in _CLOSED and item["r_net"] is not None]
        unscored = [item for item in items if item["status"] in _CLOSED and item["r_net"] is None]
        mean = sum(item["r_net"] for item in closed) / len(closed) if closed else None
        counts = {name: sum(1 for item in items if item["status"] == name) for name in _IGNORED}
        ready = len(closed) >= MIN_CLOSED_FOR_RANK
        mean_text = "-" if mean is None else f"{mean:.3f}"
        label = "ranked" if ready else "unranked"
        if unscored:
            label += f" unscored={len(unscored)}"
        print(
            f"{model:<28} {symbol:<10} {market:<8} {len(closed):>6} "
            f"{mean_text:>8} {counts['flat']:>5} {counts['rejected']:>6} "
            f"{counts['expired']:>7} {counts['open'] + counts['pending']:>5} {label}"
        )
        if ready and mean is not None:
            ranked.append((mean, model, symbol, market, len(closed)))
    if not ranked:
        print(f"signal_desk: no row has {MIN_CLOSED_FOR_RANK} closed trades yet")
    return 0
