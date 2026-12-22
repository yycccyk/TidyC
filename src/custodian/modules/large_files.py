"""Large file scanner and migrate helper."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from custodian.engine.models import ProgressCallback, format_bytes


@dataclass
class LargeFile:
    path: str
    size: int

    @property
    def size_label(self) -> str:
        return format_bytes(self.size)


@dataclass
class LargeFileScanResult:
    files: list[LargeFile] = field(default_factory=list)
    scanned: int = 0
    errors: list[str] = field(default_factory=list)


def find_large_files(
    roots: list[str],
    *,
    min_size: int = 100 * 1024 * 1024,
    limit: int = 200,
    progress: ProgressCallback | None = None,
) -> LargeFileScanResult:
    result = LargeFileScanResult()
    found: list[LargeFile] = []

    all_roots = [Path(r) for r in roots if Path(r).exists()]
    # Rough progress by walking
    for root in all_roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [
                d
                for d in dirnames
                if d.lower() not in {"$recycle.bin", "system volume information"}
            ]
            for name in filenames:
                fp = os.path.join(dirpath, name)
                result.scanned += 1
                if result.scanned % 500 == 0 and progress:
                    progress(fp, 0.5)
                try:
                    size = os.path.getsize(fp)
                except OSError as exc:
                    result.errors.append(f"{fp}: {exc}")
                    continue
                if size >= min_size:
                    found.append(LargeFile(path=fp, size=size))

    found.sort(key=lambda f: f.size, reverse=True)
    result.files = found[:limit]
    if progress:
        progress("大文件扫描完成", 1.0)
    return result


def migrate_file(src: str, dest_dir: str) -> str:
    """Move file to destination directory; returns new path."""
    dest_root = Path(dest_dir)
    dest_root.mkdir(parents=True, exist_ok=True)
    src_path = Path(src)
    dest = dest_root / src_path.name
    if dest.exists():
        stem, suffix = src_path.stem, src_path.suffix
        n = 1
        while True:
            candidate = dest_root / f"{stem}_{n}{suffix}"
            if not candidate.exists():
                dest = candidate
                break
            n += 1
    shutil.move(str(src_path), str(dest))
    return str(dest)
