"""Present scan results in WPS-like grouped sections."""

from __future__ import annotations

from custodian.engine.models import CleanCategory, ScanResult

# Display group order matching WPS sidebar C盘清理 layout
SECTION_SPECS = [
    ("apps", "常用软件", "软件使用过程中产生的临时文件，删除不影响正常使用"),
    ("wechat", "微信电脑版专清", "清理过期的聊天视频、图片、文件等数据"),
    ("qq", "QQ/TIM电脑版专清", "清理过期的聊天视频、图片、文件等数据"),
    ("windows", "Windows可清理内容", "删除这些内容，不会影响系统正常使用"),
]


def group_for_ui(result: ScanResult) -> list[CleanCategory]:
    """Collapse plugin categories into four WPS-style sections."""
    by_group: dict[str, list] = {key: [] for key, *_ in SECTION_SPECS}
    # Map cleaner group -> items
    # Categories from scan still carry items; infer group from category id prefix / registry
    from custodian.engine.registry import get_registry

    registry = get_registry()
    id_to_group = {c.id: c.group for c in registry.all()}

    for cat in result.categories:
        group = id_to_group.get(cat.id, "windows")
        if group not in by_group:
            by_group[group] = []
        by_group[group].extend(cat.items)

    sections: list[CleanCategory] = []
    for order, (group, name, desc) in enumerate(SECTION_SPECS):
        items = by_group.get(group, [])
        if not items:
            continue
        sections.append(
            CleanCategory(
                id=f"section.{group}",
                name=name,
                description=desc,
                items=items,
                order=order,
            )
        )
    return sections
