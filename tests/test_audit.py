import unittest
from decimal import Decimal
from pathlib import Path

from parallel_google_ads_audit import (
    calculate_mid_month_change,
    calculate_monthly_limit,
    match_negative,
    parse_google_ads_csv,
    parse_negative_syntax,
)


class TestParallelGoogleAdsAudit(unittest.TestCase):
    def test_monthly_limit_30_4x(self) -> None:
        res = calculate_monthly_limit("120.00")
        self.assertEqual(res["daily_spending_limit_2x_usd"], Decimal("240.00"))
        self.assertEqual(res["monthly_charging_limit_30_4x_usd"], Decimal("3648.00"))

    def test_mid_month_decrease_rules(self) -> None:
        res = calculate_mid_month_change(
            prior_spend_usd="2512.40",
            previous_daily_budget_usd="135.00",
            new_daily_budget_usd="95.00",
            change_day=22,
            days_in_month=30,
        )
        self.assertEqual(res["remaining_days_inclusive"], 9)
        self.assertEqual(res["remaining_month_headroom_usd"], Decimal("855.00"))
        self.assertEqual(res["revised_monthly_charging_limit_usd"], Decimal("3367.40"))
        self.assertEqual(res["edit_day_daily_spending_limit_usd"], Decimal("270.00"))
        self.assertEqual(res["next_day_daily_spending_limit_usd"], Decimal("190.00"))

    def test_negative_matching_rules(self) -> None:
        self.assertFalse(match_negative("plumbing jobs near me", "job", "BROAD"))
        self.assertTrue(match_negative("u.s. plumber grant", "us grant", "BROAD"))
        self.assertFalse(match_negative("café kitchen", "cafe", "BROAD"))
        self.assertFalse(match_negative("b and b plumbing", "b&b", "BROAD"))
        self.assertEqual(parse_negative_syntax("[roof repair]"), ("roof repair", "EXACT"))
        self.assertEqual(parse_negative_syntax('"free estimate"'), ("free estimate", "PHRASE"))

    def test_ui_csv_strips_day_segmented_totals(self) -> None:
        sample = "\n".join([
            "Campaign report",
            '"November 10, 2026 - November 12, 2026"',
            "Day,Campaign,Cost",
            '2026-11-10,Search | Brand,"1,000.00"',
            '2026-11-10,Total: Search,"1,000.00"',
            ' --,Total: Account,"1,000.00"',
        ])
        parsed = parse_google_ads_csv(sample)
        self.assertEqual(len(parsed["rows"]), 1)
        self.assertEqual(len(parsed["totals"]), 2)


if __name__ == "__main__":
    unittest.main()
