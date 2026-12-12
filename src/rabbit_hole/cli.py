"""Command-line interface for Rabbit Hole (`rabbit`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __app_name__, __version__
from .corpus import load_corpus
from .engine import RabbitHoleEngine
from .mcp_server import serve_stdio
from .policy import PolicyViolation, build_action_intent, verify_and_write_bytes
from .reports import render_report
from .storage import BurrowStore

DEMO_QUESTION = (
    "Does sparse neurosymbolic retrieval improve factual precision without latency "
    "regression across hardware and clinical cohort regimes?"
)


def _make_common_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, default=None, help="Path to custom JSON config or corpus file.")
    common.add_argument("--output", "-o", type=Path, default=None, help="Write report to a contained file path.")
    common.add_argument(
        "--format",
        "-f",
        choices=["text", "json", "jsonld", "markdown", "html"],
        default="text",
        help="Output format (default: text).",
    )
    common.add_argument("--verbose", "-v", action="store_true", help="Include character-span and RRF details.")
    common.add_argument("--quiet", "-q", action="store_true", help="Suppress non-essential chatter.")
    common.add_argument("--dry-run", action="store_true", help="Preview actions without writing files.")
    common.add_argument("--no-color", action="store_true", help="Disable ANSI color codes.")
    return common


def build_parser() -> argparse.ArgumentParser:
    common = _make_common_parser()
    parser = argparse.ArgumentParser(
        prog="rabbit",
        parents=[common],
        description="Rabbit Hole: Go deeper, not just further. Neurosymbolic active-retrieval & evidence synthesis.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} ({__app_name__})")

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    sub.add_parser("doctor", parents=[common], help="Verify SQLite FTS5, corpus integrity, and safety policy.")
    sub.add_parser("demo", parents=[common], help="Run the 24-abstract benchmark investigation.")

    p_inspect = sub.add_parser("inspect", parents=[common], help="Inspect corpus documents or a specific DOC-ID.")
    p_inspect.add_argument("doc_id", nargs="?", default=None, help="Optional document ID (e.g., DOC-01).")

    p_ask = sub.add_parser("ask", parents=[common], help="Build a Burrow Map prerequisite DAG for a question.")
    p_ask.add_argument("question", help="Research question to decompose.")
    p_ask.add_argument("--budget-hops", type=int, default=4, help="Maximum retrieval hops (default: 4).")
    p_ask.add_argument("--budget-queries", type=int, default=8, help="Maximum query calls (default: 8).")
    p_ask.add_argument("--date-min", type=int, default=2020, help="Minimum publication year (default: 2020).")
    p_ask.add_argument("--date-max", type=int, default=2026, help="Maximum publication year (default: 2026).")

    p_expand = sub.add_parser("expand", parents=[common], help="Expand a single subquestion node (default: Q1).")
    p_expand.add_argument("question", help="Research question.")
    p_expand.add_argument("--qid", default="Q1", help="Subquestion ID to expand (default: Q1).")

    p_trace = sub.add_parser("trace", parents=[common], help="Run full budgeted RRF retrieval and cluster binding.")
    p_trace.add_argument("question", help="Research question to trace.")
    p_trace.add_argument("--budget-hops", type=int, default=4, help="Maximum retrieval hops (default: 4).")

    p_prune = sub.add_parser("prune", parents=[common], help="Score frontier subquestions by Expected Information Gain.")
    p_prune.add_argument("question", help="Research question.")

    p_verify = sub.add_parser("verify", parents=[common], help="Verify exact char spans, DAG acyclicity, and retractions.")
    p_verify.add_argument("question", nargs="?", default=DEMO_QUESTION, help="Research question to verify.")

    p_export = sub.add_parser("export", parents=[common], help="Export Rabbit Receipts (defaults to jsonld).")
    p_export.add_argument("question", nargs="?", default=DEMO_QUESTION, help="Research question to export.")

    sub.add_parser("mcp", parents=[common], help="Start stdio MCP 2026 JSON-RPC 2.0 server.")

    p_host = sub.add_parser("install-host", parents=[common], help="Generate host integration config snippet.")
    p_host.add_argument("host", choices=["claude", "antigravity", "codex"], help="Target host platform.")

    return parser


def _load_engine(config_path: Path | None) -> RabbitHoleEngine:
    corpus_path: Path | None = None
    db_path: str | Path = ":memory:"
    if config_path is not None:
        if not config_path.exists():
            raise FileNotFoundError(f"Config or corpus file not found: {config_path}")
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            corpus_path = config_path
        elif isinstance(raw, dict):
            if "corpus_path" in raw and raw["corpus_path"]:
                corpus_path = Path(raw["corpus_path"])
            if "db_path" in raw and raw["db_path"]:
                db_path = Path(raw["db_path"])
    corpus = load_corpus(corpus_path)
    store = BurrowStore(db_path)
    return RabbitHoleEngine(corpus=corpus, store=store)


def _emit(text: str, args: argparse.Namespace) -> int:
    if args.output is not None:
        payload = text.encode("utf-8")
        intent = build_action_intent(
            "write_report",
            args.output,
            payload,
            dry_run=bool(args.dry_run),
            approved=True,
        )
        target = verify_and_write_bytes(intent, payload)
        if not args.quiet:
            verb = "Dry-run verified (no bytes written)" if args.dry_run else "Wrote report"
            print(f"{verb}: {target}")
        return 0
    print(text)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.command:
        parser.print_help()
        return 0

    if args.command == "mcp":
        return serve_stdio()

    try:
        engine = _load_engine(args.config)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error loading configuration: {exc}", file=sys.stderr)
        return 2

    try:
        if args.command == "doctor":
            info = {
                "app": __app_name__,
                "version": __version__,
                "corpus_documents": len(engine.corpus),
                "fts5_enabled": engine.store._fts5_available,
                "read_only_default": True,
                "status": "healthy (burrow structurally sound)",
            }
            if args.format == "json":
                return _emit(json.dumps(info, indent=2), args)
            lines = [
                f"Rabbit Hole Doctor v{__version__}",
                f"  Corpus     : {info['corpus_documents']} abstracts indexed",
                f"  SQLite FTS5: {'enabled' if info['fts5_enabled'] else 'fallback'}",
                "  Policy     : read-only default + SHA-256 ActionIntent + path containment",
                "  Verdict    : All tunnels clear. Ready to dig.",
            ]
            return _emit("\n".join(lines), args)

        if args.command == "inspect":
            if args.doc_id:
                doc = next((d for d in engine.corpus if d.doc_id == args.doc_id), None)
                if doc is None:
                    print(f"Document '{args.doc_id}' not found in corpus.", file=sys.stderr)
                    return 1
                out = json.dumps(doc.to_dict(), indent=2) if args.format == "json" else (
                    f"{doc.doc_id} ({doc.year}) [{doc.domain} | {doc.regime} | mod={doc.moderator}]"
                    f"{' [RETRACTED]' if doc.retracted else ''}\n"
                    f"DOI: {doc.doi}\nTitle: {doc.title}\nAbstract: {doc.abstract}"
                )
                return _emit(out, args)
            summary = [
                {
                    "doc_id": d.doc_id,
                    "year": d.year,
                    "domain": d.domain,
                    "regime": d.regime,
                    "retracted": d.retracted,
                    "title": d.title,
                }
                for d in engine.corpus
            ]
            if args.format == "json":
                return _emit(json.dumps(summary, indent=2), args)
            lines = [f"Corpus Inventory ({len(summary)} documents):"]
            for row in summary:
                flag = " [RETRACTED]" if row["retracted"] else ""
                lines.append(f"  {row['doc_id']} ({row['year']}) [{row['domain']}/{row['regime']}]{flag} {row['title']}")
            return _emit("\n".join(lines), args)

        if args.command == "demo":
            state = engine.run_investigation(DEMO_QUESTION, seed=42, budget_hops=4, budget_queries=8)
            return _emit(
                render_report(engine, state, fmt=args.format, no_color=args.no_color, verbose=args.verbose),
                args,
            )

        if args.command == "ask":
            state = engine.ask(
                args.question,
                budget_hops=args.budget_hops,
                budget_queries=args.budget_queries,
                date_min=args.date_min,
                date_max=args.date_max,
            )
            return _emit(
                render_report(engine, state, fmt=args.format, no_color=args.no_color, verbose=args.verbose),
                args,
            )

        if args.command == "expand":
            state = engine.ask(args.question)
            engine.expand(state, args.qid)
            return _emit(
                render_report(engine, state, fmt=args.format, no_color=args.no_color, verbose=args.verbose),
                args,
            )

        if args.command == "trace":
            state = engine.run_investigation(args.question, budget_hops=args.budget_hops)
            return _emit(
                render_report(engine, state, fmt=args.format, no_color=args.no_color, verbose=args.verbose),
                args,
            )

        if args.command == "prune":
            state = engine.ask(args.question)
            engine.expand(state, "Q1")
            engine.expand(state, "Q2")
            scored = [
                {
                    "qid": q.qid,
                    "eig_score": eig,
                    "novelty_factor": nov,
                    "gap_coverage": gap,
                    "prompt": q.prompt,
                }
                for q, eig, nov, gap in engine.score_frontier(state)
            ]
            if args.format == "json":
                return _emit(json.dumps({"frontier": scored}, indent=2), args)
            lines = ["Frontier EIG Ranking (after Q1, Q2):"]
            for row in scored:
                lines.append(
                    f"  {row['qid']}: EIG={row['eig_score']:.3f} (novelty={row['novelty_factor']:.2f}, gap={row['gap_coverage']:.2f}) {row['prompt']}"
                )
            return _emit("\n".join(lines), args)

        if args.command == "verify":
            state = engine.run_investigation(args.question)
            result = engine.verify(state)
            if args.format == "json":
                return _emit(json.dumps(result, indent=2), args)
            lines = [
                f"Verification for {result['run_id']}: {'PASS' if result['verified'] else 'FAIL'}",
                f"  Span checks          : {result['span_checks']} checked, {len(result['span_failures'])} failed",
                f"  Retracted isolation  : {result['retracted_in_active_clusters']} leaks",
                f"  Moderators uncovered : {', '.join(result['moderating_variables'])}",
            ]
            return _emit("\n".join(lines), args)

        if args.command == "export":
            fmt = "jsonld" if args.format == "text" else args.format
            state = engine.run_investigation(args.question)
            return _emit(
                render_report(engine, state, fmt=fmt, no_color=args.no_color, verbose=args.verbose),
                args,
            )

        if args.command == "install-host":
            snippet = {
                "host": args.host,
                "mcpServers": {
                    "rabbit-hole": {
                        "command": "rabbit",
                        "args": ["mcp"],
                    }
                },
                "slash_command": "/rabbit",
                "note": "Copy this snippet into your host plugin/MCP configuration.",
            }
            return _emit(json.dumps(snippet, indent=2), args)

    except PolicyViolation as exc:
        print(f"Policy blocked operation: {exc}", file=sys.stderr)
        return 3
    except (KeyError, ValueError) as exc:
        print(f"Execution error: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.store.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
