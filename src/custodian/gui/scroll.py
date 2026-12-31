"""Shared mouse-wheel routing with frame-coalesced smooth scrolling."""

from __future__ import annotations

import time
import tkinter as tk
from typing import Callable
from weakref import WeakKeyDictionary

_Handler = Callable[[tk.Event], None]
_active: _Handler | None = None
_bound_root: tk.Misc | None = None
_last_scroll_ts: float = 0.0
_pending_units: WeakKeyDictionary[tk.Canvas, int] = WeakKeyDictionary()
_pending_jobs: WeakKeyDictionary[tk.Canvas, str] = WeakKeyDictionary()


def install(root: tk.Misc) -> None:
    global _bound_root
    if _bound_root is root:
        return
    _bound_root = root
    root.bind_all("<MouseWheel>", _dispatch)


def set_active(handler: _Handler | None) -> None:
    global _active
    _active = handler


def get_active() -> _Handler | None:
    return _active


def is_scrolling(window_sec: float = 0.12) -> bool:
    """Return True briefly after wheel activity so hover checks pause during scroll."""
    return (time.monotonic() - _last_scroll_ts) < window_sec


def _dispatch(event: tk.Event) -> None:
    if _active is not None:
        _active(event)


def pointer_over(widget: tk.Misc) -> bool:
    try:
        x, y = widget.winfo_pointerxy()
        cx, cy = widget.winfo_rootx(), widget.winfo_rooty()
        cw, ch = widget.winfo_width(), widget.winfo_height()
        return cx <= x <= cx + cw and cy <= y <= cy + ch
    except tk.TclError:
        return False


def scroll_canvas(canvas: tk.Canvas, event: tk.Event, *, factor: int = 3) -> None:
    global _last_scroll_ts
    if not pointer_over(canvas):
        return
    _last_scroll_ts = time.monotonic()

    steps = int(-1 * (event.delta / 120))
    if steps == 0:
        steps = -1 if event.delta > 0 else 1

    try:
        inc = str(canvas.cget("yscrollincrement")).strip()
        if inc in {"", "0", "0.0"}:
            canvas.configure(yscrollincrement=20)
    except tk.TclError:
        pass

    _pending_units[canvas] = _pending_units.get(canvas, 0) + steps * factor
    if canvas in _pending_jobs:
        return

    def _flush() -> None:
        _pending_jobs.pop(canvas, None)
        units = _pending_units.pop(canvas, 0)
        if units:
            try:
                canvas.yview_scroll(units, "units")
            except tk.TclError:
                pass

    try:
        _pending_jobs[canvas] = canvas.after_idle(_flush)
    except tk.TclError:
        _pending_units.pop(canvas, None)
