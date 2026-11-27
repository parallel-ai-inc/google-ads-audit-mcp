---
name: google-ads-budget-pacing
description: Compute exact Google Ads 30.4x monthly charging limits, 2x daily overdelivery caps, and mid-month budget change ceilings using the deterministic calculate_budget_pacing MCP tool.
---

# Google Ads Budget Pacing (Deterministic MCP)

Use the `calculate_budget_pacing` tool from the `withparallel-google-ads-audit` MCP server whenever a user asks about Google Ads monthly spend caps, daily overdelivery limits, or mid-month daily budget adjustments.

## Steps

1. Extract `daily_budget`, and when available `previous_budget`, `prior_spend`, `change_day`, and `days_in_month` from the user's question or exported campaign report.
2. Call `calculate_budget_pacing` with exact numeric strings so all arithmetic runs in Python `Decimal` with zero floating-point drift.
3. Report:
   - Standard 2x daily spending limit and 30.4x monthly charging limit.
   - If a mid-month budget edit occurred, both the edit-day highest-budget-in-effect cap and the remaining-month spending headroom.
   - Any overdelivery or underspend risk with exact dollar figures returned by the tool.
4. Never estimate or round intermediate figures manually.
