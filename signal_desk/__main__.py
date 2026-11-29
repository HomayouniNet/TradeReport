"""Command line: generate, track, status, extract."""

from __future__ import annotations

import argparse
import json
from datetime import date

from signal_desk.config import REPO_ROOT, load_env
from signal_desk.extract import ExtractError, extract_path
from signal_desk.generate import latest_report, run as generate_run
from signal_desk.status import run as status_run
from signal_desk.track import run as track_run


def _extract(show_all: bool) -> int:
    root = REPO_ROOT
    symbols = []
    listing = root / "symbols.txt"
    if listing.is_file():
        symbols = [line.split("#", 1)[0].strip() for line in listing.read_text(encoding="utf-8").splitlines()]
        symbols = [name for name in symbols if name]
    failures = 0
    for symbol in symbols:
        paths = []
        if show_all:
            for path in sorted((root / symbol).glob("*/reports/market_report.md")):
                try:
                    report_date = date.fromisoformat(path.parents[1].name)
                except ValueError:
                    continue
                paths.append((report_date, path))
        else:
            found = latest_report(root, symbol)
            if found:
                paths.append(found)
        for report_date, path in paths:
            try:
                packet = extract_path(path, symbol, report_date)
            except ExtractError as exc:
                failures += 1
                print(f"{symbol} {report_date}: {exc}")
                continue
            print(json.dumps(packet, ensure_ascii=False, sort_keys=True))
    return 1 if failures else 0


def main() -> int:
    load_env()
    parser = argparse.ArgumentParser(prog="signal_desk")
    sub = parser.add_subparsers(dest="cmd", required=True)
    generate = sub.add_parser("generate", help="send new reports to the configured models")
    generate.add_argument("--force", action="store_true", help="allow a report older than the stale window")
    generate.add_argument("--date", help="only the latest report when it matches YYYY-MM-DD")
    sub.add_parser("track", help="mark pending and open signals from closed bars")
    sub.add_parser("status", help="print the paper ledger")
    extract = sub.add_parser("extract", help="print numeric packets and do not call a model")
    extract.add_argument("--all", action="store_true", help="every report date, not only the latest")
    args = parser.parse_args()
    if args.cmd == "generate":
        return generate_run(force=args.force, only_date=args.date)
    if args.cmd == "track":
        return track_run()
    if args.cmd == "status":
        return status_run()
    return _extract(show_all=args.all)


if __name__ == "__main__":
    raise SystemExit(main())
