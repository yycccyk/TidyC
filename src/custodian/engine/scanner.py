"""Orchestrates cleaner plugins into a ScanResult."""

from __future__ import annotations

import time

from custodian.engine.models import ProgressCallback, ScanResult
from custodian.engine.registry import CleanerRegistry, get_registry


class ScanEngine:
    def __init__(self, registry: CleanerRegistry | None = None) -> None:
        self.registry = registry or get_registry()

    def scan(
        self,
        *,
        groups: list[str] | None = None,
        progress: ProgressCallback | None = None,
    ) -> ScanResult:
        start = time.perf_counter()
        result = ScanResult()
        cleaners = self.registry.all()
        if groups:
            cleaners = [c for c in cleaners if c.group in groups]

        total = max(len(cleaners), 1)
        for idx, cleaner in enumerate(cleaners):
            if progress:
                progress(f"正在扫描：{cleaner.name}", idx / total)
            try:
                if not cleaner.is_available():
                    continue
                category = cleaner.scan(
                    progress=lambda msg, _p, name=cleaner.name: (
                        progress(f"{name}：{msg}", idx / total) if progress else None
                    )
                )
                # Drop empty zero-size categories that have no items
                if category.items:
                    result.categories.append(category)
            except Exception as exc:  # noqa: BLE001 — surface per-cleaner failures
                result.errors.append(f"{cleaner.id}: {exc}")

        result.categories.sort(key=lambda c: c.order)
        result.elapsed_seconds = time.perf_counter() - start
        if progress:
            progress("扫描完成", 1.0)
        return result
