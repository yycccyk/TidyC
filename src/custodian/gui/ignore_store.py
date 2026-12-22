"""Persist ignored cleanup item ids."""

from __future__ import annotations

import json
import os
from pathlib import Path


def _path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    folder = base / "Custodian"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "ignored.json"


def load_ignored() -> dict[str, str]:
    """Return {item_id: display_name}."""
    path = _path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items()}
        if isinstance(data, list):
            return {str(x): str(x) for x in data}
    except (OSError, json.JSONDecodeError):
        pass
    return {}


def save_ignored(items: dict[str, str]) -> None:
    path = _path()
    path.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
