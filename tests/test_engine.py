"""Unit tests for the Rabbit Hole neurosymbolic engine."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rabbit_hole.corpus import load_corpus
from rabbit_hole.engine import RabbitHoleEngine


class TestRabbitHoleEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = RabbitHoleEngine()

    def tearDown(self) -> None:
        self.engine.store.close()

    def test_corpus_has_24_abstracts(self) -> None:
        docs = load_corpus()
        self.assertEqual(len(docs), 24)
        retracted = [d for d in docs if d.retracted]
        self.assertGreaterEqual(len(retracted), 2)

    def test_burrow_map_acyclic_and_budgeted(self) -> None:
        state = self.engine.ask(
            "Does sparse neurosymbolic retrieval improve precision across edge and GPU regimes?",
            budget_hops=4,
            budget_queries=8,
        )
        self.assertEqual(len(state.subquestions), 5)
        self.assertEqual(state.budget_hops, 4)
        self.assertEqual(state.budget_queries, 8)
        self.assertEqual(state.subquestions[0].qid, "Q1")

    def test_full_investigation_uncovers_moderators_and_halts(self) -> None:
        state = self.engine.run_investigation(
            "Does sparse neurosymbolic retrieval improve factual precision without latency regression across hardware and clinical cohort regimes?",
            seed=42,
            budget_hops=4,
            budget_queries=8,
        )
        self.assertLessEqual(state.hops_used, 4)
        self.assertLessEqual(state.queries_used, 8)
        self.assertGreaterEqual(len(state.clusters), 3)
        self.assertIn(state.halted_reason, {"marginal_gain_saturated", "budget_limit_reached", "frontier_exhausted"})
        self.assertGreaterEqual(len(state.moderating_variables), 1)

        verification = self.engine.verify(state)
        self.assertTrue(verification["verified"], verification)
        self.assertGreater(verification["span_checks"], 0)
        self.assertEqual(verification["retracted_in_active_clusters"], 0)

    def test_duplicate_branch_penalized_by_eig(self) -> None:
        state = self.engine.ask("Does sparse retrieval work across regimes?")
        self.engine.expand(state, "Q1")
        self.engine.expand(state, "Q2")
        scored = self.engine.score_frontier(state)
        by_qid = {q.qid: (eig, nov) for q, eig, nov, _ in scored}
        self.assertIn("Q3", by_qid)
        self.assertIn("Q4", by_qid)
        # Q4 (duplicate workshop branch) must have lower EIG and novelty than Q3 (moderator resolution).
        self.assertLess(by_qid["Q4"][0], by_qid["Q3"][0])
        self.assertLess(by_qid["Q4"][1], by_qid["Q3"][1])

    def test_receipts_structure(self) -> None:
        state = self.engine.run_investigation("Sparse retrieval across regimes")
        receipts = self.engine.build_receipts(state)
        self.assertIn("verified_quotes", receipts)
        self.assertIn("conflicting_clusters", receipts)
        self.assertIn("unsearched_exclusions", receipts)
        self.assertIn("next_highest_gain_questions", receipts)
        self.assertGreater(len(receipts["verified_quotes"]), 0)


if __name__ == "__main__":
    unittest.main()
