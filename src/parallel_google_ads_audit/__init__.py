"""Zero-dependency deterministic Google Ads export parser and audit helpers."""

from .exports import parse_google_ads_csv
from .negatives import match_negative, parse_negative_syntax
from .pacing import calculate_mid_month_change, calculate_monthly_limit

__all__ = [
    "parse_google_ads_csv",
    "match_negative",
    "parse_negative_syntax",
    "calculate_mid_month_change",
    "calculate_monthly_limit",
]
__version__ = "0.1.0"
