from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import category_from_rules, local_appdata, roaming_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class VSCodeCleaner(BaseCleaner):
    id = "apps.vscode"
    name = "VS Code"
    description = "VS Code / Cursor 缓存与日志"
    group = "apps"
    order = 5

    def is_available(self) -> bool:
        return (
            Path(roaming_appdata("Code")).exists()
            or Path(roaming_appdata("Cursor")).exists()
        )

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "apps.vscode.cache",
                "name": "VS Code",
                "paths": [
                    roaming_appdata("Code", "Cache"),
                    roaming_appdata("Code", "CachedData"),
                    roaming_appdata("Code", "CachedExtensions"),
                    roaming_appdata("Code", "Code Cache"),
                    roaming_appdata("Code", "GPUCache"),
                    roaming_appdata("Code", "logs"),
                    roaming_appdata("Cursor", "Cache"),
                    roaming_appdata("Cursor", "CachedData"),
                    roaming_appdata("Cursor", "Code Cache"),
                    roaming_appdata("Cursor", "GPUCache"),
                    roaming_appdata("Cursor", "logs"),
                    local_appdata("Programs", "Microsoft VS Code", "tools"),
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
