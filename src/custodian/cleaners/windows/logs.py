from __future__ import annotations

from custodian.cleaners.common import category_from_rules, local_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class LogFilesCleaner(BaseCleaner):
    id = "windows.logs"
    name = "日志文件"
    description = "Windows 与常见组件日志"
    group = "windows"
    order = 55

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.logs.files",
                "name": "日志文件",
                "paths": [
                    r"C:\Windows\Logs",
                    r"C:\Windows\debug",
                    local_appdata("CrashDumps"),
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


class SecurityCenterCleaner(BaseCleaner):
    id = "windows.security_center"
    name = "系统安全中心"
    description = "Windows Defender 扫描历史与日志缓存"
    group = "windows"
    order = 70

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.security_center.cache",
                "name": "系统安全中心",
                "paths": [
                    r"C:\ProgramData\Microsoft\Windows Defender\Scans\History",
                    r"C:\ProgramData\Microsoft\Windows Defender\Support",
                    local_appdata("Microsoft", "Windows", "Safety"),
                ],
                "selected": True,
                "risk": RiskLevel.CAUTION,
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


class DiagnosticCleaner(BaseCleaner):
    id = "windows.diagnostic"
    name = "系统诊断数据"
    description = "诊断与遥测相关缓存"
    group = "windows"
    order = 71

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.diagnostic.data",
                "name": "系统诊断数据",
                "paths": [
                    r"C:\ProgramData\Microsoft\Diagnosis",
                    local_appdata("Microsoft", "Windows", "INetCache"),
                    local_appdata("ConnectedDevicesPlatform"),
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
