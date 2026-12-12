"""Formatters for Rabbit Hole: terminal text, JSON, JSON-LD, Markdown, and HTML Dossier."""

from __future__ import annotations

import html
import json
from typing import Any

from .engine import RabbitHoleEngine
from .models import BurrowState
from .storage import export_jsonld


def _ansi(code: str, text: str, no_color: bool) -> str:
    if no_color:
        return text
    return f"\033[{code}m{text}\033[0m"


def format_text(
    state: BurrowState,
    receipts: dict[str, Any],
    *,
    no_color: bool = False,
    verbose: bool = False,
) -> str:
    """Render quirky, dry, intelligent terminal summary."""
    lines: list[str] = []
    hdr = _ansi("1;35", f"RABBIT HOLE // {state.run_id}", no_color)
    lines.append(hdr)
    lines.append(_ansi("2", "Go deeper, not just further. (Unlike most literature reviews.)", no_color))
    lines.append(f"Question : {state.question}")
    lines.append(
        f"Budget   : {state.hops_used}/{state.budget_hops} hops | "
        f"{state.queries_used}/{state.budget_queries} queries | "
        f"Halt: {_ansi('36', state.halted_reason, no_color)}"
    )
    mods = ", ".join(state.moderating_variables) if state.moderating_variables else "none surfaced"
    lines.append(f"Moderators: {_ansi('33', mods, no_color)}")
    lines.append("")

    lines.append(_ansi("1;36", "[Burrow Map DAG]", no_color))
    for q in state.subquestions:
        deps = ",".join(q.prerequisites) if q.prerequisites else "root"
        tag = f"[{q.status.upper():9s}]"
        if not no_color:
            color = "32" if q.status == "explored" else ("33" if q.status == "saturated" else "31")
            tag = _ansi(color, tag, False)
        lines.append(
            f"  {q.qid} {tag} (deps={deps}, EIG={q.eig_score:.3f}, novelty={q.novelty_factor:.2f}) {q.prompt}"
        )

    lines.append("")
    lines.append(_ansi("1;36", "[Evidence Clusters]", no_color))
    for c in state.clusters:
        dup_note = f" [near-dup of {c.near_duplicate_of}]" if c.near_duplicate_of else ""
        ret_note = f" [retracted_excluded={c.retracted_count}]" if c.retracted_count else ""
        lines.append(
            f"  {c.cluster_id} ({c.stance}, conf={c.confidence:.2f}, {c.condition_value}){dup_note}{ret_note}"
        )
        lines.append(f"    -> {c.claim}")
        if verbose:
            for sp in c.spans:
                flag = " [RETRACTED]" if sp.retracted else ""
                lines.append(
                    f"       span {sp.doc_id} [{sp.start_char}:{sp.end_char}] "
                    f"doi:{sp.doi} rrf={sp.rrf_score:.4f}{flag}"
                )

    lines.append("")
    lines.append(_ansi("1;36", "[Dead End Detector & Decisions]", no_color))
    for d in state.decisions:
        lines.append(f"  Hop {d.hop}: {d.action} -> {d.reason}")

    lines.append("")
    lines.append(_ansi("1;36", "[Unsearched Exclusions]", no_color))
    for ex in receipts["unsearched_exclusions"]:
        lines.append(f"  - {ex}")

    lines.append("")
    lines.append(_ansi("1;36", "[Next Highest-Gain Questions]", no_color))
    if receipts["next_highest_gain_questions"]:
        for nq in receipts["next_highest_gain_questions"]:
            lines.append(f"  - {nq['qid']} (status={nq['status']}, EIG={nq['eig_score']:.3f}): {nq['prompt']}")
    else:
        lines.append("  - None remaining. You actually reached the bottom of the burrow.")

    return "\n".join(lines)


