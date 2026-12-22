"""Privacy cleanup — browser history, recent docs, jump lists, etc."""

from __future__ import annotations

from dataclasses import dataclass, field

from custodian.cleaners.common import (
    category_from_rules,
    local_appdata,
    roaming_appdata,
    user_profile,
)
from custodian.engine.cleaner import CleanEngine
from custodian.engine.models import CleanItem, CleanResult, ProgressCallback, RiskLevel


@dataclass
class PrivacyScanResult:
    items: list[CleanItem] = field(default_factory=list)

    @property
    def total_bytes(self) -> int:
        return sum(i.size_bytes for i in self.items)

    @property
    def selected_bytes(self) -> int:
        return sum(i.size_bytes for i in self.items if i.selected)

    @property
    def count(self) -> int:
        return sum(1 for i in self.items if i.size_bytes > 0 or i.paths)


def scan_privacy(progress: ProgressCallback | None = None) -> PrivacyScanResult:
    rules = [
        {
            "id": "privacy.recent_docs",
            "name": "最近使用的文档",
            "paths": [
                roaming_appdata("Microsoft", "Windows", "Recent"),
                user_profile("Recent"),
            ],
            "selected": True,
            "risk": RiskLevel.CAUTION,
        },
        {
            "id": "privacy.jumplists",
            "name": "跳转列表",
            "paths": [
                roaming_appdata(
                    "Microsoft", "Windows", "Recent", "AutomaticDestinations"
                ),
                roaming_appdata(
                    "Microsoft", "Windows", "Recent", "CustomDestinations"
                ),
            ],
            "selected": True,
            "risk": RiskLevel.SAFE,
        },
        {
            "id": "privacy.edge_history",
            "name": "Edge 历史记录相关缓存",
            "paths": [
                local_appdata(
                    "Microsoft", "Edge", "User Data", "Default", "History"
                ),
                local_appdata(
                    "Microsoft", "Edge", "User Data", "Default", "History-journal"
                ),
                local_appdata(
                    "Microsoft", "Edge", "User Data", "Default", "Top Sites"
                ),
            ],
            "selected": False,
            "risk": RiskLevel.CAUTION,
        },
        {
            "id": "privacy.prefetch",
            "name": "预读取痕迹",
            "paths": [r"C:\Windows\Prefetch"],
            "selected": True,
            "risk": RiskLevel.SAFE,
            "requires_admin": True,
        },
        {
            "id": "privacy.thumbnail",
            "name": "缩略图痕迹",
            "paths": [
                local_appdata("Microsoft", "Windows", "Explorer", "thumbcache_*.db"),
            ],
            "selected": True,
            "risk": RiskLevel.SAFE,
        },
        {
            "id": "privacy.run_mru",
            "name": "运行对话框历史",
            "paths": [],  # registry-backed; listed for awareness
            "selected": False,
            "risk": RiskLevel.CAUTION,
            "description": "注册表 RunMRU 需手动清理，当前版本仅占位",
        },
        {
            "id": "privacy.clipboard",
            "name": "剪贴板历史缓存",
            "paths": [
                local_appdata("Microsoft", "Windows", "Clipboard"),
            ],
            "selected": True,
            "risk": RiskLevel.SAFE,
        },
        {
            "id": "privacy.temp_traces",
            "name": "临时隐私痕迹",
            "paths": [
                local_appdata("Temp"),
            ],
            "selected": True,
            "risk": RiskLevel.SAFE,
        },
    ]

    cat = category_from_rules(
        category_id="privacy",
        name="隐私清理",
        description="清理使用痕迹与历史记录",
        rules=rules,
        progress=progress,
    )
    # Force unselected for rules marked selected=False
    for item, rule in zip(cat.items, rules):
        if not rule.get("selected", True):
            item.selected = False
        if rule.get("description"):
            item.description = rule["description"]

    return PrivacyScanResult(items=cat.items)


def clean_privacy(
    items: list[CleanItem],
    *,
    progress: ProgressCallback | None = None,
) -> CleanResult:
    return CleanEngine().clean(items, use_recycle_bin=True, progress=progress)
