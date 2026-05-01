from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.registry import load_registry

router = APIRouter(prefix="/api/registry", tags=["registry"])


@router.get("")
async def list_servers() -> dict:
    registry = load_registry()
    return {"servers": [s.model_dump() for s in registry.servers]}


@router.get("/{server_id}")
async def get_server(server_id: str) -> dict:
    server = load_registry().by_id(server_id)
    if server is None:
        raise HTTPException(status_code=404, detail=f"unknown server '{server_id}'")
    return server.model_dump()
