from __future__ import annotations

from pathlib import Path

from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel
from custodian.engine.size import dir_size


class RecycleBinCleaner(BaseCleaner):
    id = "windows.recycle"
    name = "回收站"
    description = "清空回收站释放磁盘空间"
    group = "windows"
    order = 90

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        if progress:
            progress("扫描回收站", 0.2)
        size = 0
        # Approximate via $Recycle.Bin on C:
        recycle = Path(r"C:\$Recycle.Bin")
        if recycle.exists():
            size = dir_size(recycle)
        item = CleanItem(
            id="windows.recycle.bin",
            name="回收站",
            description="清空回收站中的已删除文件",
            category_id=self.id,
            size_bytes=size,
            paths=[str(recycle)] if recycle.exists() else [],
            selected=size > 0,
            risk=RiskLevel.CAUTION,
            action="empty_recycle",
        )
        return CleanCategory(
            id=self.id,
            name="回收站",
            description=self.description,
            items=[item],
            order=self.order,
        )
