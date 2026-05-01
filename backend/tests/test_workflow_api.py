from fastapi.testclient import TestClient

from app.main import app


def _node(id: str) -> dict:
    return {
        "id": id,
        "type": "mcp_tool",
        "position": {"x": 0, "y": 0},
        "data": {
            "server_id": "fs",
            "upstream_url": "http://x/mcp",
            "tool_name": "read_file",
            "arguments": {},
        },
    }


def test_validate_endpoint_accepts_valid_workflow() -> None:
    client = TestClient(app)
    r = client.post(
        "/api/workflows/validate",
        json={"id": "w", "name": "x", "nodes": [_node("a")], "edges": []},
    )
    assert r.status_code == 200
    assert r.json() == {"valid": True, "node_count": 1, "edge_count": 0}


def test_validate_endpoint_rejects_cycle() -> None:
    client = TestClient(app)
    r = client.post(
        "/api/workflows/validate",
        json={
            "id": "w",
            "name": "x",
            "nodes": [_node("a"), _node("b")],
            "edges": [
                {"id": "e1", "source": "a", "target": "b"},
                {"id": "e2", "source": "b", "target": "a"},
            ],
        },
    )
    assert r.status_code == 422
