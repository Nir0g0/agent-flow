from fastapi.testclient import TestClient

from app.main import app
from app.registry import load_registry


def test_registry_loads_at_least_ten_servers() -> None:
    registry = load_registry()
    assert len(registry.servers) >= 10
    ids = {s.id for s in registry.servers}
    # Sanity: a few known ones are present
    for expected in ("filesystem", "fetch", "github"):
        assert expected in ids


def test_every_server_has_at_least_one_tool() -> None:
    for s in load_registry().servers:
        assert s.tools, f"server {s.id} has no tools"
        for t in s.tools:
            assert t.input_schema.get("type") == "object"


def test_get_registry_endpoint() -> None:
    client = TestClient(app)
    r = client.get("/api/registry")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body["servers"], list) and len(body["servers"]) >= 10


def test_get_server_by_id() -> None:
    client = TestClient(app)
    r = client.get("/api/registry/filesystem")
    assert r.status_code == 200
    assert r.json()["name"] == "Filesystem"


def test_get_unknown_server_returns_404() -> None:
    client = TestClient(app)
    r = client.get("/api/registry/does-not-exist")
    assert r.status_code == 404
