# kpi-digest-reporter

Scheduled Operations KPI Aggregator, Period-Delta Analyzer & Executive Digest Generator (`python`).

## What Problem It Solves
Operations teams waste hours manually reconciling multi-channel CSV exports into Slack/Telegram/email updates, often introducing spreadsheet rounding errors. This pipeline computes exact `Decimal` revenue, AOV, refund rate, and SLA breach KPIs, compares against prior-period baselines, raises threshold anomaly alerts, and renders a ready-to-send Markdown executive digest.

## Architecture

```text
  [ Daily Channel CSV + Previous Period JSON ]
                       │
                       ▼
              [ src/reporter.py ]
    Exact Decimal KPIs + Period Deltas + Threshold Alerts
                       │
                       ▼
      [ Structured JSON + Markdown Executive Digest ]
```

## Setup & Usage

```powershell
Copy-Item .env.example .env
py -m unittest discover -s tests -v
py -m src.app --format json
py -m src.app --format markdown
```

## Sample Input & Output
`dummy_data/daily_metrics.csv` (6 channel-day rows across `web` and `api`) compared to `dummy_data/previous_period_summary.json`:

```json
{
  "period": "2026-12-08..2026-12-10",
  "total_orders": 635,
  "gross_revenue_usd": "100650.00",
  "net_revenue_usd": "97450.00",
  "aov_usd": "158.50",
  "refund_rate_pct": "3.18",
  "sla_breach_rate_pct": "2.52"
}
```

## Security Notes
- Zero hardcoded tokens; Telegram settings live in `.env.example`.
