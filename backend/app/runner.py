"""Execution engine: forwards tools/call to upstream MCP servers.

The shape of an MCP tools/call request and response is JSON-RPC 2.0 with the
standard MCP envelope. The runner pipes the previous node's result.content
into the next node's arguments under the key 'input' (so a node that takes
a generic 'input' arg gets the prior step's output verbatim).
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from app.schema import Node, Workflow, topological_order


@dataclass
class NodeResult:
    node_id: str
    status: str  # 'ok' | 'error'
    output: Any
    latency_ms: int
    error: str | None = None


def _build_arguments(node: Node, predecessor_output: Any) -> dict[str, Any]:
    args = dict(node.data.arguments)
    if predecessor_output is not None and "input" not in args:
        args["input"] = predecessor_output
    return args


def _extract_content(rpc_response: dict) -> Any:
    """Pull a usable value out of an MCP tools/call response.

    MCP returns: {"result": {"content": [{"type": "text", "text": "..."}], ...}}
    For chained nodes we want the most useful payload: a single text block
    becomes its text; multiple blocks pass through as-is.
    """
    result = rpc_response.get("result")
    if not isinstance(result, dict):
        return rpc_response
    content = result.get("content")
    if isinstance(content, list) and len(content) == 1 and isinstance(content[0], dict):
        block = content[0]
        if block.get("type") == "text":
            return block.get("text", "")
    return result


async def _call_node(
    client: httpx.AsyncClient, node: Node, predecessor_output: Any
) -> NodeResult:
    start = time.perf_counter()
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "tools/call",
        "params": {
            "name": node.data.tool_name,
            "arguments": _build_arguments(node, predecessor_output),
        },
    }
    try:
        r = await client.post(node.data.upstream_url, json=payload)
    except httpx.HTTPError as e:
        return NodeResult(
            node_id=node.id,
            status="error",
            output=None,
            latency_ms=int((time.perf_counter() - start) * 1000),
            error=f"upstream unreachable: {e!s}",
        )
    latency = int((time.perf_counter() - start) * 1000)

    if r.status_code >= 400:
        return NodeResult(
            node_id=node.id,
            status="error",
            output=None,
            latency_ms=latency,
            error=f"upstream returned {r.status_code}: {r.text[:200]}",
        )

    try:
        body = r.json()
    except ValueError:
        return NodeResult(
            node_id=node.id,
            status="error",
            output=None,
            latency_ms=latency,
            error="upstream response was not valid JSON",
        )

    if "error" in body:
        return NodeResult(
            node_id=node.id,
            status="error",
            output=None,
            latency_ms=latency,
            error=str(body["error"]),
        )

    return NodeResult(
        node_id=node.id,
        status="ok",
        output=_extract_content(body),
        latency_ms=latency,
    )


def _predecessors(workflow: Workflow) -> dict[str, list[str]]:
    pred: dict[str, list[str]] = {n.id: [] for n in workflow.nodes}
    for e in workflow.edges:
        pred[e.target].append(e.source)
    return pred


async def run_workflow(
    workflow: Workflow, client: httpx.AsyncClient
) -> list[NodeResult]:
    """Execute every node in topological order. If a node errors, downstream
    nodes that depend on it are skipped with status 'error' and a
    'predecessor_failed' message; nodes on independent branches still run."""
    pred = _predecessors(workflow)
    results: dict[str, NodeResult] = {}

    for node in topological_order(workflow):
        upstream_failed = [
            results[p] for p in pred[node.id] if results.get(p) and results[p].status != "ok"
        ]
        if upstream_failed:
            results[node.id] = NodeResult(
                node_id=node.id,
                status="error",
                output=None,
                latency_ms=0,
                error=f"predecessor_failed:{upstream_failed[0].node_id}",
            )
            continue

        prior_output: Any = None
        if pred[node.id]:
            prior_output = results[pred[node.id][0]].output

        results[node.id] = await _call_node(client, node, prior_output)

    return [results[n.id] for n in workflow.nodes]
