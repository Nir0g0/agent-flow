from fastapi.testclient import TestClient

from app.main import app
from app.templates_store import get_template, load_templates


def test_at_least_four_templates_load_and_validate() -> None:
    templates = load_templates()
    assert len(templates) >= 4
    ids = {w.id for w in templates}
    for expected in ("web-research", "file-summarizer", "github-triage"):
        assert expected in ids


def test_get_template_returns_validated_workflow() -> None:
    w = get_template("file-summarizer")
    assert w is not None
    assert w.nodes[0].data.tool_name == "read_file"


def test_list_templates_endpoint() -> None:
    with TestClient(app) as client:
        r = client.get("/api/templates")
    assert r.status_code == 200
    items = r.json()["templates"]
    assert len(items) >= 4
    assert all("node_count" in t for t in items)


def test_get_template_endpoint() -> None:
    with TestClient(app) as client:
        r = client.get("/api/templates/web-research")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == "web-research"
    assert len(body["nodes"]) == 3


def test_unknown_template_returns_404() -> None:
    with TestClient(app) as client:
        r = client.get("/api/templates/does-not-exist")
    assert r.status_code == 404
