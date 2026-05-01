from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.schema import Workflow

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


@router.post("/validate")
async def validate_workflow(payload: dict) -> dict:
    try:
        wf = Workflow.model_validate(payload)
    except ValidationError as e:
        # e.json() is JSON-safe (strips non-serializable ctx values for us)
        raise HTTPException(status_code=422, detail=json.loads(e.json())) from e
    return {"valid": True, "node_count": len(wf.nodes), "edge_count": len(wf.edges)}
