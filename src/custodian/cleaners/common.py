"""Helpers for path-based cleaners."""

from __future__ import annotations

import os
from pathlib import Path

from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel
from custodian.engine.size import dir_size


def expand_env(path: str) -> str:
    return os.path.expandvars(os.path.expanduser(path))


def existing_paths(patterns: list[str]) -> list[str]:
    import glob as globmod

    found: list[str] = []
    for pattern in patterns:
        expanded = expand_env(pattern)
        if any(ch in expanded for ch in "*?[]"):
            for match in globmod.glob(expanded):
                if os.path.exists(match):
                    found.append(match)
        else:
            if os.path.exists(expanded):
                found.append(expanded)
    # de-dupe preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for p in found:
        try:
            key = os.path.normcase(os.path.abspath(p))
        except OSError:
            continue
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def make_item(
    *,
    id: str,
    name: str,
    paths: list[str],
    description: str = "",
    selected: bool = True,
    risk: RiskLevel = RiskLevel.SAFE,
    requires_admin: bool = False,
    action: str = "delete",
    category_id: str = "",
) -> CleanItem:
    size = sum(dir_size(p) for p in paths)
    return CleanItem(
        id=id,
        name=name,
        description=description,
        category_id=category_id,
        size_bytes=size,
        paths=paths,
        selected=selected and size > 0,
        risk=risk,
        requires_admin=requires_admin,
        action=action,
    )


def category_from_rules(
    *,
    category_id: str,
    name: str,
    description: str,
    rules: list[dict],
    order: int = 100,
    progress: ProgressCallback | None = None,
) -> CleanCategory:
    items: list[CleanItem] = []
    total = max(len(rules), 1)
    for idx, rule in enumerate(rules):
        if progress:
            progress(rule.get("name", ""), idx / total)
        paths = existing_paths(rule.get("paths", []))
        item = make_item(
            id=rule["id"],
            name=rule["name"],
            paths=paths,
            description=rule.get("description", ""),
            selected=rule.get("selected", True),
            risk=rule.get("risk", RiskLevel.SAFE),
            requires_admin=rule.get("requires_admin", False),
            action=rule.get("action", "delete"),
            category_id=category_id,
        )
        # Always show the row so UI matches WPS-style checklist
        items.append(item)
    return CleanCategory(
        id=category_id,
        name=name,
        description=description,
        items=items,
        order=order,
    )


def local_appdata(*parts: str) -> str:
    base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    return str(Path(base, *parts))


def roaming_appdata(*parts: str) -> str:
    base = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    return str(Path(base, *parts))


def user_profile(*parts: str) -> str:
    return str(Path(os.environ.get("USERPROFILE", str(Path.home())), *parts))


def temp_dir() -> str:
    return os.environ.get("TEMP") or os.environ.get("TMP") or str(Path.home() / "AppData" / "Local" / "Temp")
