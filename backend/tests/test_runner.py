import pytest
from pytest_httpx import HTTPXMock

import httpx

from app.runner import run_workflow
from app.schema import Workflow


def _node(id: str, url: str, tool: str = "echo", args: dict | None = None) -> dict:
    return {
        "id": id,
        "type": "mcp_tool",
        "position": {"x": 0, "y": 0},
        "data": {
            "server_id": "test",
            "upstream_url": url,
            "tool_name": tool,
            "arguments": args or {},
        },
    }


def _mcp_text_response(text: str) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": "1",
        "result": {"content": [{"type": "text", "text": text}]},
    }


@pytest.mark.asyncio
async def test_single_node_run(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(json=_mcp_text_response("hello"))
    wf = Workflow.model_validate(
        {"id": "w", "name": "x", "nodes": [_node("a", "http://x/mcp")], "edges": []}
    )
    async with httpx.AsyncClient() as c:
        results = await run_workflow(wf, c)
    assert len(results) == 1
    assert results[0].status == "ok"
    assert results[0].output == "hello"


@pytest.mark.asyncio
async def test_two_node_chain_pipes_output_as_input(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(url="http://a/mcp", json=_mcp_text_response("step1"))
    httpx_mock.add_response(url="http://b/mcp", json=_mcp_text_response("step2"))
    wf = Workflow.model_validate(
        {
            "id": "w",
            "name": "x",
            "nodes": [_node("a", "http://a/mcp"), _node("b", "http://b/mcp")],
            "edges": [{"id": "e", "source": "a", "target": "b"}],
        }
    )
    async with httpx.AsyncClient() as c:
        results = await run_workflow(wf, c)
    assert [r.status for r in results] == ["ok", "ok"]
    # second call should have included the first node's output as 'input'
    sent = httpx_mock.get_requests()[1]
    assert b'"input":"step1"' in sent.content.replace(b" ", b"")


@pytest.mark.asyncio
async def test_failed_predecessor_short_circuits_downstream(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(url="http://a/mcp", status_code=500, text="boom")
    wf = Workflow.model_validate(
        {
            "id": "w",
            "name": "x",
            "nodes": [_node("a", "http://a/mcp"), _node("b", "http://b/mcp")],
            "edges": [{"id": "e", "source": "a", "target": "b"}],
        }
    )
    async with httpx.AsyncClient() as c:
        results = await run_workflow(wf, c)
    assert results[0].status == "error"
    assert results[1].status == "error"
    assert results[1].error.startswith("predecessor_failed")


@pytest.mark.asyncio
async def test_independent_branches_run_even_if_one_branch_fails(
    httpx_mock: HTTPXMock,
) -> None:
    httpx_mock.add_response(url="http://a/mcp", status_code=500, text="boom")
    httpx_mock.add_response(url="http://b/mcp", json=_mcp_text_response("ok"))
    wf = Workflow.model_validate(
        {
            "id": "w",
            "name": "x",
            "nodes": [_node("a", "http://a/mcp"), _node("b", "http://b/mcp")],
            "edges": [],  # disconnected
        }
    )
    async with httpx.AsyncClient() as c:
        results = await run_workflow(wf, c)
    by_id = {r.node_id: r for r in results}
    assert by_id["a"].status == "error"
    assert by_id["b"].status == "ok"


@pytest.mark.asyncio
async def test_mcp_jsonrpc_error_surfaces(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(
        json={"jsonrpc": "2.0", "id": "1", "error": {"code": -32601, "message": "no such tool"}}
    )
    wf = Workflow.model_validate(
        {"id": "w", "name": "x", "nodes": [_node("a", "http://x/mcp")], "edges": []}
    )
    async with httpx.AsyncClient() as c:
        results = await run_workflow(wf, c)
    assert results[0].status == "error"
    assert "no such tool" in results[0].error
