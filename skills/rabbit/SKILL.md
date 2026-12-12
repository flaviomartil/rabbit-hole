---
name: rabbit
description: >
  Rabbit Hole (`rabbit` / `/rabbit`): Go deeper, not just further. Neurosymbolic
  active-retrieval and evidence-synthesis skill that decomposes research questions
  into a prerequisite Subquestion DAG, queries SQLite FTS5 BM25 + Reciprocal Rank
  Fusion, anchors exact character-span quotes, binds conditioned EvidenceClusters,
  and prunes dead ends via Expected Information Gain.
---

# Rabbit Hole (`/rabbit`)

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

## Workflow

1. **Burrow Map (`ask`)**: Decompose the question into prerequisite `Subquestion` nodes with explicit date/domain exclusions and hop/query budgets.
2. **Evidence Trail (`expand`, `trace`)**: Run SQLite FTS5 BM25 + symbolic concept-graph ranking fused via RRF (`k=60`), isolate retracted DOIs, anchor exact `[start:end]` character spans, and group findings into conditioned `EvidenceCluster` hyperedges.
3. **Dead End Detector (`prune`)**: Score frontier nodes by `EIG = (importance * gap_coverage * novelty) / cost` and halt automatically on marginal-gain saturation or budget limit.
4. **Rabbit Receipts (`export`)**: Separate verified quotes, conflicting clusters, unsearched exclusions, and next highest-gain questions.
