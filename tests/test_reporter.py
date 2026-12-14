"""Unit tests for kpi-digest-reporter."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

from src.reporter import aggregate_metrics_csv, format_executive_digest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DUMMY_CSV = PROJECT_ROOT / "dummy_data" / "daily_metrics.csv"
PREV_JSON = PROJECT_ROOT / "dummy_data" / "previous_period_summary.json"


class TestKPIDigestReporter(unittest.TestCase):
    def test_aggregates_exact_decimal_kpis_and_deltas(self) -> None:
        prev = json.loads(PREV_JSON.read_text(encoding="utf-8"))
        summary = aggregate_metrics_csv(DUMMY_CSV, previous_summary=prev, max_refund_rate_pct=2.5, max_sla_breach_rate_pct=2.0)

        self.assertEqual(summary["total_orders"], 635)
        self.assertEqual(summary["gross_revenue_usd"], "100650.00")
        self.assertEqual(summary["refunds_usd"], "3200.00")
        self.assertEqual(summary["net_revenue_usd"], "97450.00")
        self.assertEqual(summary["aov_usd"], "158.50")
        self.assertEqual(summary["refund_rate_pct"], "3.18")
        self.assertEqual(summary["sla_breaches"], 16)
        self.assertEqual(summary["sla_breach_rate_pct"], "2.52")
        self.assertEqual(summary["period_delta"]["gross_revenue_change_pct"], "+10.60%")
        self.assertEqual(len(summary["alerts"]), 2)

    def test_markdown_digest_contains_sections(self) -> None:
        summary = aggregate_metrics_csv(DUMMY_CSV)
        md = format_executive_digest(summary)
        self.assertIn("# Operations KPI Digest", md)
        self.assertIn("Channel Breakdown", md)
        self.assertIn("WEB:", md)
        self.assertIn("API:", md)

    def test_cli_outputs_json_and_markdown(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "src.app", "--format", "json"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["summary"]["total_orders"], 635)
        self.assertIn("Operations KPI Digest", data["digest_markdown"])


if __name__ == "__main__":
    unittest.main()
