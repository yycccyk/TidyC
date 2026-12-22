from __future__ import annotations

from custodian.cleaners.common import category_from_rules, local_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class CacheFilesCleaner(BaseCleaner):
    id = "windows.cache"
    name = "缓存文件"
    description = "系统与字体等通用缓存"
    group = "windows"
    order = 60

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.cache.files",
                "name": "缓存文件",
                "paths": [
                    local_appdata("Microsoft", "Windows", "Caches"),
                    local_appdata("FontCache"),
                    r"C:\Windows\Prefetch",
                ],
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


class OtherFilesCleaner(BaseCleaner):
    id = "windows.other"
    name = "其他文件"
    description = "下载的程序文件等杂项缓存"
    group = "windows"
    order = 65

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.other.files",
                "name": "其他文件",
                "paths": [
                    local_appdata("Microsoft", "Windows", "DeliveryOptimization", "Cache"),
                    local_appdata("Temp", "WinGet"),
                ],
                "selected": True,
                "risk": RiskLevel.SAFE,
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


class ThumbnailCleaner(BaseCleaner):
    id = "windows.thumbnail"
    name = "缩略图缓存"
    description = "资源管理器缩略图数据库"
    group = "windows"
    order = 80

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.thumbnail.cache",
                "name": "缩略图缓存",
                "paths": [
                    local_appdata("Microsoft", "Windows", "Explorer", "thumbcache_*.db"),
                    local_appdata("Microsoft", "Windows", "Explorer", "iconcache_*.db"),
                ],
                "selected": True,
                "risk": RiskLevel.SAFE,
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
