"""CleanEngine should permanently remove SAFE cache trees quickly."""

from __future__ import annotations

from pathlib import Path

from custodian.engine.cleaner import CleanEngine
from custodian.engine.models import CleanItem, RiskLevel


def test_clean_deletes_safe_directory(tmp_path: Path):
    root = tmp_path / "cache"
    nested = root / "a" / "b"
    nested.mkdir(parents=True)
    f1 = nested / "x.tmp"
    f1.write_bytes(b"hello" * 100)
    f2 = root / "y.tmp"
    f2.write_bytes(b"world" * 50)

    item = CleanItem(
        id="test.cache",
        name="测试缓存",
        paths=[str(root)],
        size_bytes=f1.stat().st_size + f2.stat().st_size,
        selected=True,
        risk=RiskLevel.SAFE,
        action="delete",
    )

    result = CleanEngine().clean([item], use_recycle_bin=True)
    assert result.deleted_files >= 1
    assert result.freed_bytes >= item.size_bytes
    assert not f1.exists()
    assert not f2.exists()
