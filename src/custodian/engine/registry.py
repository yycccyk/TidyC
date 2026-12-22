"""Plugin registry for cleaner modules."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from custodian.engine.base import BaseCleaner

_REGISTRY: CleanerRegistry | None = None


class CleanerRegistry:
    def __init__(self) -> None:
        self._cleaners: dict[str, BaseCleaner] = {}

    def register(self, cleaner: BaseCleaner) -> None:
        if cleaner.id in self._cleaners:
            raise ValueError(f"Cleaner already registered: {cleaner.id}")
        self._cleaners[cleaner.id] = cleaner

    def get(self, cleaner_id: str) -> BaseCleaner | None:
        return self._cleaners.get(cleaner_id)

    def all(self) -> list[BaseCleaner]:
        return sorted(self._cleaners.values(), key=lambda c: (c.order, c.id))

    def by_group(self, group: str) -> list[BaseCleaner]:
        return [c for c in self.all() if c.group == group]


def get_registry() -> CleanerRegistry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = CleanerRegistry()
        _load_builtin_cleaners(_REGISTRY)
    return _REGISTRY


def reset_registry() -> None:
    global _REGISTRY
    _REGISTRY = None


def _load_builtin_cleaners(registry: CleanerRegistry) -> None:
    from custodian.cleaners.apps.browsers import EdgeCleaner, IECleaner
    from custodian.cleaners.apps.downloads import DownloadsCleaner
    from custodian.cleaners.apps.doubao import DoubaoCleaner
    from custodian.cleaners.apps.office import OfficeCleaner, OneDriveCleaner
    from custodian.cleaners.apps.qq import QQCleaner
    from custodian.cleaners.apps.vscode import VSCodeCleaner
    from custodian.cleaners.apps.wechat import WeChatCleaner
    from custodian.cleaners.apps.wecom import WeComCleaner
    from custodian.cleaners.windows.cache import (
        CacheFilesCleaner,
        ThumbnailCleaner,
        OtherFilesCleaner,
    )
    from custodian.cleaners.windows.dumps import MemoryDumpCleaner, MiniDumpCleaner
    from custodian.cleaners.windows.hibernate import HibernateCleaner, PagefileCleaner
    from custodian.cleaners.windows.logs import LogFilesCleaner, DiagnosticCleaner, SecurityCenterCleaner
    from custodian.cleaners.windows.dotnet import DotNetCleaner
    from custodian.cleaners.windows.recycle import RecycleBinCleaner
    from custodian.cleaners.windows.temp import TempFilesCleaner
    from custodian.cleaners.windows.updates import (
        UpdateCacheCleaner,
        UpdateBackupCleaner,
        InstallerResidueCleaner,
        WindowsOldCleaner,
        SystemRestoreCleaner,
    )

    for cleaner in (
        # Apps
        EdgeCleaner(),
        IECleaner(),
        OfficeCleaner(),
        OneDriveCleaner(),
        VSCodeCleaner(),
        WeComCleaner(),
        DoubaoCleaner(),
        DownloadsCleaner(),
        WeChatCleaner(),
        QQCleaner(),
        # Windows
        SystemRestoreCleaner(),
        UpdateBackupCleaner(),
        UpdateCacheCleaner(),
        InstallerResidueCleaner(),
        WindowsOldCleaner(),
        HibernateCleaner(),
        PagefileCleaner(),
        MemoryDumpCleaner(),
        MiniDumpCleaner(),
        TempFilesCleaner(),
        LogFilesCleaner(),
        CacheFilesCleaner(),
        OtherFilesCleaner(),
        SecurityCenterCleaner(),
        DiagnosticCleaner(),
        DotNetCleaner(),
        ThumbnailCleaner(),
        RecycleBinCleaner(),
    ):
        registry.register(cleaner)
