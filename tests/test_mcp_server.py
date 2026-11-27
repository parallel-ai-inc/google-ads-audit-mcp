import io
import json
import unittest

from parallel_google_ads_audit.mcp_server import handle_jsonrpc_message, serve_stdio


class TestMcpStdioServer(unittest.TestCase):
    def test_initialize_and_tools_list(self) -> None:
        init_res = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26"},
            }
        )
        assert init_res is not None
        self.assertEqual(init_res["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "withparallel-google-ads-audit")

        notif_res = handle_jsonrpc_message(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        )
        self.assertIsNone(notif_res)

        list_res = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_res is not None
        tool_names = [t["name"] for t in list_res["result"]["tools"]]
        self.assertEqual(
            tool_names,
            [
                "clean_google_ads_csv",
                "calculate_budget_pacing",
                "check_negative_keyword_collision",
            ],
        )
        for tool in list_res["result"]["tools"]:
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertFalse(tool["annotations"]["destructiveHint"])

    def test_stdio_tool_calls_end_to_end(self) -> None:
        csv_sample = "\n".join(
            [
                "Campaign report",
                '"November 10, 2026 - November 12, 2026"',
                "Day,Campaign,Cost",
                '2026-11-10,Search | Brand,"1,000.00"',
                '2026-11-10,Total: Search,"1,000.00"',
            ]
        )
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "ping"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "calculate_budget_pacing",
                    "arguments": {
                        "daily_budget_usd": "95.00",
                        "prior_spend_usd": "2512.40",
                        "previous_daily_budget_usd": "135.00",
                        "change_day": 22,
                        "days_in_month": 30,
                    },
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "check_negative_keyword_collision",
                    "arguments": {"query": "plumbing jobs near me", "negative": "job"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "clean_google_ads_csv",
                    "arguments": {"csv_text": csv_sample},
                },
            },
        ]
        stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
        stdout = io.StringIO()
        code = serve_stdio(stdin, stdout)
        self.assertEqual(code, 0)

        responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(responses), 4)
        self.assertEqual(responses[0]["result"], {})
        self.assertFalse(responses[1]["result"]["isError"])
        self.assertEqual(
            responses[1]["result"]["structuredContent"]["revised_monthly_charging_limit_usd"],
            3367.4,
        )
        self.assertFalse(responses[2]["result"]["structuredContent"]["blocked"])
        self.assertEqual(responses[3]["result"]["structuredContent"]["detail_row_count"], 1)
        self.assertEqual(responses[3]["result"]["structuredContent"]["excluded_total_row_count"], 1)


if __name__ == "__main__":
    unittest.main()
