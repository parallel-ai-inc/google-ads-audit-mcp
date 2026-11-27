"""Zero-dependency stdio JSON-RPC 2.0 MCP server for parallel-google-ads-audit."""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, TextIO

from . import __version__
from .exports import parse_google_ads_csv, parse_number
from .negatives import match_negative, parse_negative_syntax
from .pacing import calculate_mid_month_change, calculate_monthly_limit

DEFAULT_PROTOCOL_VERSION = "2025-03-26"

READ_ONLY_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "clean_google_ads_csv",
        "description": (
            "Parse a local Google Ads UI CSV export (from a file path or raw CSV text), "
            "strip banner and Total summary rows, and return accurate detail row counts and cost totals."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to a local Google Ads UI CSV export file.",
                },
                "csv_text": {
                    "type": "string",
                    "description": "Raw CSV text content if not passing a file path.",
                },
            },
            "additionalProperties": False,
        },
        "annotations": READ_ONLY_ANNOTATIONS,
    },
    {
        "name": "calculate_budget_pacing",
        "description": (
            "Calculate Google Ads 30.4x monthly charging limits, 2x daily spending caps, "
            "and exact mid-month budget change caps including edit-day overdelivery limits."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "daily_budget_usd": {
                    "type": ["number", "string"],
                    "description": "Current or new average daily budget in USD.",
                },
                "prior_spend_usd": {
                    "type": ["number", "string"],
                    "description": "Spend already accrued prior to change_day (for mid-month changes).",
                },
                "previous_daily_budget_usd": {
                    "type": ["number", "string"],
                    "description": "Daily budget active before the mid-month change.",
                },
                "change_day": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 31,
                    "description": "1-indexed day of the month when the budget change takes effect.",
                },
                "days_in_month": {
                    "type": "integer",
                    "minimum": 28,
                    "maximum": 31,
                    "default": 30,
                    "description": "Number of calendar days in the billing month.",
                },
            },
            "required": ["daily_budget_usd"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY_ANNOTATIONS,
    },
    {
        "name": "check_negative_keyword_collision",
        "description": (
            "Check whether a Google Ads negative keyword (broad, \"phrase\", or [exact]) "
            "blocks a search query under Google Ads exact non-close-variant negative matching rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query to test.",
                },
                "negative": {
                    "type": "string",
                    "description": "Negative keyword entry (broad, \"phrase\", or [exact]).",
                },
            },
            "required": ["query", "negative"],
            "additionalProperties": False,
        },
        "annotations": READ_ONLY_ANNOTATIONS,
    },
]


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _execute_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "clean_google_ads_csv":
        raw_path = arguments.get("path")
        csv_text = arguments.get("csv_text")
        if raw_path:
            parsed = parse_google_ads_csv(Path(str(raw_path)))
        elif csv_text is not None:
            parsed = parse_google_ads_csv(str(csv_text))
        else:
            raise ValueError("Provide either 'path' or 'csv_text'.")
        cost_col = next((h for h in parsed["headers"] if h.lower() == "cost"), None)
        total_cost = (
            sum((parse_number(r.get(cost_col)) or Decimal("0")) for r in parsed["rows"])
            if cost_col
            else None
        )
        return {
            "title_rows": parsed["title_rows"],
            "headers": parsed["headers"],
            "detail_row_count": len(parsed["rows"]),
            "excluded_total_row_count": len(parsed["totals"]),
            "sum_detail_cost": total_cost,
        }

    if name == "calculate_budget_pacing":
        if "daily_budget_usd" not in arguments:
            raise ValueError("'daily_budget_usd' is required.")
        daily = str(arguments["daily_budget_usd"])
        prior = arguments.get("prior_spend_usd")
        change_day = arguments.get("change_day")
        if prior is not None and change_day is not None:
            prev = str(arguments.get("previous_daily_budget_usd", daily))
            days_in_month = int(arguments.get("days_in_month", 30))
            return calculate_mid_month_change(
                prior_spend_usd=str(prior),
                previous_daily_budget_usd=prev,
                new_daily_budget_usd=daily,
                change_day=int(change_day),
                days_in_month=days_in_month,
            )
        return calculate_monthly_limit(daily)

    if name == "check_negative_keyword_collision":
        query = arguments.get("query")
        negative = arguments.get("negative")
        if not isinstance(query, str) or not isinstance(negative, str):
            raise ValueError("Both 'query' and 'negative' must be strings.")
        neg_text, match_type = parse_negative_syntax(negative)
        blocked = match_negative(query, neg_text, match_type)
        return {
            "query": query,
            "negative": neg_text,
            "match_type": match_type,
            "blocked": blocked,
        }

    raise KeyError(f"Unknown tool: {name}")


def handle_jsonrpc_message(message: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 request or notification; return None for notifications."""
    msg_id = message.get("id")
    method = message.get("method")
    params = message.get("params") or {}

    if not isinstance(method, str):
        if msg_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32600, "message": "Invalid Request: missing method"},
        }

    # Notifications have no id and must not receive a response.
    if msg_id is None:
        return None

    if method == "initialize":
        requested_version = params.get("protocolVersion")
        protocol_version = (
            requested_version
            if isinstance(requested_version, str) and requested_version
            else DEFAULT_PROTOCOL_VERSION
        )
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "withparallel-google-ads-audit",
                    "version": __version__,
                },
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": "Invalid params for tools/call"},
            }
        try:
            payload = _execute_tool(tool_name, arguments)
            serialized = json.dumps(payload, indent=2, default=_json_default)
            normalized_payload = json.loads(serialized)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": serialized}],
                    "structuredContent": normalized_payload,
                    "isError": False,
                },
            }
        except KeyError as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": str(exc)},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP server loop over stdio."""
    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            stdout.write(json.dumps(err) + "\n")
            stdout.flush()
            continue

        if not isinstance(message, dict):
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request"},
            }
            stdout.write(json.dumps(err) + "\n")
            stdout.flush()
            continue

        response = handle_jsonrpc_message(message)
        if response is not None:
            stdout.write(json.dumps(response, default=_json_default) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    return serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
