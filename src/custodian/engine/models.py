"""Shared data models for scan / clean pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable


class RiskLevel(str, Enum):
    SAFE = "safe"
    CAUTION = "caution"
    DANGEROUS = "dangerous"


@dataclass
class CleanItem:
    """A single discoverable cleanup target (one checkbox row)."""

    id: str
    name: str
    description: str = ""
    category_id: str = ""
    size_bytes: int = 0
    paths: list[str] = field(default_factory=list)
    selected: bool = True
    risk: RiskLevel = RiskLevel.SAFE
    requires_admin: bool = False
    # Special actions that are not plain file deletes
    action: str = "delete"  # delete | recycle | migrate | disable_hibernate | empty_recycle
    meta: dict = field(default_factory=dict)

    @property
    def size_label(self) -> str:
        return format_bytes(self.size_bytes)


@dataclass
class CleanCategory:
    """A group of CleanItems shown under one section header."""

    id: str
    name: str
    description: str = ""
    items: list[CleanItem] = field(default_factory=list)
    order: int = 100

    @property
    def total_bytes(self) -> int:
        return sum(i.size_bytes for i in self.items)

    @property
    def selected_bytes(self) -> int:
        return sum(i.size_bytes for i in self.items if i.selected)


@dataclass
class ScanResult:
    categories: list[CleanCategory] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    elapsed_seconds: float = 0.0

    @property
    def total_bytes(self) -> int:
        return sum(c.total_bytes for c in self.categories)

    @property
    def selected_bytes(self) -> int:
        return sum(c.selected_bytes for c in self.categories)

    def all_items(self) -> list[CleanItem]:
        return [item for cat in self.categories for item in cat.items]


@dataclass
class CleanResult:
    deleted_files: int = 0
    freed_bytes: int = 0
    failed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    log_path: str | None = None


ProgressCallback = Callable[[str, float], None]


def format_bytes(num: int | float) -> str:
    value = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(value) < 1024.0:
            if unit == "B":
                return f"{int(value)}{unit}"
            return f"{value:.1f}{unit}"
        value /= 1024.0
    return f"{value:.1f}PB"
