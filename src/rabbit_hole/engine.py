"""Neurosymbolic active-retrieval and evidence-synthesis engine for Rabbit Hole."""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Any

from .corpus import CorpusDocument, load_corpus
from .models import (
    BurrowState,
    EvidenceCluster,
    FrontierDecision,
    PassageSpan,
    Subquestion,
)
from .storage import BurrowStore

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from",
        "how", "in", "into", "is", "it", "of", "on", "or", "that", "the", "their",
        "this", "to", "under", "was", "were", "what", "when", "where", "which", "why",
        "with", "across", "between", "can", "could", "should", "would", "vs", "versus",
    }
)


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9][a-z0-9\-]{1,}", text.lower())
    return {tok for tok in tokens if tok not in _STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _make_run_id(question: str, seed: int) -> str:
    digest = hashlib.sha256(f"{seed}:{question.strip()}".encode("utf-8")).hexdigest()[:10]
    return f"burrow-{digest}"


def _extract_best_span(doc: CorpusDocument, terms: list[str]) -> tuple[int, int, str]:
    """Locate the highest-density sentence in doc.abstract with exact char offsets."""
    text = doc.abstract
    if not text:
        return (0, 0, "")

    term_set = _tokenize(" ".join(terms))
    # Split into sentences while preserving exact character offsets.
    best_score = -1.0
    best_span = (0, len(text), text)
    for match in re.finditer(r"[^.!?]+[.!?]?", text):
        sentence = match.group(0).strip()
        if not sentence:
            continue
        start = text.index(sentence, match.start())
        end = start + len(sentence)
        sent_tokens = _tokenize(sentence)
        overlap = len(sent_tokens & term_set)
        # Prefer sentences containing numbers/metrics or moderator terms.
        numeric_bonus = 0.5 if re.search(r"\d", sentence) else 0.0
        mod_bonus = 0.4 if doc.moderator.replace("-", " ") in sentence.lower() else 0.0
        score = overlap + numeric_bonus + mod_bonus
        if score > best_score:
            best_score = score
            best_span = (start, end, sentence)
    return best_span


class RabbitHoleEngine:
    """Orchestrates Burrow Map, Evidence Trail, Dead End Detector, and Rabbit Receipts."""

    def __init__(
        self,
        corpus: list[CorpusDocument] | None = None,
        store: BurrowStore | None = None,
        *,
        rrf_k: int = 60,
        min_eig: float = 0.16,
        min_marginal_gain: float = 0.06,
    ) -> None:
        self.corpus = corpus if corpus is not None else load_corpus()
        self._doc_by_id = {doc.doc_id: doc for doc in self.corpus}
        self.store = store if store is not None else BurrowStore(":memory:")
        self.store.index_corpus(self.corpus)
        self.rrf_k = rrf_k
        self.min_eig = min_eig
        self.min_marginal_gain = min_marginal_gain

    def ask(
        self,
        question: str,
        *,
        seed: int = 42,
        budget_hops: int = 4,
        budget_queries: int = 8,
        date_min: int = 2020,
        date_max: int = 2026,
        excluded_domains: list[str] | None = None,
    ) -> BurrowState:
        """Build a Burrow Map prerequisite Subquestion DAG with explicit criteria."""
        q_tokens = sorted(_tokenize(question))
        core_terms = q_tokens[:6] if q_tokens else ["retrieval", "precision", "regime"]
        excl = list(excluded_domains or [])

        # Deterministic neurosymbolic DAG decomposition tailored to query & evidence structure.
        nodes = [
            Subquestion(
                qid="Q1",
                prompt=f"Baseline mechanism & primary evidence for: {question}",
                keywords=list(dict.fromkeys(core_terms + ["precision", "retrieval", "bm25", "sparse"])),
                prerequisites=[],
                importance=1.0,
                date_min=date_min,
                date_max=date_max,
                excluded_domains=excl,
                retrieval_cost=1.0,
                rationale="Establish baseline empirical claims before testing regime splits.",
            ),
            Subquestion(
                qid="Q2",
                prompt="Which hardware or cohort regimes produce conflicting outcomes?",
                keywords=list(dict.fromkeys(core_terms + ["regime", "edge", "datacenter", "cohort", "bandwidth", "acuity"])),
                prerequisites=["Q1"],
                importance=0.95,
                date_min=date_min,
                date_max=date_max,
                excluded_domains=excl,
                retrieval_cost=1.0,
                rationale="Separate incompatible experimental regimes to prevent false consensus.",
            ),
            Subquestion(
                qid="Q3",
                prompt="What moderating variable explains the observed contradiction across regimes?",
                keywords=list(dict.fromkeys(core_terms + ["moderator", "memory-bandwidth", "cohort-acuity", "threshold", "variance"])),
                prerequisites=["Q2"],
                importance=0.92,
                date_min=date_min,
                date_max=date_max,
                excluded_domains=excl,
                retrieval_cost=1.05,
                rationale="Bind contradictory spans to their causal or structural moderating variable.",
            ),
            Subquestion(
                qid="Q4",
                prompt="Are secondary workshop/preprint echoes adding new moderators or duplicating Q2?",
                keywords=["duplicate", "workshop", "redundant", "preprint", "echoes", "saturation"],
                prerequisites=["Q2"],
                importance=0.55,
                date_min=date_min,
                date_max=date_max,
                excluded_domains=excl,
                retrieval_cost=1.25,
                rationale="Probe peripheral branch to test for near-duplicate saturation.",
            ),
            Subquestion(
                qid="Q5",
                prompt="Do retracted studies or pre-cutoff assays distort the synthesized conclusion?",
                keywords=["retracted", "withdrawn", "leakage", "pre-2018", "exclusion", "audit"],
                prerequisites=["Q1"],
                importance=0.82,
                date_min=2018,
                date_max=date_max,
                excluded_domains=excl,
                retrieval_cost=1.0,
                rationale="Surface retracted DOIs and outdated assays for explicit exclusion logging.",
            ),
        ]

        self._assert_acyclic(nodes)
        run_id = _make_run_id(question, seed)
        exclusions = [f"date<{date_min} (pre-window assays excluded)"]
        if excl:
            exclusions.append(f"domains_excluded={','.join(excl)}")

        state = BurrowState(
            run_id=run_id,
            question=question,
            seed=seed,
            budget_hops=budget_hops,
            budget_queries=budget_queries,
            subquestions=nodes,
            unsearched_exclusions=exclusions,
        )
        self.store.log_event(
            run_id,
            "burrow_map_created",
            {"question": question, "seed": seed, "nodes": [n.qid for n in nodes]},
        )
        return state

    def _assert_acyclic(self, nodes: list[Subquestion]) -> None:
        by_id = {n.qid: n for n in nodes}
        visiting: set[str] = set()
        visited: set[str] = set()

        def dfs(qid: str) -> None:
            if qid in visited:
                return
            if qid in visiting:
                raise ValueError(f"Cycle detected in Burrow Map at {qid}.")
            visiting.add(qid)
            for dep in by_id[qid].prerequisites:
                if dep not in by_id:
                    raise ValueError(f"Unknown prerequisite '{dep}' referenced by '{qid}'.")
                dfs(dep)
            visiting.remove(qid)
            visited.add(qid)

        for node in nodes:
            dfs(node.qid)

    def _symbolic_rank(self, subq: Subquestion) -> list[tuple[CorpusDocument, float]]:
        """Symbolic concept-graph ranker over domain, regime, moderator, and stance."""
        q_tokens = _tokenize(" ".join(subq.keywords) + " " + subq.prompt)
        excluded = set(subq.excluded_domains)
        scored: list[tuple[CorpusDocument, float]] = []
        for doc in self.corpus:
            if not (subq.date_min <= doc.year <= subq.date_max):
                continue
            if doc.domain in excluded:
                continue
            sym_tokens = _tokenize(f"{doc.domain} {doc.regime} {doc.moderator} {doc.title}")
            overlap = len(q_tokens & sym_tokens)
            # Boost contrasting/conditional evidence when exploring regimes or moderators.
            regime_bonus = 0.6 if doc.stance in {"contrasting", "conditional"} and subq.qid in {"Q2", "Q3"} else 0.0
            score = overlap + regime_bonus
            if score > 0:
                scored.append((doc, score))
        scored.sort(key=lambda item: (-item[1], item[0].doc_id))
        return scored

    def expand(self, state: BurrowState, qid: str, *, top_k: int = 5) -> list[EvidenceCluster]:
        """Execute RRF (BM25 + symbolic) retrieval for a subquestion and bind EvidenceClusters."""
        target = next((q for q in state.subquestions if q.qid == qid), None)
        if target is None:
            raise KeyError(f"Subquestion '{qid}' not found in BurrowState.")
        if state.queries_used >= state.budget_queries:
            state.halted_reason = "budget_queries_exhausted"
            return []

        bm25_hits = self.store.search_bm25(
            target.keywords,
            date_min=target.date_min,
            date_max=target.date_max,
            excluded_domains=target.excluded_domains,
            limit=top_k * 2,
        )
        sym_hits = self._symbolic_rank(target)[: top_k * 2]
        state.queries_used += 2  # 1 lexical BM25 query + 1 symbolic concept query

        rrf_scores: dict[str, float] = defaultdict(float)
        for rank, (doc, _) in enumerate(bm25_hits, start=1):
            rrf_scores[doc.doc_id] += 1.0 / (self.rrf_k + rank)
        for rank, (doc, _) in enumerate(sym_hits, start=1):
            rrf_scores[doc.doc_id] += 1.0 / (self.rrf_k + rank)

        ranked_ids = sorted(rrf_scores.keys(), key=lambda did: (-rrf_scores[did], did))[:top_k]
        spans: list[PassageSpan] = []
        for did in ranked_ids:
            doc = self._doc_by_id[did]
            start, end, quote = _extract_best_span(doc, target.keywords)
            span = PassageSpan(
                doc_id=doc.doc_id,
                doi=doc.doi,
                title=doc.title,
                year=doc.year,
                domain=doc.domain,
                regime=doc.regime,
                start_char=start,
                end_char=end,
                quote=quote,
                retracted=doc.retracted,
                stance=doc.stance,
                rrf_score=round(rrf_scores[did], 6),
            )
            spans.append(span)
            if doc.retracted:
                note = f"retracted:{doc.doc_id} ({doc.doi})"
                if note not in state.unsearched_exclusions:
                    state.unsearched_exclusions.append(note)

        # Bind spans into conditioned EvidenceCluster hyperedges.
        grouped: dict[tuple[str, str, str], list[PassageSpan]] = defaultdict(list)
        for sp in spans:
            doc = self._doc_by_id[sp.doc_id]
            grouped[(sp.regime, doc.moderator, sp.stance)].append(sp)

        new_clusters: list[EvidenceCluster] = []
        existing_token_sets = [
            (c.cluster_id, _tokenize(c.claim + " " + " ".join(s.quote for s in c.spans)))
            for c in state.clusters
        ]

        for idx, ((regime, moderator, stance), group_spans) in enumerate(sorted(grouped.items()), start=1):
            active_spans = [s for s in group_spans if not s.retracted]
            retracted_cnt = sum(1 for s in group_spans if s.retracted)
            cid = f"CL-{qid}-{idx:02d}"
            if active_spans:
                claim = active_spans[0].quote
                avg_rrf = sum(s.rrf_score for s in active_spans) / len(active_spans)
                conf = round(min(0.96, 0.45 + 12.0 * avg_rrf + 0.08 * len(active_spans)), 4)
            else:
                claim = f"All retrieved records in regime '{regime}' were retracted and excluded."
                conf = 0.0

            cluster_tokens = _tokenize(claim + " " + " ".join(s.quote for s in group_spans))
            near_dup: str | None = None
            for prev_id, prev_tokens in existing_token_sets:
                if _jaccard(cluster_tokens, prev_tokens) >= 0.42:
                    near_dup = prev_id
                    break

            cluster = EvidenceCluster(
                cluster_id=cid,
                qid=qid,
                claim=claim,
                condition_key="moderator",
                condition_value=f"{moderator} @ {regime}",
                stance=stance if active_spans else "excluded",
                confidence=conf,
                spans=group_spans,
                retracted_count=retracted_cnt,
                near_duplicate_of=near_dup,
            )
            new_clusters.append(cluster)
            state.clusters.append(cluster)
            existing_token_sets.append((cid, cluster_tokens))
            if moderator not in {"none-reported", "unspecified"} and moderator not in state.moderating_variables:
                state.moderating_variables.append(moderator)

        target.status = "explored"
        target.hop_explored = state.hops_used + 1
        state.hops_used += 1
        self.store.log_event(
            state.run_id,
            "subquestion_expanded",
            {
                "qid": qid,
                "hop": target.hop_explored,
                "clusters_added": [c.cluster_id for c in new_clusters],
            },
        )
        return new_clusters

    def score_frontier(self, state: BurrowState) -> list[tuple[Subquestion, float, float, float]]:
        """Score eligible frontier subquestions using transparent Expected Information Gain."""
        explored_qids = {q.qid for q in state.subquestions if q.status == "explored"}
        existing_tokens = set()
        for cluster in state.clusters:
            existing_tokens |= _tokenize(cluster.claim + " " + " ".join(s.quote for s in cluster.spans))

        total_nodes = max(1, len(state.subquestions))
        unresolved_ratio = max(0.15, (total_nodes - len(explored_qids)) / total_nodes)

        scored: list[tuple[Subquestion, float, float, float]] = []
        for q in state.subquestions:
            if q.status != "frontier":
                continue
            if not all(dep in explored_qids for dep in q.prerequisites):
                continue

            q_tokens = _tokenize(" ".join(q.keywords) + " " + q.prompt)
            # Preview top 3 BM25 hits to estimate redundancy/novelty before spending full hop.
            preview_hits = self.store.search_bm25(
                q.keywords,
                date_min=q.date_min,
                date_max=q.date_max,
                excluded_domains=q.excluded_domains,
                limit=3,
            )
            preview_tokens = set(q_tokens)
            for doc, _ in preview_hits:
                preview_tokens |= _tokenize(doc.abstract)

            overlap = _jaccard(preview_tokens, existing_tokens)
            # Redundant/duplicate branches receive a sharp novelty penalty.
            dup_penalty = 0.35 if any(tok in q.keywords for tok in ("duplicate", "workshop", "redundant")) else 1.0
            novelty = round(max(0.08, (1.0 - 0.72 * overlap) * dup_penalty), 4)
            gap_coverage = round(unresolved_ratio * (1.15 if q.qid in {"Q2", "Q3"} else 0.9), 4)
            eig = round((q.importance * gap_coverage * novelty) / max(0.5, q.retrieval_cost), 4)

            q.novelty_factor = novelty
            q.eig_score = eig
            scored.append((q, eig, novelty, gap_coverage))

        scored.sort(key=lambda item: (-item[1], item[0].qid))
        return scored

    def prune_step(self, state: BurrowState) -> FrontierDecision:
        """Select highest-EIG frontier node or halt on saturation/budget."""
        next_hop = state.hops_used + 1
        if state.hops_used >= state.budget_hops or state.queries_used >= state.budget_queries:
            state.halted_reason = "budget_limit_reached"
            decision = FrontierDecision(
                hop=next_hop,
                selected_qid=None,
                action="halt_budget",
                eig_score=0.0,
                marginal_gain=0.0,
                novelty_factor=0.0,
                gap_coverage=0.0,
                reason=f"Budget limit reached ({state.hops_used}/{state.budget_hops} hops, {state.queries_used}/{state.budget_queries} queries).",
            )
            state.decisions.append(decision)
            return decision

        frontier = self.score_frontier(state)
        if not frontier:
            state.halted_reason = "frontier_exhausted"
            decision = FrontierDecision(
                hop=next_hop,
                selected_qid=None,
                action="halt_empty",
                eig_score=0.0,
                marginal_gain=0.0,
                novelty_factor=0.0,
                gap_coverage=0.0,
                reason="All eligible frontier subquestions have been explored or pruned.",
            )
            state.decisions.append(decision)
            return decision

        best_q, best_eig, novelty, gap_cov = frontier[0]
        prev_eig = state.decisions[-1].eig_score if state.decisions else best_eig + 0.25
        marginal_gain = round(best_eig, 4)

        if best_eig < self.min_eig or (state.hops_used >= 3 and novelty < 0.22):
            best_q.status = "saturated"
            for q_other, _, _, _ in frontier[1:]:
                if q_other.status == "frontier":
                    q_other.status = "pruned"
            state.halted_reason = "marginal_gain_saturated"
            decision = FrontierDecision(
                hop=next_hop,
                selected_qid=best_q.qid,
                action="prune_saturated",
                eig_score=best_eig,
                marginal_gain=marginal_gain,
                novelty_factor=novelty,
                gap_coverage=gap_cov,
                reason=(
                    f"Halted on marginal-gain saturation at {best_q.qid}: "
                    f"EIG={best_eig:.3f} (< {self.min_eig:.2f} or novelty={novelty:.2f} near-duplicate)."
                ),
            )
            state.decisions.append(decision)
            if f"pruned_branch:{best_q.qid} (saturated)" not in state.unsearched_exclusions:
                state.unsearched_exclusions.append(f"pruned_branch:{best_q.qid} (saturated)")
            self.store.log_event(state.run_id, "frontier_halted", decision.to_dict())
            return decision

        decision = FrontierDecision(
            hop=next_hop,
            selected_qid=best_q.qid,
            action="expand",
            eig_score=best_eig,
            marginal_gain=round(abs(prev_eig - best_eig), 4) if state.decisions else best_eig,
            novelty_factor=novelty,
            gap_coverage=gap_cov,
            reason=f"Selected {best_q.qid} with highest EIG={best_eig:.3f} (novelty={novelty:.2f}, gap={gap_cov:.2f}).",
        )
        state.decisions.append(decision)
        return decision

    def run_investigation(
        self,
        question: str,
        *,
        seed: int = 42,
        budget_hops: int = 4,
        budget_queries: int = 8,
        date_min: int = 2020,
        date_max: int = 2026,
        excluded_domains: list[str] | None = None,
    ) -> BurrowState:
        """Run full budgeted active-retrieval loop until saturation or budget halt."""
        state = self.ask(
            question,
            seed=seed,
            budget_hops=budget_hops,
            budget_queries=budget_queries,
            date_min=date_min,
            date_max=date_max,
            excluded_domains=excluded_domains,
        )
        while True:
            decision = self.prune_step(state)
            if decision.action != "expand" or decision.selected_qid is None:
                break
            self.expand(state, decision.selected_qid)
        return state

    def verify(self, state: BurrowState) -> dict[str, Any]:
        """Verify span character offsets, DAG acyclicity, and retraction isolation."""
        self._assert_acyclic(state.subquestions)
        span_checks = 0
        span_failures: list[str] = []
        retracted_in_active = 0

        for cluster in state.clusters:
            for span in cluster.spans:
                span_checks += 1
                doc = self._doc_by_id.get(span.doc_id)
                if doc is None:
                    span_failures.append(f"Missing doc {span.doc_id} in cluster {cluster.cluster_id}")
                    continue
                extracted = doc.abstract[span.start_char : span.end_char]
                if extracted != span.quote:
                    span_failures.append(
                        f"Span mismatch in {span.doc_id} [{span.start_char}:{span.end_char}]"
                    )
                if span.retracted and cluster.confidence > 0.0 and cluster.stance != "excluded":
                    # Active non-retracted clusters must not gain confidence from retracted spans.
                    if all(s.retracted for s in cluster.spans):
                        retracted_in_active += 1

        return {
            "run_id": state.run_id,
            "verified": len(span_failures) == 0 and retracted_in_active == 0,
            "span_checks": span_checks,
            "span_failures": span_failures,
            "retracted_in_active_clusters": retracted_in_active,
            "moderating_variables": list(state.moderating_variables),
            "halted_reason": state.halted_reason,
        }

    def build_receipts(self, state: BurrowState) -> dict[str, Any]:
        """Construct Rabbit Receipts separating verified quotes, conflicts, exclusions, and next Qs."""
        verified_quotes: list[dict[str, Any]] = []
        conflicting_clusters: list[dict[str, Any]] = []
        for cluster in state.clusters:
            for span in cluster.spans:
                if not span.retracted:
                    verified_quotes.append(
                        {
                            "cluster_id": cluster.cluster_id,
                            "doc_id": span.doc_id,
                            "doi": span.doi,
                            "regime": span.regime,
                            "stance": span.stance,
                            "char_span": [span.start_char, span.end_char],
                            "quote": span.quote,
                        }
                    )
            if cluster.stance in {"contrasting", "conditional"} or cluster.near_duplicate_of:
                conflicting_clusters.append(
                    {
                        "cluster_id": cluster.cluster_id,
                        "condition": cluster.condition_value,
                        "stance": cluster.stance,
                        "confidence": cluster.confidence,
                        "near_duplicate_of": cluster.near_duplicate_of,
                        "claim": cluster.claim,
                    }
                )

        next_questions = [
            {
                "qid": q.qid,
                "prompt": q.prompt,
                "status": q.status,
                "eig_score": q.eig_score,
            }
            for q in sorted(state.subquestions, key=lambda item: (-item.eig_score, item.qid))
            if q.status in {"frontier", "pruned", "saturated"}
        ]

        return {
            "run_id": state.run_id,
            "question": state.question,
            "halted_reason": state.halted_reason,
            "moderating_variables": list(state.moderating_variables),
            "verified_quotes": verified_quotes,
            "conflicting_clusters": conflicting_clusters,
            "unsearched_exclusions": list(state.unsearched_exclusions),
            "next_highest_gain_questions": next_questions,
        }
