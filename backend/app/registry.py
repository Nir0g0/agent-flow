"""Curated catalog of MCP servers the canvas can place as nodes.

Hardcoded rather than scraped because there is no canonical machine-readable
index of MCP servers yet. Add to registry.json to extend.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel

_REGISTRY_PATH = Path(__file__).parent / "data" / "registry.json"


class ToolDef(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]


class RegisteredServer(BaseModel):
    id: str
    name: str
    description: str
    docker_image: str
    default_port: int
    tools: list[ToolDef]


class Registry(BaseModel):
    servers: list[RegisteredServer]

    def by_id(self, server_id: str) -> RegisteredServer | None:
        for s in self.servers:
            if s.id == server_id:
                return s
        return None


@lru_cache
def load_registry() -> Registry:
    raw = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    return Registry.model_validate(raw)
