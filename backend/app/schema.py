"""Workflow JSON schema. Mirrors the React Flow shape so the canvas can
round-trip workflow files without translation."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Position(BaseModel):
    x: float
    y: float


class NodeData(BaseModel):
    server_id: str = Field(..., min_length=1)
    upstream_url: str = Field(..., min_length=1)
    tool_name: str = Field(..., min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)


class Node(BaseModel):
    id: str = Field(..., min_length=1)
    type: Literal["mcp_tool"] = "mcp_tool"
    position: Position
    data: NodeData


class Edge(BaseModel):
    id: str = Field(..., min_length=1)
    source: str
    target: str

    @field_validator("source", "target")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        if not v:
            raise ValueError("edge endpoint must be non-empty")
        return v


class Workflow(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    nodes: list[Node]
    edges: list[Edge] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_graph(self) -> "Workflow":
        node_ids = {n.id for n in self.nodes}
        if len(node_ids) != len(self.nodes):
            raise ValueError("duplicate node id")
        for e in self.edges:
            if e.source not in node_ids:
                raise ValueError(f"edge {e.id} references unknown source {e.source}")
            if e.target not in node_ids:
                raise ValueError(f"edge {e.id} references unknown target {e.target}")
            if e.source == e.target:
                raise ValueError(f"edge {e.id} is a self-loop")
        if _has_cycle(self.nodes, self.edges):
            raise ValueError("workflow graph contains a cycle")
        return self


def _has_cycle(nodes: list[Node], edges: list[Edge]) -> bool:
    adj: dict[str, list[str]] = {n.id: [] for n in nodes}
    for e in edges:
        adj[e.source].append(e.target)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n.id: WHITE for n in nodes}

    def visit(u: str) -> bool:
        color[u] = GRAY
        for v in adj[u]:
            if color[v] == GRAY:
                return True
            if color[v] == WHITE and visit(v):
                return True
        color[u] = BLACK
        return False

    return any(color[n.id] == WHITE and visit(n.id) for n in nodes)


def topological_order(workflow: Workflow) -> list[Node]:
    """Kahn's algorithm. Workflow is already validated as acyclic."""
    indeg: dict[str, int] = {n.id: 0 for n in workflow.nodes}
    adj: dict[str, list[str]] = {n.id: [] for n in workflow.nodes}
    for e in workflow.edges:
        adj[e.source].append(e.target)
        indeg[e.target] += 1
    by_id = {n.id: n for n in workflow.nodes}
    queue = [nid for nid, d in indeg.items() if d == 0]
    out: list[Node] = []
    while queue:
        nid = queue.pop(0)
        out.append(by_id[nid])
        for v in adj[nid]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return out
