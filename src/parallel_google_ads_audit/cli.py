"""Command-line entry point for parallel-google-ads-audit."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from .exports import parse_google_ads_csv, parse_number
from .mcp_server import serve_stdio
from .negatives import match_negative, parse_negative_syntax
from .pacing import calculate_mid_month_change, calculate_monthly_limit


def _dec_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(type(obj))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="parallel-gads-audit",
        description="Zero-dependency deterministic Google Ads CSV, pacing, and negative-collision CLI.",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_clean = sub.add_parser("clean-csv", help="Parse a Google Ads UI CSV and strip title/Total rows")
    p_clean.add_argument("path", type=Path)

    p_pace = sub.add_parser("pacing", help="Compute 30.4x monthly limit or mid-month budget change caps")
    p_pace.add_argument("--daily-budget", required=True)
    p_pace.add_argument("--prior-spend", default=None)
    p_pace.add_argument("--previous-budget", default=None)
    p_pace.add_argument("--change-day", type=int, default=None)
    p_pace.add_argument("--days-in-month", type=int, default=30)

    p_neg = sub.add_parser("check-negative", help="Test whether a Google Ads negative blocks a query")
    p_neg.add_argument("--query", required=True)
    p_neg.add_argument("--negative", required=True, help="Negative entry: broad, \"phrase\", or [exact]")

    sub.add_parser("mcp", help="Run read-only JSON-RPC 2.0 MCP server over stdio")

    args = ap.parse_args(argv)
    if args.cmd == "mcp":
        return serve_stdio()
    if args.cmd == "clean-csv":
        parsed = parse_google_ads_csv(args.path)
        cost_col = next((h for h in parsed["headers"] if h.lower() == "cost"), None)
        total_cost = (
            sum((parse_number(r.get(cost_col)) or Decimal("0")) for r in parsed["rows"])
            if cost_col
            else None
        )
        print(json.dumps({
            "title_rows": parsed["title_rows"],
            "detail_row_count": len(parsed["rows"]),
            "excluded_total_row_count": len(parsed["totals"]),
            "sum_detail_cost": total_cost,
        }, indent=2, default=_dec_default))
        return 0

    if args.cmd == "pacing":
        if args.prior_spend is not None and args.change_day is not None:
            res = calculate_mid_month_change(
                prior_spend_usd=args.prior_spend,
                previous_daily_budget_usd=args.previous_budget or args.daily_budget,
                new_daily_budget_usd=args.daily_budget,
                change_day=args.change_day,
                days_in_month=args.days_in_month,
            )
        else:
            res = calculate_monthly_limit(args.daily_budget)
        print(json.dumps(res, indent=2, default=_dec_default))
        return 0

    if args.cmd == "check-negative":
        neg_text, mt = parse_negative_syntax(args.negative)
        blocked = match_negative(args.query, neg_text, mt)
        print(json.dumps({"query": args.query, "negative": neg_text, "match_type": mt, "blocked": blocked}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
