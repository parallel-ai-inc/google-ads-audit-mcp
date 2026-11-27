"""Exact Decimal Google Ads 30.4x monthly charging limit and mid-month edit math."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


def _r2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_monthly_limit(daily_budget_usd: Decimal | float | str) -> dict[str, Decimal]:
    db = Decimal(str(daily_budget_usd))
    return {
        "daily_budget_usd": _r2(db),
        "daily_spending_limit_2x_usd": _r2(db * Decimal("2")),
        "monthly_charging_limit_30_4x_usd": _r2(db * Decimal("30.4")),
    }


def calculate_mid_month_change(
    *,
    prior_spend_usd: Decimal | float | str,
    previous_daily_budget_usd: Decimal | float | str,
    new_daily_budget_usd: Decimal | float | str,
    change_day: int,
    days_in_month: int,
) -> dict[str, Decimal | int]:
    """
    Google Ads mid-month budget change rules (Help 10487143):
    - Remaining-month limit = new_daily_budget * remaining_days_inclusive
    - Revised monthly limit = prior_spend + remaining_month_limit
    - Edit-day daily spending limit = 2 * max(previous_daily_budget, new_daily_budget)
    - Next-day daily spending limit = 2 * new_daily_budget
    """
    prior = Decimal(str(prior_spend_usd))
    prev_db = Decimal(str(previous_daily_budget_usd))
    new_db = Decimal(str(new_daily_budget_usd))
    rem_days = days_in_month - change_day + 1
    rem_limit = new_db * Decimal(rem_days)
    return {
        "remaining_days_inclusive": rem_days,
        "remaining_month_headroom_usd": _r2(rem_limit),
        "revised_monthly_charging_limit_usd": _r2(prior + rem_limit),
        "edit_day_daily_spending_limit_usd": _r2(max(prev_db, new_db) * Decimal("2")),
        "next_day_daily_spending_limit_usd": _r2(new_db * Decimal("2")),
    }
