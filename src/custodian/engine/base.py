"""Base class for cleaner plugins."""

from __future__ import annotations

from abc import ABC, abstractmethod

from custodian.engine.models import CleanCategory, ProgressCallback


class BaseCleaner(ABC):
    """A cleaner discovers one CleanCategory during scan."""

    id: str = ""
    name: str = ""
    description: str = ""
    group: str = "windows"  # apps | windows | wechat | qq
    order: int = 100

    @abstractmethod
    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        """Discover cleanup items. Must not delete anything."""

    def is_available(self) -> bool:
        """Return False to hide this cleaner when target software is absent."""
        return True
