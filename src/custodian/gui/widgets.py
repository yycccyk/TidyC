"""Reusable polished tk widgets — soft hover buttons & big checks."""

from __future__ import annotations

import tkinter as tk

from custodian.gui.styles import COLORS, FONTS


class SoftButton(tk.Frame):
    """Crisp flat button with border + hover (no jagged canvas arcs)."""

    def __init__(
        self,
        master,
        text: str,
        command=None,
        *,
        width: int = 148,
        height: int = 46,
        bg_color: str = COLORS["primary"],
        fg_color: str = "white",
        hover_bg: str | None = None,
        hover_color: str | None = None,  # alias
        hover_fg: str | None = None,
        border_color: str | None = None,
        font=None,
        outline: bool | None = None,
        radius: int = 0,  # ignored; kept for call-site compatibility
    ) -> None:
        _ = radius
        parent_bg = "#FFFFFF"
        try:
            parent_bg = master.cget("bg")
        except tk.TclError:
            pass

        # Outline style: white fill + colored border
        if outline is None:
            outline = bool(border_color) and bg_color.upper() in {"#FFFFFF", "WHITE"}
        self._outline = outline
        self._bg = "#FFFFFF" if outline else bg_color
        self._fg = (border_color or COLORS["primary"]) if outline else fg_color
        self._hover_bg = hover_bg or hover_color or (
            "#E8F8F0" if outline else COLORS["primary_hover"]
        )
        self._hover_fg = hover_fg or self._fg
        self._border = border_color or COLORS["primary"]
        self._command = command
        self._enabled = True
        self._font = font or FONTS["btn"]

        super().__init__(
            master,
            bg=self._border if outline else parent_bg,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.pack_propagate(False)

        # Inner pad creates a soft "rounded" inset look
        pad = 2 if outline else 0
        self._inner = tk.Frame(self, bg=self._bg, highlightthickness=0, bd=0)
        self._inner.pack(fill="both", expand=True, padx=pad, pady=pad)

        self._label = tk.Label(
            self._inner,
            text=text,
            bg=self._bg,
            fg=self._fg,
            font=self._font,
            cursor="hand2",
        )
        self._label.place(relx=0.5, rely=0.5, anchor="center")

        for w in (self, self._inner, self._label):
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)
            w.bind("<ButtonRelease-1>", self._on_click)

    def _paint(self, bg: str, fg: str, border: str | None = None) -> None:
        if self._outline:
            self.configure(bg=border or self._border)
        self._inner.configure(bg=bg)
        self._label.configure(bg=bg, fg=fg)

    def _on_enter(self, _event=None) -> None:
        if not self._enabled:
            return
        if self._outline:
            self._paint(self._hover_bg, self._border, self._border)
        else:
            self._paint(self._hover_bg, self._hover_fg)

    def _on_leave(self, event=None) -> None:
        # Avoid flicker when moving between inner widgets
        if event is not None:
            try:
                x, y = self.winfo_pointerxy()
                if self.winfo_containing(x, y) in (self, self._inner, self._label):
                    return
            except tk.TclError:
                pass
        if not self._enabled:
            self._paint("#A9D4BF", "#F0FFF7", "#A9D4BF")
            return
        self._paint(self._bg, self._fg, self._border)

    def _on_click(self, _event=None) -> None:
        if self._enabled and self._command:
            self._command()

    def configure(self, cnf=None, **kwargs):  # noqa: A003
        if cnf:
            kwargs.update(cnf)
        if "state" in kwargs:
            state = kwargs.pop("state")
            self._enabled = str(state) not in {"disabled", str(tk.DISABLED)}
            if self._enabled:
                super().configure(cursor="hand2")
                self._label.configure(cursor="hand2")
                self._paint(self._bg, self._fg, self._border)
            else:
                super().configure(cursor="arrow")
                self._label.configure(cursor="arrow")
                self._paint("#A9D4BF", "#F0FFF7", "#A9D4BF")
        if "text" in kwargs:
            self._label.configure(text=kwargs.pop("text"))
        if kwargs:
            return super().configure(**kwargs)
        return None

    config = configure


# Back-compat alias used across the app
RoundedButton = SoftButton


class BigCheck(tk.Label):
    """Large custom checkbox badge with hover ring."""

    def __init__(
        self,
        master,
        variable: tk.BooleanVar,
        *,
        size: int = 24,
        command=None,
        **kwargs,
    ):
        bg = kwargs.pop("bg", COLORS["card"])
        super().__init__(
            master,
            width=2,
            font=("Segoe UI", max(12, size // 2), "bold"),
            cursor="hand2",
            bg=bg,
            **kwargs,
        )
        self.variable = variable
        self.command = command
        self._rest_bg = bg
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        variable.trace_add("write", lambda *_: self.refresh())
        self.refresh()

    def refresh(self) -> None:
        if self.variable.get():
            self.configure(text="✓", bg=COLORS["primary"], fg="white", relief="flat", bd=0)
        else:
            self.configure(text="", bg="#FFFFFF", fg=COLORS["primary"], relief="solid", bd=2)

    def _hover(self, on: bool) -> None:
        if self.variable.get():
            self.configure(bg=COLORS["primary_hover"] if on else COLORS["primary"])
        else:
            self.configure(highlightbackground=COLORS["primary"] if on else COLORS["border"])

    def _toggle(self, _event=None) -> None:
        self.variable.set(not self.variable.get())
        self.refresh()
        if self.command:
            self.command()
