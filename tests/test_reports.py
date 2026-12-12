"""Unit tests for all Rabbit Hole report formats."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rabbit_hole.engine import RabbitHoleEngine
from rabbit_hole.reports import render_report


class TestReports(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = RabbitHoleEngine()
        self.state = self.engine.run_investigation(
            "Does sparse retrieval improve factual precision across edge and clinical regimes?"
        )

    def tearDown(self) -> None:
        self.engine.store.close()

    def test_all_formats(self) -> None:
        txt = render_report(self.engine, self.state, fmt="text", no_color=True, verbose=True)
        self.assertIn("RABBIT HOLE", txt)
        self.assertIn("[Burrow Map DAG]", txt)

        js = json.loads(render_report(self.engine, self.state, fmt="json"))
        self.assertIn("state", js)
        self.assertIn("receipts", js)

        jld = json.loads(render_report(self.engine, self.state, fmt="jsonld"))
        self.assertIn("@context", jld)

        md = render_report(self.engine, self.state, fmt="markdown")
        self.assertIn("# Rabbit Hole Receipts:", md)

        html_doc = render_report(self.engine, self.state, fmt="html")
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("Burrow Frontier &amp; Receipt Dossier", html_doc)
        self.assertIn("filterClusters", html_doc)


if __name__ == "__main__":
    unittest.main()
