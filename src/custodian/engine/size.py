"""Directory / file size helpers."""

from __future__ import annotations

import os
from pathlib import Path


def file_size(path: str | Path) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def dir_size(path: str | Path, *, follow_symlinks: bool = False) -> int:
    """Recursively sum file sizes under path. Returns 0 if missing."""
    root = Path(path)
    if not root.exists():
        return 0
    if root.is_file():
        return file_size(root)

    total = 0
    try:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=follow_symlinks):
            # Skip reparse points / junctions when not following links
            if not follow_symlinks:
                dirnames[:] = [
                    d
                    for d in dirnames
                    if not _is_reparse_point(os.path.join(dirpath, d))
                ]
            for name in filenames:
                fp = os.path.join(dirpath, name)
                try:
                    if follow_symlinks or not os.path.islink(fp):
                        total += os.path.getsize(fp)
                except OSError:
                    continue
    except OSError:
        pass
    return total


def paths_size(paths: list[str]) -> int:
    return sum(dir_size(p) for p in paths)


def _is_reparse_point(path: str) -> bool:
    try:
        # On Windows, junctions/reparse points often report as directories
        # but following them can recurse forever.
        if os.path.islink(path):
            return True
        attrs = os.stat(path, follow_symlinks=False).st_file_attributes  # type: ignore[attr-defined]
        # FILE_ATTRIBUTE_REPARSE_POINT = 0x400
        return bool(attrs & 0x400)
    except (OSError, AttributeError):
        return False


def collect_files(paths: list[str]) -> list[str]:
    """Expand dirs into concrete file paths."""
    files: list[str] = []
    for path in paths:
        p = Path(path)
        if not p.exists():
            continue
        if p.is_file():
            files.append(str(p))
            continue
        try:
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = [
                    d
                    for d in dirnames
                    if not _is_reparse_point(os.path.join(dirpath, d))
                ]
                for name in filenames:
                    files.append(os.path.join(dirpath, name))
        except OSError:
            continue
    return files
