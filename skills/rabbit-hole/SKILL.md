---
name: rabbit-hole
description: >
  Rabbit Hole (`rabbit` / `/rabbit`): Go deeper, not just further. Neurosymbolic
  active-retrieval and evidence-synthesis skill that decomposes research questions
  into a prerequisite Subquestion DAG, queries SQLite FTS5 BM25 + Reciprocal Rank
  Fusion, anchors exact character-span quotes, binds conditioned EvidenceClusters,
  and prunes dead ends via Expected Information Gain.
---

# Rabbit Hole (`rabbit-hole`)

Use this skill when a user asks a multi-part research question, wants to resolve
conflicting literature across hardware or cohort regimes, needs exact character-span
quote provenance, or wants budgeted active retrieval that stops on marginal-gain
saturation instead of burning tokens on duplicate preprints.

## Quick Commands

- `rabbit doctor` — verify SQLite FTS5, 24-abstract benchmark corpus, and read-only policy.
- `rabbit demo --format html --output dossier.html` — run the 24-abstract benchmark and render the Burrow Frontier & Receipt Dossier.
- `rabbit ask "<question>"` — generate a Burrow Map prerequisite Subquestion DAG.
- `rabbit trace "<question>"` — execute budgeted RRF retrieval and bind conditioned `EvidenceCluster` hyperedges.
- `rabbit prune "<question>"` — rank frontier subquestions by Expected Information Gain.
- `rabbit verify` — verify character-span offsets, DAG acyclicity, and retraction isolation.
- `rabbit export --format jsonld` — export canonical JSON-LD Rabbit Receipts.
