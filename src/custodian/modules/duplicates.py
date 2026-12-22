"""Duplicate file finder — size + hash."""

from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from custodian.engine.models import ProgressCallback, format_bytes


@dataclass
class DuplicateGroup:
    size: int
    hash: str
    paths: list[str] = field(default_factory=list)

    @property
    def wasted_bytes(self) -> int:
        if len(self.paths) <= 1:
            return 0
        return self.size * (len(self.paths) - 1)

    @property
    def size_label(self) -> str:
        return format_bytes(self.size)


@dataclass
class DuplicateScanResult:
    groups: list[DuplicateGroup] = field(default_factory=list)
    scanned_files: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def wasted_bytes(self) -> int:
        return sum(g.wasted_bytes for g in self.groups)


def _file_hash(path: str, *, quick: bool = False, chunk: int = 1024 * 1024) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        if quick:
            data = fh.read(chunk)
            h.update(data)
            h.update(str(os.path.getsize(path)).encode())
        else:
            while True:
                data = fh.read(chunk)
                if not data:
                    break
                h.update(data)
    return h.hexdigest()


def find_duplicates(
    roots: list[str],
    *,
    min_size: int = 1024 * 100,
    progress: ProgressCallback | None = None,
) -> DuplicateScanResult:
    result = DuplicateScanResult()
    by_size: dict[int, list[str]] = defaultdict(list)

    files: list[str] = []
    for root in roots:
        p = Path(root)
        if not p.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            # Skip system / reparse
            dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "Windows"}]
            for name in filenames:
                fp = os.path.join(dirpath, name)
                try:
                    size = os.path.getsize(fp)
                except OSError:
                    continue
                if size < min_size:
                    continue
                files.append(fp)
                by_size[size].append(fp)

    candidates = {sz: paths for sz, paths in by_size.items() if len(paths) > 1}
    flat = [fp for paths in candidates.values() for fp in paths]
    total = max(len(flat), 1)
    result.scanned_files = len(files)

    hash_map: dict[tuple[int, str], list[str]] = defaultdict(list)
    for idx, fp in enumerate(flat):
        if progress and idx % 20 == 0:
            progress(f"哈希校验：{fp}", idx / total)
        try:
            digest = _file_hash(fp, quick=False)
            size = os.path.getsize(fp)
            hash_map[(size, digest)].append(fp)
        except OSError as exc:
            result.errors.append(f"{fp}: {exc}")

    for (size, digest), paths in hash_map.items():
        if len(paths) > 1:
            result.groups.append(DuplicateGroup(size=size, hash=digest, paths=paths))

    result.groups.sort(key=lambda g: g.wasted_bytes, reverse=True)
    if progress:
        progress("重复文件扫描完成", 1.0)
    return result
