"""Attribute clearing helps delete readonly files on Windows."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from custodian.engine.cleaner import CleanEngine
from custodian.engine.models import CleanItem, RiskLevel
from custodian.engine.winpriv import clear_file_attributes, is_elevated


def test_clear_readonly_then_delete(tmp_path: Path):
    root = tmp_path / "locked_cache"
    root.mkdir()
    target = root / "readonly.tmp"
    target.write_bytes(b"x" * 200)
    os.chmod(target, stat.S_IREAD)
    clear_file_attributes(str(target))

    item = CleanItem(
        id="test.readonly",
        name="只读测试",
        paths=[str(root)],
        size_bytes=200,
        selected=True,
        risk=RiskLevel.SAFE,
        action="delete",
    )
    result = CleanEngine().clean([item])
    assert result.freed_bytes >= 200
    assert not target.exists()


def test_is_elevated_bool():
    assert isinstance(is_elevated(), bool)
