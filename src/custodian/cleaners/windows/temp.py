from __future__ import annotations

from custodian.cleaners.common import category_from_rules, temp_dir
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class TempFilesCleaner(BaseCleaner):
    id = "windows.temp"
    name = "临时文件"
    description = "用户与系统临时目录中的可安全删除文件"
    group = "windows"
    order = 50

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        win_temp = r"C:\Windows\Temp"
        rules = [
            {
                "id": "windows.temp.files",
                "name": "临时文件",
                "description": "清理 %TEMP% 与 C:\\Windows\\Temp",
                "paths": [temp_dir(), win_temp],
                "selected": True,
                "risk": RiskLevel.SAFE,
            }
        ]
        return category_from_rules(
            category_id=self.id,
            name="临时文件",
            description=self.description,
            rules=rules,
            order=self.order,
            progress=progress,
        )
