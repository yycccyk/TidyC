"""Deletion audit log — records what was removed for transparency."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path


def default_log_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    path = base / "Custodian" / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


class AuditLogger:
    def __init__(self, log_dir: Path | None = None) -> None:
        self.log_dir = log_dir or default_log_dir()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_path = self.log_dir / f"clean_{stamp}.jsonl"
        self._fh = open(self.log_path, "a", encoding="utf-8", buffering=1)
        self._writes = 0

    def record(
        self,
        *,
        action: str,
        path: str,
        size: int = 0,
        ok: bool = True,
        error: str | None = None,
        item_id: str | None = None,
    ) -> None:
        entry = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "action": action,
            "path": path,
            "size": size,
            "ok": ok,
            "error": error,
            "item_id": item_id,
        }
        self._fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._writes += 1
        # Avoid fsync-style flush on every tiny file delete
        if self._writes % 32 == 0 or not ok:
            self._fh.flush()

    def close(self) -> None:
        try:
            self._fh.flush()
            self._fh.close()
        except OSError:
            pass

    def __enter__(self) -> AuditLogger:
        return self

    def __exit__(self, *args) -> None:
        self.close()
