from __future__ import annotations

from pathlib import Path

from custodian.cleaners.common import make_item, user_profile
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, ProgressCallback, RiskLevel


class DownloadsCleaner(BaseCleaner):
    id = "apps.downloads"
    name = "我的下载"
    description = "用户下载目录（默认不勾选）"
    group = "apps"
    order = 8

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        downloads = user_profile("Downloads")
        paths = [downloads] if Path(downloads).exists() else []
        item = make_item(
            id="apps.downloads.folder",
            name="我的下载",
            paths=paths,
            description="默认不勾选，请确认后再清理",
            selected=False,
            risk=RiskLevel.DANGEROUS,
            category_id=self.id,
        )
        # Force unselected even if size > 0
        item.selected = False
        return CleanCategory(
            id=self.id,
            name="常用软件",
            description="",
            items=[item],
            order=self.order,
        )
