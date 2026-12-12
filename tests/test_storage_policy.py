"""Unit tests for SQLite WAL/FTS5 storage, JSON-LD export, and safety policy."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rabbit_hole.corpus import load_corpus
from rabbit_hole.engine import RabbitHoleEngine
from rabbit_hole.policy import (
    PolicyViolation,
    build_action_intent,
    ensure_contained_path,
    verify_and_write_bytes,
)
from rabbit_hole.storage import BurrowStore, export_jsonld


class TestStorageAndPolicy(unittest.TestCase):
    def test_sqlite_wal_event_log_and_fts5(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "burrow.db"
            store = BurrowStore(db_path)
            try:
                count = store.index_corpus(load_corpus())
                self.assertEqual(count, 24)
                hits = store.search_bm25(["bandwidth", "edge", "npu"], limit=5)
                self.assertGreater(len(hits), 0)
                digest = store.log_event("run-1", "test_event", {"ok": True})
                self.assertEqual(len(digest), 64)
                events = store.fetch_events("run-1")
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]["payload_sha256"], digest)
            finally:
                store.close()

    def test_jsonld_export(self) -> None:
        engine = RabbitHoleEngine()
        try:
            state = engine.run_investigation("Sparse retrieval across hardware regimes")
            doc = export_jsonld(state)
            self.assertIn("@context", doc)
            self.assertEqual(doc["@type"], "rh:BurrowInvestigation")
            self.assertEqual(len(doc["rh:provenanceSha256"]), 64)
        finally:
            engine.store.close()

    def test_policy_read_only_and_containment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "out" / "report.txt"
            payload = b"hello burrow"
            intent_unapproved = build_action_intent("write", target, payload, approved=False)
            with self.assertRaises(PolicyViolation):
                verify_and_write_bytes(intent_unapproved, payload, root=root)

            intent_dry = build_action_intent("write", target, payload, dry_run=True, approved=True)
            verify_and_write_bytes(intent_dry, payload, root=root)
            self.assertFalse(target.exists())

            intent_ok = build_action_intent("write", target, payload, approved=True)
            written = verify_and_write_bytes(intent_ok, payload, root=root)
            self.assertTrue(written.exists())

            with self.assertRaises(PolicyViolation):
                ensure_contained_path(root.parent / "escape.txt", root=root)


if __name__ == "__main__":
    unittest.main()
