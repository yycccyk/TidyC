from __future__ import annotations

import os
from pathlib import Path

from custodian.cleaners.common import make_item, roaming_appdata, user_profile
from custodian.engine.base import BaseCleaner
from custodian.engine.models import CleanCategory, CleanItem, ProgressCallback, RiskLevel


def _wechat_roots() -> list[Path]:
    candidates = [
        Path(roaming_appdata("Tencent", "WeChat")),
        Path(roaming_appdata("Tencent", "xwechat")),
        Path(user_profile("Documents", "WeChat Files")),
        Path(user_profile("Documents", "xwechat_files")),
    ]
    # Also check common custom doc roots via env
    docs = os.environ.get("WeChatFilesPath")
    if docs:
        candidates.append(Path(docs))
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
    # de-dupe
    seen: set[str] = set()
    out: list[str] = []
    for p in found:
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


class WeChatCleaner(BaseCleaner):
    id = "apps.wechat"
    name = "微信电脑版专清"
    description = "清理过期的聊天视频、图片、文件等数据"
    group = "wechat"
    order = 20

    def is_available(self) -> bool:
        return bool(_wechat_roots())

    def scan(self, progress: ProgressCallback | None = None) -> CleanCategory:
        roots = _wechat_roots()
        rules: list[tuple[str, str, list[str], bool, RiskLevel]] = [
            (
                "apps.wechat.logs",
                "日志文件",
                _collect_under(roots, "log", "Log", "**/log", "**/Log", "**/logs"),
                True,
                RiskLevel.SAFE,
            ),
            (
                "apps.wechat.cache",
                "缓存文件",
                _collect_under(
                    roots,
                    "Cache",
                    "**/Cache",
                    "**/cache",
                    "**/webcache",
                    "**/WebCache",
                ),
                True,
                RiskLevel.SAFE,
            ),
            (
                "apps.wechat.images",
                "聊天图片",
                _collect_under(
                    roots,
                    "**/FileStorage/Image",
                    "**/FileStorage/MsgAttach",
                    "**/Image",
                    "**/msg/attach",
                ),
                False,
                RiskLevel.CAUTION,
            ),
            (
                "apps.wechat.videos",
                "聊天视频",
                _collect_under(
                    roots,
                    "**/FileStorage/Video",
                    "**/Video",
                    "**/msg/video",
                ),
                False,
                RiskLevel.CAUTION,
            ),
            (
                "apps.wechat.files",
                "接收的文件",
                _collect_under(
                    roots,
                    "**/FileStorage/File",
                    "**/File",
                    "**/msg/file",
                ),
                False,
                RiskLevel.DANGEROUS,
            ),
            (
                "apps.wechat.backup",
                "微信备份",
                _collect_under(roots, "**/BackupFiles", "**/Backup", "**/backup"),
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
