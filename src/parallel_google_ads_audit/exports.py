"""Deterministic parser for real Google Ads UI CSV downloads (UTF-8 / UTF-16 / BOM)."""

from __future__ import annotations

import csv
import io
import re
from decimal import Decimal
from pathlib import Path
from typing import Any


def parse_number(raw: str | None) -> Decimal | None:
    if raw is None:
        return None
    s = raw.strip()
    if not s or s in ("--", "-", "—") or s.startswith("<"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    cleaned = re.sub(r"[^0-9.,\-]", "", s.strip("()"))
    if cleaned in ("", "-", ".", ","):
        return None
    cleaned = cleaned.replace(",", "")
    try:
        val = Decimal(cleaned)
    except Exception:
        return None
    return -val if neg else val


def parse_google_ads_csv(source: str | Path) -> dict[str, Any]:
    """
    Parse a real Google Ads UI CSV export:
    - Detects and skips report title + quoted date range rows above headers
    - Excludes all `Total:` summary rows in col 0 OR col 1 (day-segmented reports)
    - Returns {"title_rows": [...], "headers": [...], "rows": [...], "totals": [...]}
    """
    text = source.read_text(encoding="utf-8-sig") if isinstance(source, Path) else source
    grid = list(csv.reader(io.StringIO(text)))
    non_empty = [row for row in grid if any(cell.strip() for cell in row)]
    if not non_empty:
        return {"title_rows": [], "headers": [], "rows": [], "totals": []}

    # Find header row: first row with >= 3 non-empty columns
    header_idx = 0
    for idx, row in enumerate(non_empty[:10]):
        if sum(1 for c in row if c.strip()) >= 3:
            header_idx = idx
            break

    title_rows = [" ".join(c.strip() for c in r if c.strip()) for r in non_empty[:header_idx]]
    headers = [c.strip() for c in non_empty[header_idx]]
    rows: list[dict[str, str]] = []
    totals: list[dict[str, str]] = []

    for raw in non_empty[header_idx + 1 :]:
        padded = raw + [""] * max(0, len(headers) - len(raw))
        is_total = any(
            cell.strip().lower().startswith("total:") or cell.strip().lower() == "total"
            for cell in padded[:2]
        )
        rec = {headers[i]: padded[i].strip() for i in range(len(headers))}
        if is_total:
            totals.append(rec)
        else:
            rows.append(rec)

    return {"title_rows": title_rows, "headers": headers, "rows": rows, "totals": totals}
