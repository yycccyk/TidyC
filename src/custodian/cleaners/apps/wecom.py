from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import category_from_rules, roaming_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class WeComCleaner(BaseCleaner):
    id = "apps.wecom"
    name = "企业微信"
    description = "企业微信缓存与日志"
    group = "apps"
    order = 6

    def is_available(self) -> bool:
        return Path(roaming_appdata("Tencent", "WXWork")).exists()

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        base = roaming_appdata("Tencent", "WXWork")
        rules = [
            {
                "id": "apps.wecom.cache",
                "name": "企业微信",
                "paths": [
                    f"{base}\\*\\Cache",
                    f"{base}\\*\\Log",
                    f"{base}\\Crashpad",
                    f"{base}\\Temp",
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
