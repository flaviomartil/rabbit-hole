"""Stdio MCP 2026 JSON-RPC 2.0 server for Rabbit Hole."""

from __future__ import annotations

import json
import sys
from typing import Any

from . import __version__
from .engine import RabbitHoleEngine
from .reports import render_report

PROTOCOL_VERSION = "2025-11-25"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "rabbit_doctor",
        "description": "Check Rabbit Hole corpus, SQLite FTS5 index, and safety policy status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "rabbit_demo",
        "description": "Run the 24-abstract interdisciplinary benchmark investigation and return Rabbit Receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["json", "jsonld", "markdown", "html"], "default": "json"}
            },
        },
    },
    {
        "name": "rabbit_ask",
        "description": "Decompose a research question into a Burrow Map prerequisite Subquestion DAG.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "budget_hops": {"type": "integer", "default": 4},
                "budget_queries": {"type": "integer", "default": 8},
            },
            "required": ["question"],
        },
    },
    {
        "name": "rabbit_trace",
        "description": "Run budgeted RRF retrieval, span anchoring, and EvidenceCluster binding for a question.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "budget_hops": {"type": "integer", "default": 4},
            },
            "required": ["question"],
        },
    },
    {
        "name": "rabbit_prune",
        "description": "Score frontier subquestions by Expected Information Gain and detect saturated branches.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
            },
            "required": ["question"],
        },
    },
    {
        "name": "rabbit_verify",
        "description": "Verify exact character-span offsets, DAG acyclicity, and retraction isolation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
            },
            "required": ["question"],
        },
    },
    {
        "name": "rabbit_export",
        "description": "Export Rabbit Receipts in json, jsonld, markdown, or html format.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "format": {"type": "string", "enum": ["json", "jsonld", "markdown", "html"], "default": "jsonld"},
            },
            "required": ["question"],
        },
    },
]


def _handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    engine = RabbitHoleEngine()
    default_q = (
        "Does sparse neurosymbolic retrieval improve factual precision without latency "
        "regression across hardware and clinical cohort regimes?"
    )
    question = str(args.get("question") or default_q)

    if name == "rabbit_doctor":
        payload = {
            "status": "ok",
            "version": __version__,
            "corpus_docs": len(engine.corpus),
            "fts5_available": engine.store._fts5_available,
            "read_only_default": True,
        }
        return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}

    if name == "rabbit_demo":
        fmt = str(args.get("format", "json"))
        state = engine.run_investigation(default_q)
        return {"content": [{"type": "text", "text": render_report(engine, state, fmt=fmt, no_color=True)}]}

    if name == "rabbit_ask":
        state = engine.ask(
            question,
            budget_hops=int(args.get("budget_hops", 4)),
            budget_queries=int(args.get("budget_queries", 8)),
        )
        return {"content": [{"type": "text", "text": json.dumps(state.to_dict(), indent=2)}]}

    if name == "rabbit_trace":
        state = engine.run_investigation(question, budget_hops=int(args.get("budget_hops", 4)))
        return {"content": [{"type": "text", "text": json.dumps(state.to_dict(), indent=2)}]}

    if name == "rabbit_prune":
        state = engine.ask(question)
        engine.expand(state, "Q1")
        engine.expand(state, "Q2")
        scored = [
            {"qid": q.qid, "eig_score": eig, "novelty": nov, "gap_coverage": gap}
            for q, eig, nov, gap in engine.score_frontier(state)
        ]
        return {"content": [{"type": "text", "text": json.dumps({"frontier": scored}, indent=2)}]}

    if name == "rabbit_verify":
        state = engine.run_investigation(question)
        return {"content": [{"type": "text", "text": json.dumps(engine.verify(state), indent=2)}]}

    if name == "rabbit_export":
        fmt = str(args.get("format", "jsonld"))
        state = engine.run_investigation(question)
        return {"content": [{"type": "text", "text": render_report(engine, state, fmt=fmt, no_color=True)}]}

    raise ValueError(f"Unknown tool: {name}")


def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request and return response (or None for notifications)."""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "rabbit-hole", "version": __version__},
        }
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        try:
            tool_name = str(params.get("name", ""))
            tool_args = params.get("arguments") or {}
            result = _handle_tool_call(tool_name, tool_args)
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> int:
    """Run stdio JSON-RPC loop supporting line-delimited JSON."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        if line.lower().startswith("content-length:"):
            # Skip LSP/MCP header lines and blank separator if framed.
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_jsonrpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
