"""Google Ads Search negative keyword syntax parser and exact/phrase/broad matcher."""

from __future__ import annotations

import re


def _normalize_tokens(text: str) -> list[str]:
    # Google Ads ignores periods and casing in Search negatives, while preserving accents and '&'.
    cleaned = text.lower().replace(".", "")
    return [tok for tok in re.split(r"\s+", cleaned.strip()) if tok]


def parse_negative_syntax(entry: str) -> tuple[str, str]:
    s = entry.strip()
    if s.startswith("[") and s.endswith("]"):
        return s[1:-1].strip(), "EXACT"
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1].strip(), "PHRASE"
    return s, "BROAD"


def match_negative(query: str, negative_text: str, match_type: str = "BROAD") -> bool:
    """
    Google Ads Search negative matching (Help 2453972):
    - Does NOT match singular/plural variants, accented vs unaccented variants, or '&' vs 'and'
    - Case-insensitive; ignores periods
    - Note: Google accounts for some misspellings on live auctions which static text matching cannot predict.
    """
    qt = _normalize_tokens(query)
    nt = _normalize_tokens(negative_text)
    if not qt or not nt:
        return False
    mt = match_type.upper()
    if mt == "EXACT":
        return qt == nt
    if mt == "PHRASE":
        n = len(nt)
        return any(qt[i : i + n] == nt for i in range(len(qt) - n + 1))
    if mt == "BROAD":
        qs = set(qt)
        return all(tok in qs for tok in nt)
    raise ValueError(f"Unsupported negative match type: {match_type}")
