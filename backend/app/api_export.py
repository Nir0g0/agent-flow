from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.exporter import UnknownServerError, export_workflow
from app.schema import Workflow

router = APIRouter(prefix="/api", tags=["export"])


@router.post("/export")
async def export(payload: dict) -> dict:
    try:
        workflow = Workflow.model_validate(payload)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=json.loads(e.json())) from e
    try:
        return export_workflow(workflow)
    except UnknownServerError as e:
        raise HTTPException(
            status_code=400, detail=f"workflow references unknown server '{e}'"
        ) from e
