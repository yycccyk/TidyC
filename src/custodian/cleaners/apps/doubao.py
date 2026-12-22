from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import category_from_rules, local_appdata, roaming_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class DoubaoCleaner(BaseCleaner):
    id = "apps.doubao"
    name = "豆包"
    description = "豆包客户端缓存"
    group = "apps"
    order = 7

    def is_available(self) -> bool:
        return (
            Path(local_appdata("Doubao")).exists()
            or Path(roaming_appdata("Doubao")).exists()
            or Path(local_appdata("ByteDance", "Doubao")).exists()
        )

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "apps.doubao.cache",
                "name": "豆包",
                "paths": [
                    local_appdata("Doubao", "Cache"),
                    local_appdata("Doubao", "Code Cache"),
                    local_appdata("Doubao", "GPUCache"),
                    local_appdata("Doubao", "logs"),
                    local_appdata("ByteDance", "Doubao", "Cache"),
                    local_appdata("ByteDance", "Doubao", "Code Cache"),
                    local_appdata("ByteDance", "Doubao", "GPUCache"),
                    roaming_appdata("Doubao", "Cache"),
                    roaming_appdata("Doubao", "logs"),
                ],
                "selected": True,
                "risk": RiskLevel.SAFE,
            }
        ]
        return category_from_rules(
            category_id=self.id,
            name="常用软件",
            description="",
            rules=rules,
            order=self.order,
            progress=progress,
        )