def format_markdown(state: BurrowState, receipts: dict[str, Any]) -> str:
    """Render Rabbit Receipts as clean Markdown."""
    lines = [
        f"# Rabbit Hole Receipts: `{state.run_id}`",
        "",
        f"> **Question:** {state.question}",
        f"> **Budget:** {state.hops_used}/{state.budget_hops} hops, {state.queries_used}/{state.budget_queries} queries | **Halted:** `{state.halted_reason}`",
        f"> **Moderating Variables:** {', '.join(state.moderating_variables) or 'None'}",
        "",
        "## Burrow Map (Prerequisite DAG)",
        "| QID | Prerequisites | Status | EIG | Novelty | Prompt |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for q in state.subquestions:
        deps = ", ".join(q.prerequisites) or "root"
        lines.append(
            f"| {q.qid} | {deps} | {q.status} | {q.eig_score:.3f} | {q.novelty_factor:.2f} | {q.prompt} |"
        )

    lines.extend(["", "## Verified Quotes & Conditioned Clusters"])
    for c in state.clusters:
        lines.append(
            f"- **{c.cluster_id}** (`{c.stance}`, conf `{c.confidence:.2f}`, `{c.condition_value}`): {c.claim}"
        )
        for sp in c.spans:
            badge = "RETRACTED" if sp.retracted else "VERIFIED"
            lines.append(
                f"  - [{badge}] `{sp.doc_id}` (`{sp.doi}`, chars `{sp.start_char}:{sp.end_char}`): \"{sp.quote}\""
            )

    lines.extend(["", "## Unsearched Exclusions"])
    for ex in receipts["unsearched_exclusions"]:
        lines.append(f"- {ex}")

    lines.extend(["", "## Next Highest-Gain Questions"])
    for nq in receipts["next_highest_gain_questions"]:
        lines.append(f"- **{nq['qid']}** (`{nq['status']}`, EIG `{nq['eig_score']:.3f}`): {nq['prompt']}")
    return "\n".join(lines)


def format_html_dossier(state: BurrowState, receipts: dict[str, Any]) -> str:
    """Render dark-mode interactive HTML Burrow Frontier & Receipt Dossier."""
    esc = html.escape
    dag_cards = []
    for q in state.subquestions:
        deps = ", ".join(q.prerequisites) if q.prerequisites else "root"
        bar_w = min(100, int(q.eig_score * 100))
        status_cls = esc(q.status)
        dag_cards.append(
            f"""
            <div class="node-card status-{status_cls}">
              <div class="node-head">
                <span class="qid">{esc(q.qid)}</span>
                <span class="badge badge-{status_cls}">{esc(q.status)}</span>
              </div>
              <div class="node-prompt">{esc(q.prompt)}</div>
              <div class="node-meta">Deps: {esc(deps)} | EIG: {q.eig_score:.3f} | Novelty: {q.novelty_factor:.2f}</div>
              <div class="eig-track"><div class="eig-fill" style="width:{bar_w}%"></div></div>
            </div>
            """
        )

    cluster_cards = []
    for c in state.clusters:
        stance_cls = esc(c.stance)
        span_rows = []
        for sp in c.spans:
            ret_badge = '<span class="badge badge-retracted">RETRACTED</span>' if sp.retracted else '<span class="badge badge-verified">VERIFIED</span>'
            span_rows.append(
                f"""
                <div class="span-item">
                  <div class="span-meta">{ret_badge} <strong>{esc(sp.doc_id)}</strong> &middot; {esc(sp.doi)} &middot; chars <code>[{sp.start_char}:{sp.end_char}]</code> &middot; RRF {sp.rrf_score:.4f}</div>
                  <div class="span-quote">&ldquo;{esc(sp.quote)}&rdquo;</div>
                </div>
                """
            )
        dup_html = f'<span class="badge badge-dup">near-dup of {esc(c.near_duplicate_of)}</span>' if c.near_duplicate_of else ""
        cluster_cards.append(
            f"""
            <div class="cluster-card" data-stance="{stance_cls}">
              <div class="cluster-head">
                <span class="cid">{esc(c.cluster_id)}</span>
                <span class="badge badge-{stance_cls}">{esc(c.stance)}</span>
                <span class="badge badge-cond">{esc(c.condition_value)}</span>
                {dup_html}
                <span class="conf">conf {c.confidence:.2f}</span>
              </div>
              <p class="cluster-claim">{esc(c.claim)}</p>
              <div class="spans">{''.join(span_rows)}</div>
            </div>
            """
        )

    decisions_html = "".join(
        f"<li><strong>Hop {d.hop} ({esc(d.action)}):</strong> {esc(d.reason)}</li>"
        for d in state.decisions
    )
    exclusions_html = "".join(f"<li>{esc(x)}</li>" for x in receipts["unsearched_exclusions"])
    mods_html = "".join(
        f'<span class="badge badge-mod">{esc(m)}</span>' for m in state.moderating_variables
    ) or '<span class="badge">none</span>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Rabbit Hole // Burrow Frontier &amp; Receipt Dossier</title>
<style>
  :root {{
    --bg: #0f0d1a;
    --panel: #19162a;
    --panel-alt: #211d36;
    --border: #322c4f;
    --text: #f3efe6;
    --muted: #a79fc2;
    --violet: #9d7cff;
    --turquoise: #38e2d0;
    --sand: #f0d7a7;
    --red: #ff6b81;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px;
    background: radial-gradient(circle at top right, #1e1838, var(--bg) 55%);
    color: var(--text);
    font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  header {{
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 14px; padding: 22px 26px; margin-bottom: 20px;
  }}
  .eyebrow {{ color: var(--turquoise); font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; font-weight: 700; }}
  h1 {{ margin: 6px 0 4px; font-size: 26px; color: var(--sand); }}
  .tagline {{ color: var(--muted); font-style: italic; margin: 0 0 14px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-top: 14px; }}
  .kpi {{ background: var(--panel-alt); border: 1px solid var(--border); border-radius: 10px; padding: 12px; }}
  .kpi-label {{ font-size: 11px; color: var(--muted); text-transform: uppercase; }}
  .kpi-val {{ font-size: 20px; font-weight: 700; color: var(--turquoise); margin-top: 2px; }}
  h2 {{ font-size: 18px; color: var(--violet); margin: 22px 0 10px; }}
  .dag-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }}
  .node-card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }}
  .node-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
  .qid, .cid {{ font-weight: 700; color: var(--sand); }}
  .node-prompt {{ font-size: 13px; margin-bottom: 8px; }}
  .node-meta {{ font-size: 11px; color: var(--muted); margin-bottom: 8px; }}
  .eig-track {{ height: 6px; background: #100e1c; border-radius: 99px; overflow: hidden; }}
  .eig-fill {{ height: 100%; background: linear-gradient(90deg, var(--violet), var(--turquoise)); }}
  .filters {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }}
  .filter-btn {{
    background: var(--panel-alt); color: var(--text); border: 1px solid var(--border);
    border-radius: 99px; padding: 6px 14px; cursor: pointer; font-size: 12px;
  }}
  .filter-btn.active {{ border-color: var(--turquoise); color: var(--turquoise); }}
  .cluster-card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 12px; }}
  .cluster-head {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; }}
  .conf {{ margin-left: auto; font-size: 12px; color: var(--turquoise); font-weight: 600; }}
  .cluster-claim {{ margin: 6px 0 12px; color: var(--text); }}
  .span-item {{ background: var(--panel-alt); border-left: 3px solid var(--violet); padding: 10px 12px; border-radius: 6px; margin-top: 8px; }}
  .span-meta {{ font-size: 12px; color: var(--muted); margin-bottom: 4px; }}
  .span-quote {{ font-size: 13px; color: var(--sand); }}
  .badge {{ font-size: 11px; padding: 2px 8px; border-radius: 99px; background: #2a2442; color: var(--text); border: 1px solid var(--border); }}
  .badge-explored, .badge-supporting, .badge-verified {{ border-color: var(--turquoise); color: var(--turquoise); }}
  .badge-contrasting, .badge-retracted {{ border-color: var(--red); color: var(--red); }}
  .badge-conditional, .badge-saturated, .badge-mod {{ border-color: var(--sand); color: var(--sand); }}
  .badge-cond {{ border-color: var(--violet); color: var(--violet); }}
  .two-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }}
  .panel-box {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
  ul {{ margin: 8px 0 0; padding-left: 18px; font-size: 13px; color: var(--muted); }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="eyebrow">Rabbit Hole // Burrow Frontier &amp; Receipt Dossier</div>
    <h1>{esc(state.question)}</h1>
    <p class="tagline">Go deeper, not just further. Run ID: <code>{esc(state.run_id)}</code></p>
    <div>Moderating Variables: {mods_html}</div>
    <div class="kpis">
      <div class="kpi"><div class="kpi-label">Hops Used</div><div class="kpi-val">{state.hops_used} / {state.budget_hops}</div></div>
      <div class="kpi"><div class="kpi-label">Queries Used</div><div class="kpi-val">{state.queries_used} / {state.budget_queries}</div></div>
      <div class="kpi"><div class="kpi-label">Evidence Clusters</div><div class="kpi-val">{len(state.clusters)}</div></div>
      <div class="kpi"><div class="kpi-label">Halt Reason</div><div class="kpi-val" style="font-size:15px">{esc(state.halted_reason)}</div></div>
    </div>
  </header>

  <h2>Burrow Map (Prerequisite DAG &amp; Expected Information Gain)</h2>
  <div class="dag-grid">{''.join(dag_cards)}</div>

  <h2>Conditioned Evidence Clusters</h2>
  <div class="filters">
    <button class="filter-btn active" onclick="filterClusters('all', this)">All</button>
    <button class="filter-btn" onclick="filterClusters('supporting', this)">Supporting</button>
    <button class="filter-btn" onclick="filterClusters('contrasting', this)">Contrasting</button>
    <button class="filter-btn" onclick="filterClusters('conditional', this)">Conditional</button>
    <button class="filter-btn" onclick="filterClusters('excluded', this)">Retracted / Excluded</button>
  </div>
  <div id="clusters">{''.join(cluster_cards)}</div>

  <div class="two-col">
    <div class="panel-box">
      <h2 style="margin-top:0">Dead End Detector Log</h2>
      <ul>{decisions_html}</ul>
    </div>
    <div class="panel-box">
      <h2 style="margin-top:0">Unsearched Exclusions</h2>
      <ul>{exclusions_html}</ul>
    </div>
  </div>
</div>
<script>
function filterClusters(stance, btn) {{
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.cluster-card').forEach(card => {{
    card.style.display = (stance === 'all' || card.dataset.stance === stance) ? 'block' : 'none';
  }});
}}
</script>
</body>
</html>
"""


def render_report(
    engine: RabbitHoleEngine,
    state: BurrowState,
    *,
    fmt: str = "text",
    no_color: bool = False,
    verbose: bool = False,
) -> str:
    """Unified report dispatcher for all supported formats."""
    receipts = engine.build_receipts(state)
    if fmt == "json":
        return json.dumps({"state": state.to_dict(), "receipts": receipts}, indent=2, ensure_ascii=False)
    if fmt == "jsonld":
        return json.dumps(export_jsonld(state), indent=2, ensure_ascii=False)
    if fmt == "markdown":
        return format_markdown(state, receipts)
    if fmt == "html":
        return format_html_dossier(state, receipts)
    return format_text(state, receipts, no_color=no_color, verbose=verbose)
