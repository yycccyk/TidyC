from __future__ import annotations

from custodian.cleaners.common import category_from_rules, local_appdata, temp_dir
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class DotNetCleaner(BaseCleaner):
    id = "windows.dotnet"
    name = ".Net Framework"
    description = ".NET 临时编译与优化缓存"
    group = "windows"
    order = 75

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.dotnet.cache",
                "name": ".Net Framework",
                "paths": [
                    local_appdata("Temp", "nugets"),
                    temp_dir() + r"\.net",
                    r"C:\Windows\Microsoft.NET\Framework\*\Temporary ASP.NET Files",
                    r"C:\Windows\Microsoft.NET\Framework64\*\Temporary ASP.NET Files",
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
