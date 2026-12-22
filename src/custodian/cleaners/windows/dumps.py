from __future__ import annotations

from custodian.cleaners.common import category_from_rules
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class MemoryDumpCleaner(BaseCleaner):
    id = "windows.memory_dump"
    name = "内存转储文件"
    description = "系统崩溃产生的完整内存转储"
    group = "windows"
    order = 30

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.memory_dump.full",
                "name": "内存转储文件",
                "paths": [r"C:\Windows\MEMORY.DMP", r"C:\Windows\LiveKernelReports"],
                "selected": True,
                "risk": RiskLevel.SAFE,
                "requires_admin": True,
            }
        ]
        return category_from_rules(
            category_id=self.id,
            name=self.name,
            description=self.description,
            rules=rules,
            order=self.order,
            progress=progress,
        )


class MiniDumpCleaner(BaseCleaner):
    id = "windows.minidump"
    name = "小型转储文件"
    description = "蓝屏小型转储文件"
    group = "windows"
    order = 31

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.minidump.files",
                "name": "小型转储文件",
                "paths": [r"C:\Windows\minidump"],
                "selected": True,
                "risk": RiskLevel.SAFE,
                "requires_admin": True,
            }
        ]
        return category_from_rules(
            category_id=self.id,
            name=self.name,
            description=self.description,
            rules=rules,
            order=self.order,
            progress=progress,
        )
