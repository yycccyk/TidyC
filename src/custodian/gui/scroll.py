"""Shared mouse-wheel routing for stacked pages / dialogs."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

_Handler = Callable[[tk.Event], None]
_active: _Handler | None = None
_bound_root: tk.Misc | None = None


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
    if not pointer_over(canvas):
        return
    steps = int(-1 * (event.delta / 120))
    if steps == 0:
        steps = -1 if event.delta > 0 else 1
    canvas.yview_scroll(steps * factor, "units")
