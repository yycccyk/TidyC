from __future__ import annotations

import os
from pathlib import Path

from custodian.cleaners.common import make_item, roaming_appdata, user_profile, local_appdata
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel


def _qq_roots() -> list[Path]:
    candidates = [
        Path(roaming_appdata("Tencent", "QQ")),
        Path(roaming_appdata("Tencent", "Tim")),
        Path(roaming_appdata("Tencent", "QQLite")),
        Path(local_appdata("Tencent", "QQ")),
        Path(local_appdata("Tencent", "Tim")),
        Path(user_profile("Documents", "Tencent Files")),
    ]
    return [p for p in candidates if p.exists()]


def _collect_under(roots: list[Path], *relative_globs: str) -> list[str]:
    import glob as globmod

    found: list[str] = []
    for root in roots:
        for rel in relative_globs:
            pattern = str(root / rel)
            for match in globmod.glob(pattern, recursive=True):
                if os.path.exists(match):
                    found.append(match)
    seen: set[str] = set()
    out: list[str] = []
    for p in found:
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


class QQCleaner(BaseCleaner):
    id = "apps.qq"
    name = "QQ/TIM电脑版专清"
    description = "清理过期的聊天视频、图片、文件等数据"
    group = "qq"
    order = 30

    def is_available(self) -> bool:
        return bool(_qq_roots())

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        roots = _qq_roots()
        rules: list[tuple[str, str, list[str], bool, RiskLevel]] = [
            (
                "apps.qq.logs",
                "日志文件",
                _collect_under(roots, "**/log", "**/Log", "**/logs", "**/Logs"),
                True,
                RiskLevel.SAFE,
            ),
            (
                "apps.qq.cache",
                "缓存文件",
                _collect_under(roots, "**/Cache", "**/cache", "**/Image2", "**/Temp"),
                True,
                RiskLevel.SAFE,
            ),
            (
                "apps.qq.images",
                "聊天图片",
                _collect_under(roots, "**/Image", "**/ChatPic", "**/Ori"),
                False,
                RiskLevel.CAUTION,
            ),
            (
                "apps.qq.videos",
                "聊天视频",
                _collect_under(roots, "**/Video", "**/ShortVideo"),
                False,
                RiskLevel.CAUTION,
            ),
            (
                "apps.qq.voice",
                "聊天语音",
                _collect_under(roots, "**/Audio", "**/Ptt", "**/Voice"),
                False,
                RiskLevel.CAUTION,
            ),
            (
                "apps.qq.files",
                "接收的文件",
                _collect_under(roots, "**/FileRecv", "**/File", "**/Offline"),
                False,
                RiskLevel.DANGEROUS,
            ),
        ]

        items: list[CleanItem] = []
        total = max(len(rules), 1)
        for idx, (rid, name, paths, selected, risk) in enumerate(rules):
            if progress:
                progress(name, idx / total)
            item = make_item(
                id=rid,
                name=name,
                paths=paths,
                selected=selected,
                risk=risk,
                category_id=self.id,
            )
            if not selected:
                item.selected = False
            items.append(item)

        return CleanCategory(
            id=self.id,
            name=self.name,
            description=self.description,
            items=items,
            order=self.order,
        )
