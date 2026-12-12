"""Rabbit Hole: Go deeper, not just further.

A neurosymbolic active-retrieval and evidence-synthesis engine that maps
research questions into prerequisite subquestion DAGs, retrieves exact
character-span quotes via SQLite FTS5 BM25 + Reciprocal Rank Fusion,
binds conditioned findings into EvidenceCluster hyperedges, and prunes
dead ends using Expected Information Gain.
"""

from __future__ import annotations

__version__ = "0.1.0"
__app_name__ = "Rabbit Hole"
__alias__ = "rabbit"

__all__ = ["__version__", "__app_name__", "__alias__"]
