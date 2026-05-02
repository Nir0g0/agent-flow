import json

import pytest
import yaml
from fastapi.testclient import TestClient

from app.exporter import UnknownServerError, export_workflow
from app.main import app
from app.schema import Workflow


def _node(id: str, server_id: str = "filesystem", port: int = 8081) -> dict:
    return {
        "id": id,
        "type": "mcp_tool",
        "position": {"x": 0, "y": 0},
        "data": {
            "server_id": server_id,
            "upstream_url": f"http://localhost:{port}/mcp",
            "tool_name": "read_file",
            "arguments": {},
        },
    }


def test_export_emits_compose_with_one_service_per_unique_server() -> None:
    wf = Workflow.model_validate(
        {
            "id": "w",
            "name": "x",
            "nodes": [
                _node("a", "filesystem"),
                _node("b", "filesystem"),  # same server, deduped
                _node("c", "fetch", port=8082),
            ],
            "edges": [],
        }
    )
    bundle = export_workflow(wf)
    compose = yaml.safe_load(bundle["docker_compose"])
    assert set(compose["services"].keys()) == {"filesystem", "fetch"}
    assert "8081:8081" in compose["services"]["filesystem"]["ports"]


def test_export_emits_per_server_config_files() -> None:
    wf = Workflow.model_validate(
        {"id": "w", "name": "x", "nodes": [_node("a")], "edges": []}
    )
    bundle = export_workflow(wf)
    assert set(bundle["mcp_configs"].keys()) == {"filesystem.json"}
    cfg = json.loads(bundle["mcp_configs"]["filesystem.json"])
    assert cfg["name"] == "filesystem"
    assert cfg["url"].endswith("/mcp")
    assert "read_file" in cfg["tools"]


def test_export_unknown_server_raises() -> None:
    wf = Workflow.model_validate(
        {"id": "w", "name": "x", "nodes": [_node("a", "ghost")], "edges": []}
    )
    with pytest.raises(UnknownServerError):
        export_workflow(wf)


def test_export_endpoint_returns_bundle() -> None:
    with TestClient(app) as client:
        r = client.post(
            "/api/export",
            json={"id": "w", "name": "x", "nodes": [_node("a")], "edges": []},
        )
    assert r.status_code == 200
    assert "filesystem.json" in r.json()["mcp_configs"]


def test_export_endpoint_400_on_unknown_server() -> None:
    with TestClient(app) as client:
        r = client.post(
            "/api/export",
            json={"id": "w", "name": "x", "nodes": [_node("a", "ghost")], "edges": []},
        )
    assert r.status_code == 400
    assert "ghost" in r.json()["detail"]
