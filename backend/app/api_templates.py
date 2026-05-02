from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.templates_store import get_template, load_templates

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("")
async def list_templates() -> dict:
    return {
        "templates": [
            {"id": w.id, "name": w.name, "node_count": len(w.nodes)}
            for w in load_templates()
        ]
    }


@router.get("/{template_id}")
async def get_one(template_id: str) -> dict:
    workflow = get_template(template_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"unknown template '{template_id}'")
    return workflow.model_dump()
