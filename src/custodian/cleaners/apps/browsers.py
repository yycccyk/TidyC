from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import category_from_rules, local_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class EdgeCleaner(BaseCleaner):
    id = "apps.edge"
    name = "Edge浏览器"
    description = "Microsoft Edge 缓存与临时文件"
    group = "apps"
    order = 1

    def is_available(self) -> bool:
        return Path(local_appdata("Microsoft", "Edge")).exists()

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        base = local_appdata("Microsoft", "Edge", "User Data")
        rules = [
            {
                "id": "apps.edge.cache",
                "name": "Edge浏览器",
                "description": "缓存、GPUCache、Code Cache 等",
                "paths": [
                    f"{base}\\Default\\Cache",
                    f"{base}\\Default\\Code Cache",
                    f"{base}\\Default\\GPUCache",
                    f"{base}\\Default\\Service Worker\\CacheStorage",
                    f"{base}\\ShaderCache",
                    f"{base}\\GrShaderCache",
                    f"{base}\\*\\Cache",
                    f"{base}\\*\\Code Cache",
                    f"{base}\\*\\GPUCache",
                ],
                "selected": True,
                "risk": RiskLevel.SAFE,
            }
        ]
        return category_from_rules(
            category_id=self.id,
            name="常用软件",
            description="软件使用过程中产生的临时文件，删除不影响正常使用",
            rules=rules,
            order=self.order,
            progress=progress,
        )


class IECleaner(BaseCleaner):
    id = "apps.ie"
    name = "IE"
    description = "Internet Explorer / 旧版 WebCache"
    group = "apps"
    order = 2

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "apps.ie.cache",
                "name": "IE",
                "paths": [
                    local_appdata("Microsoft", "Windows", "INetCache", "IE"),
                    local_appdata("Microsoft", "Windows", "WebCache"),
                ],
                "selected": True,
                "risk": RiskLevel.SAFE,
            }
        ]
        cat = category_from_rules(
            category_id=self.id,
            name="常用软件",
            description="",
            rules=rules,
            order=self.order,
            progress=progress,
        )
        return cat
