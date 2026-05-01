import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pytest_httpx import HTTPXMock

from app.main import app
from app.runner import stream_workflow
from app.schema import Workflow


def _node(id: str, url: str) -> dict:
    return {
        "id": id,
        "type": "mcp_tool",
        "position": {"x": 0, "y": 0},
        "data": {
            "server_id": "t",
            "upstream_url": url,
            "tool_name": "echo",
            "arguments": {},
        },
    }


def _ok(text: str) -> dict:
    return {"jsonrpc": "2.0", "id": "1", "result": {"content": [{"type": "text", "text": text}]}}


@pytest.mark.asyncio
async def test_stream_emits_start_done_and_run_done_events(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(json=_ok("hi"))
    wf = Workflow.model_validate(
        {"id": "w", "name": "x", "nodes": [_node("a", "http://x/mcp")], "edges": []}
    )
    async with httpx.AsyncClient() as c:
        events = [ev async for ev in stream_workflow(wf, c)]
    kinds = [e["event"] for e in events]
    assert kinds == ["node.start", "node.done", "run.done"]
    assert events[1]["result"]["status"] == "ok"
    assert events[1]["result"]["output"] == "hi"


def test_run_endpoint_rejects_invalid_workflow() -> None:
    with TestClient(app) as client:
        r = client.post("/api/run", json={"id": "", "name": "", "nodes": [], "edges": []})
        assert r.status_code == 422


def test_run_endpoint_streams_sse(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(json=_ok("step1"))
    with TestClient(app) as client, client.stream(
        "POST",
        "/api/run",
        json={"id": "w", "name": "x", "nodes": [_node("a", "http://x/mcp")], "edges": []},
    ) as r:
        assert r.status_code == 200
        body = "".join(chunk for chunk in r.iter_text())
    # SSE event lines look like "event: node.start\ndata: {...}\n\n"
    assert "event: node.start" in body
    assert "event: node.done" in body
    assert "event: run.done" in body
    # the data line for node.done should embed the json with status ok
    done_line = next(line for line in body.splitlines() if line.startswith("data:") and "node.done" in line)
    payload = json.loads(done_line.removeprefix("data:").strip())
    assert payload["result"]["status"] == "ok"
