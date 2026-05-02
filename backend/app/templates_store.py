"""Loader for the bundled workflow templates.

Templates live as JSON files in <repo>/templates/. Each file is validated
through the workflow schema at load time so a malformed template fails
loudly at startup rather than at the moment a user tries to load it.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.schema import Workflow

_TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"


@lru_cache
def load_templates() -> list[Workflow]:
    if not _TEMPLATES_DIR.is_dir():
        return []
    workflows: list[Workflow] = []
    for path in sorted(_TEMPLATES_DIR.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        workflows.append(Workflow.model_validate(raw))
    return workflows


def get_template(template_id: str) -> Workflow | None:
    for w in load_templates():
        if w.id == template_id:
            return w
    return None
