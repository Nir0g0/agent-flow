from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError
from sse_starlette.sse import EventSourceResponse

from app.runner import stream_workflow
from app.schema import Workflow

router = APIRouter(prefix="/api", tags=["run"])


@router.post("/run")
async def run(request: Request, payload: dict) -> EventSourceResponse:
    try:
        workflow = Workflow.model_validate(payload)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=json.loads(e.json())) from e

    async def event_stream():
        client = request.app.state.http
        async for ev in stream_workflow(workflow, client):
            yield {"event": ev["event"], "data": json.dumps(ev)}

    return EventSourceResponse(event_stream())
