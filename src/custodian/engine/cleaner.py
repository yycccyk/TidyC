"""Execute cleanup for selected CleanItems."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from send2trash import send2trash

from custodian.engine.audit import AuditLogger
from custodian.engine.models import CleanItem, CleanResult, ProgressCallback, RiskLevel
from custodian.engine.safety import filter_safe_paths, is_protected
from custodian.engine.size import dir_size, file_size
from custodian.engine.winpriv import (
    clear_file_attributes,
    clear_tree_attributes,
    is_elevated,
    try_claim_path,
)


class CleanEngine:
    def clean(
        self,
        items: list[CleanItem],
        *,
        use_recycle_bin: bool = True,
        allow_dangerous: bool = False,
        progress: ProgressCallback | None = None,
    ) -> CleanResult:
        selected = [i for i in items if i.selected and i.size_bytes >= 0]
        result = CleanResult()
        if not selected:
            return result

        with AuditLogger() as audit:
            result.log_path = str(audit.log_path)
            total = max(len(selected), 1)
            for idx, item in enumerate(selected):
                base = idx / total
                span = 1.0 / total
                if progress:
                    progress(f"正在清理：{item.name}", base)

                if item.risk == RiskLevel.DANGEROUS and not allow_dangerous:
                    result.skipped.append(f"{item.name}: 需要确认危险操作")
                    continue

                try:
                    freed, count, failures = self._clean_item(
                        item,
                        use_recycle_bin=use_recycle_bin,
                        audit=audit,
                        progress=progress,
                        progress_base=base,
                        progress_span=span,
                    )
                    result.freed_bytes += freed
                    result.deleted_files += count
                    result.failed.extend(failures)
                except Exception as exc:  # noqa: BLE001
                    result.failed.append(f"{item.name}: {exc}")
                    audit.record(
                        action="error",
                        path=item.id,
                        ok=False,
                        error=str(exc),
                        item_id=item.id,
                    )

            if progress:
                progress("清理完成", 1.0)
        return result

    def _clean_item(
        self,
        item: CleanItem,
        *,
        use_recycle_bin: bool,
        audit: AuditLogger,
        progress: ProgressCallback | None = None,
        progress_base: float = 0.0,
        progress_span: float = 1.0,
    ) -> tuple[int, int, list[str]]:
        action = item.action
        if action == "empty_recycle":
            return self._empty_recycle_bin(audit, item.id)
        if action == "disable_hibernate":
            return self._disable_hibernate(audit, item.id)
        if action == "migrate_pagefile":
            audit.record(
                action="skip_migrate_pagefile",
                path="pagefile.sys",
                ok=True,
                item_id=item.id,
            )
            return 0, 0, []

        safe_paths, blocked = filter_safe_paths(item.paths)
        failures = [f"受保护路径已跳过: {p}" for p in blocked]
        for p in blocked:
            audit.record(
                action="blocked", path=p, ok=False, error="protected", item_id=item.id
            )

        # SAFE cache/temp: permanent delete (fast). Recycle only when requested
        # via action=recycle, or for caution+ items when use_recycle_bin is on.
        permanent = True
        if action == "recycle":
            permanent = False
        elif use_recycle_bin and item.risk != RiskLevel.SAFE:
            permanent = False

        allow_claim = is_elevated()
        freed = 0
        count = 0
        n = max(len(safe_paths), 1)
        for i, path in enumerate(safe_paths):
            if progress:
                progress(
                    f"正在清理：{item.name}",
                    progress_base + progress_span * ((i + 0.5) / n),
                )
            if is_protected(path):
                failures.append(f"受保护: {path}")
                continue

            if not Path(path).exists():
                continue

            before = dir_size(path)
            try:
                removed = self._remove_target(
                    path, permanent=permanent, allow_claim=allow_claim
                )
            except OSError as exc:
                failures.append(f"{path}: {exc}")
                audit.record(
                    action="delete",
                    path=path,
                    size=before,
                    ok=False,
                    error=str(exc),
                    item_id=item.id,
                )
                continue

            after = dir_size(path) if Path(path).exists() else 0
            actual = max(0, before - after)
            freed += actual
            count += removed
            ok = actual > 0 or before == 0
            if before > 0 and actual == 0:
                hint = (
                    "无权限或文件被占用"
                    if is_elevated()
                    else "无权限或文件被占用（可尝试以管理员身份运行）"
                )
                failures.append(f"{hint}: {path}")
                ok = False
            elif after > 0 and actual > 0:
                # Partial clean — not a hard failure
                pass

            audit.record(
                action="delete" if permanent else "recycle",
                path=path,
                size=actual,
                ok=ok,
                error=None if ok else "access_denied_or_in_use",
                item_id=item.id,
            )

        return freed, count, failures

    def _remove_target(
        self, path: str, *, permanent: bool, allow_claim: bool = False
    ) -> int:
        """Delete a file or whole directory tree. Returns approx file count."""
        removed = self._delete_once(path, permanent=permanent)
        p = Path(path)
        if not p.exists():
            return removed

        # Still present: claim ownership when elevated, then retry once.
        if allow_claim and is_elevated():
            try_claim_path(path)
            removed += self._delete_once(path, permanent=permanent)
        return removed

    def _delete_once(self, path: str, *, permanent: bool) -> int:
        p = Path(path)
        if not p.exists():
            return 0

        clear_tree_attributes(str(p))

        if not permanent:
            try:
                send2trash(str(p))
                return 1
            except OSError:
                # Fall through to permanent delete if recycle fails
                pass

        if p.is_file() or p.is_symlink():
            clear_file_attributes(str(p))
            try:
                p.unlink(missing_ok=True)
                return 1
            except OSError:
                return 0

        removed = 0

        def _onerror(func, fp, _exc_info) -> None:  # noqa: ANN001
            try:
                clear_file_attributes(fp)
                os.chmod(fp, 0o700)
                func(fp)
            except OSError:
                pass

        try:
            for dirpath, dirnames, filenames in os.walk(str(p), topdown=False):
                for name in filenames:
                    fp = os.path.join(dirpath, name)
                    try:
                        clear_file_attributes(fp)
                        os.remove(fp)
                        removed += 1
                    except OSError:
                        continue
                for name in dirnames:
                    dp = os.path.join(dirpath, name)
                    try:
                        clear_file_attributes(dp)
                        os.rmdir(dp)
                    except OSError:
                        continue
        except OSError:
            pass

        try:
            if p.is_dir():
                try:
                    clear_file_attributes(str(p))
                    os.rmdir(p)
                except OSError:
                    shutil.rmtree(p, onerror=_onerror, ignore_errors=True)
        except OSError:
            pass
        return removed

    def _empty_recycle_bin(
        self, audit: AuditLogger, item_id: str
    ) -> tuple[int, int, list[str]]:
        failures: list[str] = []
        try:
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Clear-RecycleBin -Force -ErrorAction SilentlyContinue",
                ],
                check=False,
                capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            audit.record(
                action="empty_recycle", path="RecycleBin", ok=True, item_id=item_id
            )
            return 0, 1, failures
        except OSError as exc:
            failures.append(str(exc))
            audit.record(
                action="empty_recycle",
                path="RecycleBin",
                ok=False,
                error=str(exc),
                item_id=item_id,
            )
            return 0, 0, failures

    def _disable_hibernate(
        self, audit: AuditLogger, item_id: str
    ) -> tuple[int, int, list[str]]:
        failures: list[str] = []
        hiber = Path("C:/hiberfil.sys")
        size = file_size(hiber) if hiber.exists() else 0
        try:
            proc = subprocess.run(
                ["powercfg", "/hibernate", "off"],
                check=False,
                capture_output=True,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            ok = proc.returncode == 0
            audit.record(
                action="disable_hibernate",
                path=str(hiber),
                size=size,
                ok=ok,
                error=None if ok else (proc.stderr or proc.stdout),
                item_id=item_id,
            )
            if not ok:
                failures.append(proc.stderr or "powercfg 失败，可能需要管理员权限")
                return 0, 0, failures
            return size, 1, failures
        except OSError as exc:
            failures.append(str(exc))
            return 0, 0, failures
