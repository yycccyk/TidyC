from __future__ import annotations

from custodian.cleaners.common import category_from_rules, local_appdata, roaming_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class OfficeCleaner(BaseCleaner):
    id = "apps.office"
    name = "Microsoft Office"
    description = "Office 缓存与临时文件"
    group = "apps"
    order = 3

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "apps.office.cache",
                "name": "Microsoft Office",
                "paths": [
                    local_appdata("Microsoft", "Office", "16.0", "OfficeFileCache"),
                    local_appdata("Microsoft", "Office", "15.0", "OfficeFileCache"),
                    local_appdata("Microsoft", "Office", "UnsavedFiles"),
                    roaming_appdata("Microsoft", "Office", "Recent"),
                ],
                "selected": True,
                "risk": RiskLevel.CAUTION,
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


class OneDriveCleaner(BaseCleaner):
    id = "apps.onedrive"
    name = "OneDrive"
    description = "OneDrive 日志与缓存"
    group = "apps"
    order = 4

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "apps.onedrive.cache",
                "name": "OneDrive",
                "paths": [
                    local_appdata("Microsoft", "OneDrive", "logs"),
                    local_appdata("Microsoft", "OneDrive", "setup", "logs"),
                    local_appdata("OneDrive"),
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
