"""Translate a workflow into a deployable docker-compose bundle.

Walks the workflow's nodes, collects unique server_ids, looks each up in the
registry, and emits one compose service per unique server plus a per-server
MCP config file. The exported bundle assumes the user wires it into their
own agent runtime; we don't ship the agent loop, only the MCP tool servers.
"""
from __future__ import annotations

import json

import yaml

from app.registry import RegisteredServer, load_registry
from app.schema import Workflow


class UnknownServerError(ValueError):
    """Raised when a node references a server_id not in the registry."""


def _collect_servers(workflow: Workflow) -> dict[str, RegisteredServer]:
    registry = load_registry()
    servers: dict[str, RegisteredServer] = {}
    for n in workflow.nodes:
        sid = n.data.server_id
        if sid in servers:
            continue
        s = registry.by_id(sid)
        if s is None:
            raise UnknownServerError(sid)
        servers[sid] = s
    return servers


def _service_block(server: RegisteredServer) -> dict:
    return {
        "image": server.docker_image,
        "ports": [f"{server.default_port}:{server.default_port}"],
        "restart": "unless-stopped",
    }


def _mcp_config(server: RegisteredServer) -> dict:
    return {
        "name": server.id,
        "url": f"http://{server.id}:{server.default_port}/mcp",
        "tools": [t.name for t in server.tools],
    }


def export_workflow(workflow: Workflow) -> dict:
    servers = _collect_servers(workflow)
    compose = {
        "services": {sid: _service_block(s) for sid, s in servers.items()},
    }
    compose_yaml = yaml.safe_dump(compose, sort_keys=False)
    configs = {
        f"{sid}.json": json.dumps(_mcp_config(s), indent=2) for sid, s in servers.items()
    }
    return {"docker_compose": compose_yaml, "mcp_configs": configs}
