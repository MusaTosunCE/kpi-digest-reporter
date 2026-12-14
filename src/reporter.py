"""Exact Decimal KPI aggregator, delta analyzer, anomaly detector, and digest formatter."""

from __future__ import annotations

import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

_CENT = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(_CENT, rounding=ROUND_HALF_UP)


def aggregate_metrics_csv(
    csv_path: str | Path,
    *,
    previous_summary: dict[str, Any] | None = None,
    max_refund_rate_pct: float = 5.0,
    max_sla_breach_rate_pct: float = 3.0,
) -> dict[str, Any]:
    """Compute exact Decimal KPIs, channel breakdown, period deltas, and anomaly alerts."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Metrics CSV not found: {path}")

    total_orders = 0
    total_gross = Decimal("0.00")
    total_refunds = Decimal("0.00")
    total_sla_breaches = 0
    by_channel: dict[str, dict[str, Any]] = {}
    dates: list[str] = []

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            orders = int(row["orders"])
            gross = _q(Decimal(str(row["gross_revenue_usd"])))
            refunds = _q(Decimal(str(row["refunds_usd"])))
            breaches = int(row["sla_breaches"])
            channel = str(row["channel"]).strip().lower()
            dates.append(str(row["date"]).strip())

            if orders < 0 or gross < 0 or refunds < 0 or breaches < 0:
                raise ValueError(f"Negative metric value in row: {row}")

            total_orders += orders
            total_gross += gross
            total_refunds += refunds
            total_sla_breaches += breaches

            ch = by_channel.setdefault(
                channel,
                {"orders": 0, "gross_revenue_usd": Decimal("0.00"), "refunds_usd": Decimal("0.00"), "sla_breaches": 0},
            )
            ch["orders"] += orders
            ch["gross_revenue_usd"] += gross
            ch["refunds_usd"] += refunds
            ch["sla_breaches"] += breaches

    if total_orders == 0:
        raise ValueError("Cannot compute KPI digest with zero total orders.")

    net_revenue = _q(total_gross - total_refunds)
    aov = _q(total_gross / Decimal(total_orders))
    refund_rate_pct = _q((total_refunds / total_gross) * Decimal("100")) if total_gross > 0 else Decimal("0.00")
    sla_breach_rate_pct = _q((Decimal(total_sla_breaches) / Decimal(total_orders)) * Decimal("100"))

    alerts: list[str] = []
    if refund_rate_pct > Decimal(str(max_refund_rate_pct)):
        alerts.append(f"HIGH_REFUND_RATE: {refund_rate_pct}% > {max_refund_rate_pct}%")
    if sla_breach_rate_pct > Decimal(str(max_sla_breach_rate_pct)):
        alerts.append(f"HIGH_SLA_BREACH_RATE: {sla_breach_rate_pct}% > {max_sla_breach_rate_pct}%")

    for ch_name, ch_data in by_channel.items():
        ch_gross = ch_data["gross_revenue_usd"]
        ch_data["gross_revenue_usd"] = str(_q(ch_gross))
        ch_data["refunds_usd"] = str(_q(ch_data["refunds_usd"]))
        ch_data["net_revenue_usd"] = str(_q(ch_gross - Decimal(ch_data["refunds_usd"])))

    delta: dict[str, str] = {}
    if previous_summary:
        prev_gross = _q(Decimal(str(previous_summary["gross_revenue_usd"])))
        prev_orders = int(previous_summary["total_orders"])
        gross_change_pct = _q(((total_gross - prev_gross) / prev_gross) * Decimal("100")) if prev_gross > 0 else Decimal("0.00")
        orders_change_pct = _q((Decimal(total_orders - prev_orders) / Decimal(prev_orders)) * Decimal("100")) if prev_orders > 0 else Decimal("0.00")
        delta = {
            "gross_revenue_change_pct": f"{'+' if gross_change_pct >= 0 else ''}{gross_change_pct}%",
            "orders_change_pct": f"{'+' if orders_change_pct >= 0 else ''}{orders_change_pct}%",
        }

    return {
        "period": f"{min(dates)}..{max(dates)}",
        "total_orders": total_orders,
        "gross_revenue_usd": str(_q(total_gross)),
        "refunds_usd": str(_q(total_refunds)),
        "net_revenue_usd": str(net_revenue),
        "aov_usd": str(aov),
        "refund_rate_pct": str(refund_rate_pct),
        "sla_breaches": total_sla_breaches,
        "sla_breach_rate_pct": str(sla_breach_rate_pct),
        "period_delta": delta,
        "channels": by_channel,
        "alerts": alerts,
    }


def format_executive_digest(summary: dict[str, Any]) -> str:
    """Render a clean Markdown/Telegram-ready executive KPI digest."""
    delta = summary.get("period_delta") or {}
    lines = [
        f"# Operations KPI Digest ({summary['period']})",
        "",
        f"- **Orders:** {summary['total_orders']} ({delta.get('orders_change_pct', 'n/a')})",
        f"- **Gross Revenue:** ${summary['gross_revenue_usd']} ({delta.get('gross_revenue_change_pct', 'n/a')})",
        f"- **Net Revenue:** ${summary['net_revenue_usd']}",
        f"- **Average Order Value (AOV):** ${summary['aov_usd']}",
        f"- **Refund Rate:** {summary['refund_rate_pct']}% (${summary['refunds_usd']})",
        f"- **SLA Breach Rate:** {summary['sla_breach_rate_pct']}% ({summary['sla_breaches']} breaches)",
        "",
        "## Channel Breakdown",
    ]
    for channel, stats in sorted(summary["channels"].items()):
        lines.append(
            f"- **{channel.upper()}:** {stats['orders']} orders | Gross ${stats['gross_revenue_usd']} | Net ${stats['net_revenue_usd']}"
        )

    lines.append("")
    lines.append("## Anomaly Alerts")
    if summary["alerts"]:
        for alert in summary["alerts"]:
            lines.append(f"- [ALERT] {alert}")
    else:
        lines.append("- None (all KPIs within thresholds)")
    return "\n".join(lines) + "\n"
