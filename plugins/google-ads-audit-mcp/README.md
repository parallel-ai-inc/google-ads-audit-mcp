# Parallel AI Google Ads Audit Plugin (`google-ads-audit-mcp`)

MIT-licensed Cursor plugin bundling the read-only **`withparallel-google-ads-audit`** MCP server (`uvx withparallel-google-ads-audit`), deterministic audit guardrails, and three focused Google Ads audit skills:

- **`google-ads-budget-pacing`** — exact `Decimal` 30.4x monthly charging limits, 2x daily overdelivery caps, and mid-month budget change rules.
- **`google-ads-negative-collision`** — validates `[exact]`, `"phrase"`, and broad negative keyword rules against converting queries without close-variant mistakes.
- **`google-ads-csv-cleaner`** — cleans real Google Ads UI CSV exports by stripping title rows, date-range headers, and trailing or day-segmented `Total:` rows.

Zero OAuth required, zero network calls, zero live account mutations. Maintained by **[Parallel AI (`withparallel.ai`)](https://www.withparallel.ai)**.
