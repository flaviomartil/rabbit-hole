"""Core data models for Rabbit Hole."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class PassageSpan:
    """Exact character-span quote anchored to a corpus document."""

    doc_id: str
    doi: str
    title: str
    year: int
    domain: str
    regime: str
    start_char: int
    end_char: int
    quote: str
    retracted: bool = False
    stance: str = "neutral"  # supporting | contrasting | conditional | neutral
    rrf_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Subquestion:
    """Node in the Burrow Map prerequisite DAG."""

    qid: str
    prompt: str
    keywords: list[str]
    prerequisites: list[str] = field(default_factory=list)
    importance: float = 1.0
    date_min: int = 2015
    date_max: int = 2026
    allowed_domains: list[str] = field(default_factory=list)
    excluded_domains: list[str] = field(default_factory=list)
    status: str = "frontier"  # frontier | explored | pruned | saturated
    hop_explored: int | None = None
    eig_score: float = 0.0
    novelty_factor: float = 1.0
    retrieval_cost: float = 1.0
    rationale: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceCluster:
    """Hyperedge binding multiple PassageSpans under a shared condition/regime."""

    cluster_id: str
    qid: str
    claim: str
    condition_key: str
    condition_value: str
    stance: str  # supporting | contrasting | conditional
    confidence: float
    spans: list[PassageSpan] = field(default_factory=list)
    retracted_count: int = 0
    near_duplicate_of: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["spans"] = [s.to_dict() for s in self.spans]
        return data


@dataclass(frozen=True)
class FrontierDecision:
    """Transparent Expected Information Gain decision record for a hop."""

    hop: int
    selected_qid: str | None
    action: str  # expand | prune_saturated | halt_budget | halt_empty
    eig_score: float
    marginal_gain: float
    novelty_factor: float
    gap_coverage: float
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BurrowState:
    """Complete state of a Rabbit Hole investigation."""

    run_id: str
    question: str
    seed: int
    budget_hops: int
    budget_queries: int
    queries_used: int = 0
    hops_used: int = 0
    halted_reason: str = "active"
    subquestions: list[Subquestion] = field(default_factory=list)
    clusters: list[EvidenceCluster] = field(default_factory=list)
    decisions: list[FrontierDecision] = field(default_factory=list)
    unsearched_exclusions: list[str] = field(default_factory=list)
    moderating_variables: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "question": self.question,
            "seed": self.seed,
            "budget_hops": self.budget_hops,
            "budget_queries": self.budget_queries,
            "queries_used": self.queries_used,
            "hops_used": self.hops_used,
            "halted_reason": self.halted_reason,
            "subquestions": [q.to_dict() for q in self.subquestions],
            "clusters": [c.to_dict() for c in self.clusters],
            "decisions": [d.to_dict() for d in self.decisions],
            "unsearched_exclusions": list(self.unsearched_exclusions),
            "moderating_variables": list(self.moderating_variables),
        }


@dataclass(frozen=True)
class ActionIntent:
    """Digest-bound intent for any state-mutating or file-writing operation."""

    action: str
    target_path: str
    payload_sha256: str
    dry_run: bool = False
    approved: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
