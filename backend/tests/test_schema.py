import pytest
from pydantic import ValidationError

from app.schema import Workflow, topological_order


def _node(id: str, x: float = 0, y: float = 0) -> dict:
    return {
        "id": id,
        "type": "mcp_tool",
        "position": {"x": x, "y": y},
        "data": {
            "server_id": "filesystem",
            "upstream_url": "http://localhost:8081/mcp",
            "tool_name": "read_file",
            "arguments": {"path": "/tmp/x"},
        },
    }


def test_minimal_workflow_validates() -> None:
    wf = Workflow.model_validate(
        {"id": "w1", "name": "minimal", "nodes": [_node("a")], "edges": []}
    )
    assert wf.nodes[0].data.tool_name == "read_file"


def test_duplicate_node_id_rejected() -> None:
    with pytest.raises(ValidationError, match="duplicate node id"):
        Workflow.model_validate(
            {"id": "w1", "name": "x", "nodes": [_node("a"), _node("a")], "edges": []}
        )


def test_edge_to_unknown_node_rejected() -> None:
    with pytest.raises(ValidationError, match="unknown target"):
        Workflow.model_validate(
            {
                "id": "w1",
                "name": "x",
                "nodes": [_node("a")],
                "edges": [{"id": "e1", "source": "a", "target": "ghost"}],
            }
        )


def test_self_loop_rejected() -> None:
    with pytest.raises(ValidationError, match="self-loop"):
        Workflow.model_validate(
            {
                "id": "w1",
                "name": "x",
                "nodes": [_node("a")],
                "edges": [{"id": "e1", "source": "a", "target": "a"}],
            }
        )


def test_cycle_rejected() -> None:
    with pytest.raises(ValidationError, match="cycle"):
        Workflow.model_validate(
            {
                "id": "w1",
                "name": "x",
                "nodes": [_node("a"), _node("b")],
                "edges": [
                    {"id": "e1", "source": "a", "target": "b"},
                    {"id": "e2", "source": "b", "target": "a"},
                ],
            }
        )


def test_topological_order_is_consistent() -> None:
    wf = Workflow.model_validate(
        {
            "id": "w1",
            "name": "x",
            "nodes": [_node("c"), _node("a"), _node("b")],
            "edges": [
                {"id": "e1", "source": "a", "target": "b"},
                {"id": "e2", "source": "b", "target": "c"},
            ],
        }
    )
    ordered = [n.id for n in topological_order(wf)]
    assert ordered.index("a") < ordered.index("b") < ordered.index("c")
