# SPDX-License-Identifier: MIT
"""Command-line entry point for pond-fcr-guard."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .core import audit, parse_batches, parse_logs
from .report import render_csv, render_text


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="pond-fcr-guard",
        description="Offline pond batch audit: FCR, survival, break-even price, feed-rate checks.")
    p.add_argument("batches", help="batches CSV file")
    p.add_argument("logs", help="daily logs CSV file")
    p.add_argument("--as-of", default=date.today().isoformat(),
                   help="audit date YYYY-MM-DD (default: today)")
    p.add_argument("--format", choices=["text", "json", "csv"], default="text")
    p.add_argument("--lang", choices=["en", "bn"], default="en")
    p.add_argument("--max-fcr", type=float, default=2.0,
                   help="flag FCR above this value (default 2.0; set your own)")
    p.add_argument("--mortality-spike-pct", type=float, default=1.0,
                   help="flag a day losing more than this %% of stocked fish")
    p.add_argument("--strict", action="store_true",
                   help="exit 2 if any batch is AT_RISK")
    args = p.parse_args(argv)
    result = audit(
        parse_batches(Path(args.batches).read_text(encoding="utf-8")),
        parse_logs(Path(args.logs).read_text(encoding="utf-8")),
        as_of=date.fromisoformat(args.as_of),
        max_fcr=args.max_fcr, mortality_spike_pct=args.mortality_spike_pct)
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        sys.stdout.write(render_csv(result))
    else:
        sys.stdout.write(render_text(result, lang=args.lang))
    if args.strict and result["summary"]["at_risk"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
