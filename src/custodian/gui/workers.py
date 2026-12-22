"""Background workers using threading + tk callbacks."""

from __future__ import annotations

import threading
import time
from typing import Callable

from custodian.engine.cleaner import CleanEngine
from custodian.engine.models import CleanItem
from custodian.engine.present import group_for_ui
from custodian.engine.scanner import ScanEngine
from custodian.modules.duplicates import find_duplicates
from custodian.modules.large_files import find_large_files, migrate_file
from custodian.modules.privacy import clean_privacy, scan_privacy


def _run(
    target: Callable,
    *,
    on_ok: Callable,
    on_err: Callable,
    schedule: Callable,
) -> None:
    def wrapper() -> None:
        try:
            result = target()
            schedule(lambda r=result: on_ok(r))
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            schedule(lambda m=msg: on_err(m))

    threading.Thread(target=wrapper, daemon=True).start()


def _throttled_progress(on_progress, schedule, *, min_interval: float = 0.15):
    """Return a progress callback that marshals to UI thread without flooding."""
    lock = threading.Lock()
    state = {"last": 0.0}

    def emit(message: str, value: float) -> None:
        now = time.monotonic()
        with lock:
            force = value >= 0.999
            if not force and now - state["last"] < min_interval:
                return
            state["last"] = now
        schedule(lambda m=message, v=value: on_progress(m, v))

    return emit


def start_scan(*, on_progress, on_ok, on_err, schedule) -> None:
    progress = _throttled_progress(on_progress, schedule)

    def work():
        engine = ScanEngine()
        result = engine.scan(progress=progress)
        result.categories = group_for_ui(result)
        return result

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_clean(
    items: list[CleanItem],
    *,
    allow_dangerous: bool,
    on_progress,
    on_ok,
    on_err,
    schedule,
) -> None:
    progress = _throttled_progress(on_progress, schedule)

    def work():
        return CleanEngine().clean(
            items,
            allow_dangerous=allow_dangerous,
            progress=progress,
        )

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_duplicate_scan(roots, min_size, *, on_progress, on_ok, on_err, schedule):
    progress = _throttled_progress(on_progress, schedule)

    def work():
        return find_duplicates(roots, min_size=min_size, progress=progress)

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_large_scan(roots, min_size, *, on_progress, on_ok, on_err, schedule):
    progress = _throttled_progress(on_progress, schedule)

    def work():
        return find_large_files(roots, min_size=min_size, progress=progress)

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_privacy_scan(*, on_progress, on_ok, on_err, schedule):
    progress = _throttled_progress(on_progress, schedule)

    def work():
        return scan_privacy(progress=progress)

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_privacy_clean(items, *, on_progress, on_ok, on_err, schedule):
    progress = _throttled_progress(on_progress, schedule)

    def work():
        return clean_privacy(items, progress=progress)

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)


def start_migrate(src, dest_dir, *, on_ok, on_err, schedule):
    def work():
        return migrate_file(src, dest_dir)

    _run(work, on_ok=on_ok, on_err=on_err, schedule=schedule)
