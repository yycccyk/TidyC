from __future__ import annotations

from pathlib import Path

from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel
from custodian.engine.size import file_size


class HibernateCleaner(BaseCleaner):
    id = "windows.hibernate"
    name = "系统休眠文件"
    description = "通过关闭休眠删除 hiberfil.sys（需管理员）"
    group = "windows"
    order = 20

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        hiber = Path(r"C:\hiberfil.sys")
        size = file_size(hiber) if hiber.exists() else 0
        item = CleanItem(
            id="windows.hibernate.file",
            name="系统休眠文件",
            description="关闭休眠功能以删除 hiberfil.sys；关闭后无法使用快速启动/休眠",
            category_id=self.id,
            size_bytes=size,
            paths=[str(hiber)] if hiber.exists() else [],
            selected=False,
            risk=RiskLevel.DANGEROUS,
            requires_admin=True,
            action="disable_hibernate",
        )
        return CleanCategory(
            id=self.id,
            name=self.name,
            description=self.description,
            items=[item],
            order=self.order,
        )


class PagefileCleaner(BaseCleaner):
    id = "windows.pagefile"
    name = "转移虚拟内存"
    description = "提示将 pagefile 迁移到其他磁盘（不自动修改系统设置）"
    group = "windows"
    order = 21

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        pagefile = Path(r"C:\pagefile.sys")
        size = file_size(pagefile) if pagefile.exists() else 0
        item = CleanItem(
            id="windows.pagefile.migrate",
            name="转移虚拟内存",
            description="请在「系统属性 → 高级 → 性能 → 虚拟内存」中手动迁移；本工具仅统计占用",
            category_id=self.id,
            size_bytes=size,
            paths=[str(pagefile)] if pagefile.exists() else [],
            selected=False,
            risk=RiskLevel.DANGEROUS,
            requires_admin=True,
            action="migrate_pagefile",
        )
        return CleanCategory(
            id=self.id,
            name=self.name,
            description=self.description,
            items=[item],
            order=self.order,
        )
