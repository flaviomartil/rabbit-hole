"""Unit tests for Rabbit Hole CLI and MCP 2026 JSON-RPC 2.0 server."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rabbit_hole.cli import main as cli_main
from rabbit_hole.mcp_server import handle_jsonrpc_message


class TestCliAndMcp(unittest.TestCase):
    def test_cli_subcommands(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["--no-color", "doctor"])
        self.assertEqual(rc, 0)
        self.assertIn("Rabbit Hole Doctor", buf.getvalue())

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["--dry-run", "demo", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertIn("receipts", parsed)

        for args in [
            ["inspect", "DOC-01"],
            ["ask", "Does bandwidth limit edge retrieval?"],
            ["expand", "Does bandwidth limit edge retrieval?", "--qid", "Q1"],
            ["trace", "Does bandwidth limit edge retrieval?"],
            ["prune", "Does bandwidth limit edge retrieval?"],
            ["verify"],
            ["export", "--format", "jsonld"],
            ["install-host", "claude"],
        ]:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(args)
            self.assertEqual(rc, 0, f"CLI failed for {args}")

    def test_mcp_jsonrpc(self) -> None:
        init_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertIsNotNone(init_resp)
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "rabbit-hole")

        list_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        assert list_resp is not None
        names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertIn("rabbit_ask", names)
        self.assertIn("rabbit_verify", names)

        call_resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "rabbit_doctor", "arguments": {}},
            }
        )
        assert call_resp is not None
        payload = json.loads(call_resp["result"]["content"][0]["text"])
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["corpus_docs"], 24)


if __name__ == "__main__":
    unittest.main()
