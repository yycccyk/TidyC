"""Modern Canvas-based UI widgets for TidyC."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from custodian.engine.models import RiskLevel
from custodian.gui.styles import COLORS, FONTS


def _round_rect_points(x0: float, y0: float, x1: float, y1: float, r: float) -> list[float]:
    r = max(2.0, min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
    return [
        x0 + r, y0,
        x1 - r, y0,
        x1, y0,
        x1, y0 + r,
        x1, y1 - r,
        x1, y1,
        x1 - r, y1,
        x0 + r, y1,
        x0, y1,
        x0, y1 - r,
        x0, y0 + r,
        x0, y0,
    ]


class RoundedButton(tk.Canvas):
    """Smooth rounded button rendered on a Canvas."""

    _VARIANTS = {
        "primary": (COLORS["primary"], "white", COLORS["primary_hover"], "white", None),
        "outline": ("#FFFFFF", COLORS["primary_dark"], COLORS["primary_soft"], COLORS["primary_dark"], COLORS["primary"]),
        "subtle": ("#F1F5F9", COLORS["text_secondary"], "#E2E8F0", COLORS["text"], COLORS["border"]),
        "danger": (COLORS["danger"], "white", COLORS["danger_hover"], "white", None),
        "ghost": ("#FFFFFF", COLORS["muted"], "#F1F5F9", COLORS["text"], COLORS["border_soft"]),
    }

    def __init__(
        self,
        master,
        text: str,
        command=None,
        *,
        width: int = 132,
        height: int = 38,
        radius: int = 8,
        variant: str | None = None,
        bg_color: str | None = None,
        fg_color: str | None = None,
        hover_bg: str | None = None,
        hover_color: str | None = None,
        hover_fg: str | None = None,
        border_color: str | None = None,
        font=None,
        outline: bool | None = None,
    ) -> None:
        parent_bg = COLORS["card"]
        try:
            parent_bg = master.cget("bg")
        except tk.TclError:
            pass

        if variant and variant in self._VARIANTS:
            v_bg, v_fg, v_hbg, v_hfg, v_border = self._VARIANTS[variant]
        else:
            v_bg, v_fg, v_hbg, v_hfg, v_border = self._VARIANTS["primary"]

        if outline is None:
            outline = bool(border_color) and (bg_color or "").upper() in {"#FFFFFF", "WHITE"}

        self._bg = bg_color or v_bg
        self._fg = fg_color or ((border_color or COLORS["primary_dark"]) if outline else v_fg)
        self._hover_bg = hover_bg or hover_color or (COLORS["primary_soft"] if outline else v_hbg)
        self._hover_fg = hover_fg or (self._fg if outline else v_hfg)
        self._border = border_color or (COLORS["primary"] if outline else v_border)
        self._outline = outline or (variant in {"outline", "subtle", "ghost"})

        self._min_w = width
        self._min_h = height
        self._radius = radius
        self._text = text
        self._command = command
        self._font = font or FONTS["btn"]
        self._enabled = True
        self._hovered = False
        self._pressed = False

        super().__init__(
            master,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._tk_font = tkfont.Font(root=self, font=self._font)
        self._sync_size()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._redraw()

    def _sync_size(self) -> None:
        text_w = self._tk_font.measure(self._text)
        text_h = self._tk_font.metrics("linespace")
        pad_x = 18 if self._min_h <= 30 else 28
        pad_y = 10 if self._min_h <= 30 else 14
        self._btn_w = max(self._min_w, text_w + pad_x)
        self._btn_h = max(self._min_h, text_h + pad_y)
        super().configure(width=self._btn_w, height=self._btn_h)

    def set_parent_bg(self, bg: str) -> None:
        super().configure(bg=bg)

    def _redraw(self) -> None:
        self.delete("all")
        if not self._enabled:
            fill = "#F1F5F9" if self._outline else "#CBD5E1"
            fg = "#94A3B8" if self._outline else "#F8FAFC"
            border = "#E2E8F0" if self._outline else ""
        elif self._pressed:
            fill = self._hover_bg
            fg = self._hover_fg
            border = self._border or ""
        elif self._hovered:
            fill = self._hover_bg
            fg = self._hover_fg
            border = self._border or ""
        else:
            fill = self._bg
            fg = self._fg
            border = self._border or ""

        pad = 1.5
        pts = _round_rect_points(
            pad, pad, self._btn_w - pad, self._btn_h - pad, self._radius
        )
        self.create_polygon(
            pts,
            smooth=True,
            splinesteps=36,
            fill=fill,
            outline=border if border else fill,
            width=1.2 if border else 0,
        )
        self.create_text(
            self._btn_w / 2.0,
            self._btn_h / 2.0,
            text=self._text,
            fill=fg,
            font=self._font,
        )

    def _on_enter(self, _event=None) -> None:
        if self._enabled:
            self._hovered = True
            self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event=None) -> None:
        if self._enabled:
            self._pressed = True
            self._redraw()

    def _on_release(self, event=None) -> None:
        was_pressed = self._pressed
        self._pressed = False
        if not self._enabled:
            self._redraw()
            return
        inside = (
            event is not None
            and 0 <= event.x <= self._btn_w
            and 0 <= event.y <= self._btn_h
        )
        self._hovered = inside
        self._redraw()
        if was_pressed and inside and self._command:
            self._command()

    def configure(self, cnf=None, **kwargs):  # noqa: A003
        if cnf:
            kwargs.update(cnf)
        need_redraw = False
        if "state" in kwargs:
            state = kwargs.pop("state")
            self._enabled = str(state) not in {"disabled", str(tk.DISABLED)}
            super().configure(cursor="hand2" if self._enabled else "arrow")
            need_redraw = True
        if "text" in kwargs:
            self._text = str(kwargs.pop("text"))
            self._sync_size()
            need_redraw = True
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        res = super().configure(**kwargs) if kwargs else None
        if need_redraw:
            self._redraw()
        return res

    config = configure


SoftButton = RoundedButton


class CanvasCheck(tk.Canvas):
    """Crisp anti-aliased-looking Canvas checkbox with checkmark."""

    def __init__(
        self,
        master,
        variable: tk.BooleanVar,
        *,
        size: int = 20,
        command=None,
        bg: str | None = None,
    ) -> None:
        parent_bg = bg or COLORS["card"]
        if bg is None:
            try:
                parent_bg = master.cget("bg")
            except tk.TclError:
                pass
        self._size = size
        self.variable = variable
        self.command = command
        self._hovered = False

        super().__init__(
            master,
            width=size,
            height=size,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<ButtonRelease-1>", self._toggle)
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self._trace_id = variable.trace_add("write", lambda *_: self.refresh())
        self.bind("<Destroy>", self._on_destroy)
        self.refresh()

    def _on_destroy(self, _event=None) -> None:
        try:
            self.variable.trace_remove("write", self._trace_id)
        except (tk.TclError, ValueError):
            pass

    def set_bg(self, bg: str) -> None:
        super().configure(bg=bg)

    def _set_hover(self, on: bool) -> None:
        self._hovered = on
        self.refresh()

    def _toggle(self, _event=None) -> None:
        self.variable.set(not self.variable.get())
        self.refresh()
        if self.command:
            self.command()

    def refresh(self) -> None:
        self.delete("all")
        s = self._size
        checked = bool(self.variable.get())
        if checked:
            fill = COLORS["primary_hover"] if self._hovered else COLORS["primary"]
            border = fill
        else:
            fill = "#FFFFFF"
            border = COLORS["primary"] if self._hovered else "#CBD5E1"

        pts = _round_rect_points(1.5, 1.5, s - 1.5, s - 1.5, max(4.0, s * 0.25))
        self.create_polygon(
            pts,
            smooth=True,
            splinesteps=24,
            fill=fill,
            outline=border,
            width=1.5,
        )
        if checked:
            self.create_line(
                s * 0.27,
                s * 0.52,
                s * 0.44,
                s * 0.69,
                s * 0.74,
                s * 0.33,
                fill="white",
                width=2.2,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )


BigCheck = CanvasCheck


class PillBadge(tk.Label):
    """Compact colored pill badge for risk level or privilege status."""

    def __init__(
        self,
        master,
        text: str,
        *,
        bg: str = COLORS["safe_bg"],
        fg: str = COLORS["safe_fg"],
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            text=text,
            font=FONTS["tiny"],
            bg=bg,
            fg=fg,
            padx=6,
            pady=1,
            bd=0,
            **kwargs,
        )


def risk_badge(master, risk: RiskLevel) -> PillBadge:
    if risk == RiskLevel.SAFE:
        return PillBadge(master, "安全", bg=COLORS["safe_bg"], fg=COLORS["safe_fg"])
    if risk == RiskLevel.CAUTION:
        return PillBadge(master, "谨慎", bg=COLORS["caution_bg"], fg=COLORS["caution_fg"])
    return PillBadge(master, "高风险", bg=COLORS["danger_bg"], fg=COLORS["danger_fg"])


class DiskUsageBar(tk.Canvas):
    """Smooth pill progress / disk usage bar."""

    def __init__(self, master, *, height: int = 10, bg: str = COLORS["card"]) -> None:
        super().__init__(
            master,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._h = height
        self._mode = "disk"  # "disk" | "progress"
        self._used_ratio = 0.0
        self._reclaim_ratio = 0.0
        self._progress = 0.0
        self.bind("<Configure>", lambda _e: self._redraw())

    def set_disk(self, used_ratio: float, reclaim_ratio: float = 0.0) -> None:
        self._mode = "disk"
        self._used_ratio = max(0.0, min(1.0, used_ratio))
        self._reclaim_ratio = max(0.0, min(self._used_ratio, reclaim_ratio))
        self._redraw()

    def set_progress(self, fraction: float) -> None:
        self._mode = "progress"
        self._progress = max(0.0, min(1.0, fraction))
        self._redraw()

    def _draw_pill(self, x0: float, x1: float, fill: str) -> None:
        if x1 - x0 < 2:
            return
        r = self._h / 2.0
        pts = _round_rect_points(x0, 0, x1, self._h, min(r, (x1 - x0) / 2.0))
        self.create_polygon(pts, smooth=True, splinesteps=24, fill=fill, outline=fill)

    def _redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 20)
        self._draw_pill(0, w, COLORS["track"])

        if self._mode == "progress":
            if self._progress > 0:
                fill_w = max(self._h, w * self._progress)
                self._draw_pill(0, min(w, fill_w), COLORS["primary"])
            return

        if self._used_ratio > 0:
            used_w = max(self._h, w * self._used_ratio)
            if self._used_ratio >= 0.92:
                bar_color = COLORS["danger"]
            elif self._used_ratio >= 0.85:
                bar_color = COLORS["warn"]
            else:
                bar_color = "#3B82F6"
            self._draw_pill(0, min(w, used_w), bar_color)

            if self._reclaim_ratio > 0:
                rec_w = max(8.0, w * self._reclaim_ratio)
                x0 = max(0.0, min(w, used_w) - rec_w)
                self._draw_pill(x0, min(w, used_w), COLORS["primary"])


class NavButton(tk.Frame):
    """Sidebar navigation row with left accent strip and optional pill count."""

    def __init__(
        self,
        master,
        text: str,
        icon_text: str,
        command,
        *,
        badge: str | None = None,
    ) -> None:
        super().__init__(master, bg=COLORS["sidebar"], cursor="hand2", height=40)
        self.pack_propagate(False)
        self._command = command
        self._active = False
        self._hovered = False

        self._bar = tk.Frame(self, width=3, bg=COLORS["sidebar"])
        self._bar.pack(side="left", fill="y", pady=6)

        self._icon = tk.Label(
            self,
            text=icon_text,
            font=("Segoe UI Symbol", 11),
            bg=COLORS["sidebar"],
            fg=COLORS["sidebar_muted"],
            width=2,
            cursor="hand2",
        )
        self._icon.pack(side="left", padx=(10, 4))

        self._lbl = tk.Label(
            self,
            text=text,
            font=FONTS["body"],
            bg=COLORS["sidebar"],
            fg=COLORS["sidebar_text"],
            anchor="w",
            cursor="hand2",
        )
        self._lbl.pack(side="left", fill="x", expand=True)

        self._badge = tk.Label(
            self,
            text=badge or "",
            font=FONTS["tiny"],
            bg="#E2E8F0",
            fg=COLORS["sidebar_text"],
            padx=6,
            pady=1,
            cursor="hand2",
        )
        if badge is not None:
            self._badge.pack(side="right", padx=(0, 10))

        for w in (self, self._bar, self._icon, self._lbl, self._badge):
            w.bind("<Enter>", lambda _e: self._set_hover(True))
            w.bind("<Leave>", self._on_leave)
            w.bind("<ButtonRelease-1>", lambda _e: self._command())

    def set_active(self, active: bool) -> None:
        self._active = active
        self._paint()

    def set_badge(self, text: str | None) -> None:
        if text:
            self._badge.configure(text=text)
            if not self._badge.winfo_ismapped():
                self._badge.pack(side="right", padx=(0, 10))
        else:
            self._badge.pack_forget()
        self._paint()

    def _set_hover(self, on: bool) -> None:
        self._hovered = on
        self._paint()

    def _on_leave(self, event=None) -> None:
        if event is not None:
            try:
                x, y = self.winfo_pointerxy()
                w = self.winfo_containing(x, y)
                while w is not None:
                    if w is self:
                        return
                    w = getattr(w, "master", None)
            except tk.TclError:
                pass
        self._set_hover(False)

    def _paint(self) -> None:
        if self._active:
            bg = COLORS["sidebar_active"]
            fg = COLORS["sidebar_active_fg"]
            bar = COLORS["primary"]
            font = FONTS["body_bold"]
            badge_bg = "#D1FAE5"
            badge_fg = COLORS["primary_dark"]
        elif self._hovered:
            bg = COLORS["sidebar_hover"]
            fg = COLORS["text"]
            bar = bg
            font = FONTS["body"]
            badge_bg = "#CBD5E1"
            badge_fg = COLORS["text"]
        else:
            bg = COLORS["sidebar"]
            fg = COLORS["sidebar_text"]
            bar = bg
            font = FONTS["body"]
            badge_bg = "#E2E8F0"
            badge_fg = COLORS["sidebar_muted"]

        self.configure(bg=bg)
        self._bar.configure(bg=bar)
        self._icon.configure(bg=bg, fg=fg if self._active else COLORS["sidebar_muted"])
        self._lbl.configure(bg=bg, fg=fg, font=font)
        self._badge.configure(bg=badge_bg, fg=badge_fg)
