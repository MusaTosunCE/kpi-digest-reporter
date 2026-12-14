"""CLI entrypoint for scheduled KPI digest generation."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Sequence

from .reporter import aggregate_metrics_csv, format_executive_digest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate operations CSV metrics into an executive KPI digest.")
    parser.add_argument("--csv", help="Path to daily metrics CSV.")
    parser.add_argument("--prev", help="Optional path to previous period summary JSON.")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)

    dummy_dir = Path(__file__).resolve().parent.parent / "dummy_data"
    csv_path = Path(args.csv) if args.csv else (dummy_dir / "daily_metrics.csv")
    prev_path = Path(args.prev) if args.prev else (dummy_dir / "previous_period_summary.json")
    prev_data = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.is_file() else None

    summary = aggregate_metrics_csv(
        csv_path,
        previous_summary=prev_data,
        max_refund_rate_pct=float(os.getenv("MAX_REFUND_RATE_PCT", "5.0")),
        max_sla_breach_rate_pct=float(os.getenv("MAX_SLA_BREACH_RATE_PCT", "3.0")),
    )

    if args.format == "markdown":
        print(format_executive_digest(summary))
    else:
        print(json.dumps({"summary": summary, "digest_markdown": format_executive_digest(summary)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
