from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import category_from_rules, local_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel
from custodian.engine.size import dir_size


class SystemRestoreCleaner(BaseCleaner):
    id = "windows.restore"
    name = "系统还原点"
    description = "系统还原卷影副本占用的空间（需管理员，谨慎操作）"
    group = "windows"
    order = 10

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        # We report System Volume Information size if readable; cleanup is caution-level
        svi = Path(r"C:\System Volume Information")
        size = dir_size(svi) if svi.exists() else 0
        item = CleanItem(
            id="windows.restore.points",
            name="系统还原点",
            description="清理旧还原点可释放大量空间，但会降低回滚能力",
            category_id=self.id,
            size_bytes=size,
            paths=[str(svi)] if svi.exists() else [],
            selected=False,
            risk=RiskLevel.DANGEROUS,
            requires_admin=True,
            action="delete",
        )
        return CleanCategory(
            id=self.id,
            name="系统还原点",
            description=self.description,
            items=[item],
            order=self.order,
        )


class UpdateBackupCleaner(BaseCleaner):
    id = "windows.update_backup"
    name = "升级补丁备份"
    description = "Windows 升级补丁备份文件"
    group = "windows"
    order = 11

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.update_backup.files",
                "name": "升级补丁备份",
                "paths": [
                    r"C:\Windows\SoftwareDistribution\DataStore\Logs",
                    r"C:\Windows\Logs\WindowsUpdate",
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


class UpdateCacheCleaner(BaseCleaner):
    id = "windows.update_cache"
    name = "系统更新缓存"
    description = "已下载的 Windows Update 缓存"
    group = "windows"
    order = 12

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.update_cache.download",
                "name": "系统更新缓存",
                "paths": [r"C:\Windows\SoftwareDistribution\Download"],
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


class InstallerResidueCleaner(BaseCleaner):
    id = "windows.installer_residue"
    name = "安装包残留文件"
    description = "安装程序下载与残留目录"
    group = "windows"
    order = 13

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        rules = [
            {
                "id": "windows.installer_residue.files",
                "name": "安装包残留文件",
                "paths": [
                    local_appdata("Temp", "chocolatey"),
                    local_appdata("Package Cache"),
                    r"C:\Windows\Installer\$PatchCache$",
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


class WindowsOldCleaner(BaseCleaner):
    id = "windows.old"
    name = "旧版系统文件"
    description = "升级后遗留的 Windows.old 目录"
    group = "windows"
    order = 14

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        old = Path(r"C:\Windows.old")
        size = dir_size(old) if old.exists() else 0
        item = CleanItem(
            id="windows.old.folder",
            name="旧版系统文件",
            description="删除 Windows.old 后将无法回退到上一版本系统",
            category_id=self.id,
            size_bytes=size,
            paths=[str(old)] if old.exists() else [],
            selected=False,
            risk=RiskLevel.DANGEROUS,
            requires_admin=True,
        )
        return CleanCategory(
            id=self.id,
            name=self.name,
            description=self.description,
            items=[item],
            order=self.order,
        )
