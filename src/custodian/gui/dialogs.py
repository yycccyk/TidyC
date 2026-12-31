"""Polished confirmation & info dialogs."""

from __future__ import annotations

import tkinter as tk

from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import RoundedButton


class ConfirmDialog(tk.Toplevel):
    """Modern confirm dialog with semantic icon + 取消 / 确定."""

    def __init__(
        self,
        master,
        *,
        title: str = "TidyC",
        message: str,
        ok_text: str = "确定",
        cancel_text: str = "取消",
        kind: str = "warning",  # warning | danger | info
    ) -> None:
        super().__init__(master)
        self.result = False
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=COLORS["card"])
        self.transient(master)
        self.grab_set()

        outer = tk.Frame(self, bg=COLORS["card"], padx=24, pady=22)
        outer.pack(fill="both", expand=True)

        body = tk.Frame(outer, bg=COLORS["card"])
        body.pack(fill="x", pady=(0, 22))

        icon_color = {
            "danger": COLORS["danger"],
            "info": COLORS["link"],
            "warning": COLORS["warn"],
        }.get(kind, COLORS["warn"])
        icon_char = "×" if kind == "danger" else ("i" if kind == "info" else "!")

        badge = tk.Canvas(body, width=44, height=44, bg=COLORS["card"], highlightthickness=0)
        badge.pack(side="left", padx=(0, 14), anchor="n")
        badge.create_oval(3, 3, 41, 41, fill=icon_color, outline="")
        badge.create_text(22, 22, text=icon_char, fill="white", font=("Segoe UI", 20, "bold"))

        text_col = tk.Frame(body, bg=COLORS["card"])
        text_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            text_col,
            text=title,
            font=FONTS["h2"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        tk.Label(
            text_col,
            text=message,
            font=FONTS["body"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
            wraplength=360,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        btns = tk.Frame(outer, bg=COLORS["card"])
        btns.pack(fill="x")

        RoundedButton(
            btns,
            text=ok_text,
            command=self._ok,
            width=104,
            height=36,
            variant="danger" if kind == "danger" else "primary",
        ).pack(side="right", padx=(10, 0))

        RoundedButton(
            btns,
            text=cancel_text,
            command=self._cancel,
            width=94,
            height=36,
            variant="subtle",
        ).pack(side="right")

        self.bind("<Escape>", lambda _e: self._cancel())
        self.bind("<Return>", lambda _e: self._ok())

        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        try:
            px = master.winfo_rootx() + (master.winfo_width() - w) // 2
            py = master.winfo_rooty() + (master.winfo_height() - h) // 2
            self.geometry(f"+{max(40, px)}+{max(40, py)}")
        except tk.TclError:
            pass

        self.wait_window(self)

    def _ok(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()


def ask_confirm(
    master,
    message: str,
    *,
    title: str = "Custodian",
    ok_text: str = "确定",
    cancel_text: str = "取消",
    kind: str = "warning",
) -> bool:
    dlg = ConfirmDialog(
        master,
        title=title,
        message=message,
        ok_text=ok_text,
        cancel_text=cancel_text,
        kind=kind,
    )
    return bool(dlg.result)


class InfoDialog(tk.Toplevel):
    """Clean info popup with a single 确定 button."""

    def __init__(self, master, *, title: str = "提示", message: str) -> None:
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=COLORS["card"])
        self.transient(master)
        self.grab_set()

        outer = tk.Frame(self, bg=COLORS["card"], padx=24, pady=22)
        outer.pack(fill="both", expand=True)

        body = tk.Frame(outer, bg=COLORS["card"])
        body.pack(fill="x", pady=(0, 20))

        badge = tk.Canvas(body, width=40, height=40, bg=COLORS["card"], highlightthickness=0)
        badge.pack(side="left", padx=(0, 14), anchor="n")
        badge.create_oval(3, 3, 37, 37, fill=COLORS["primary"], outline="")
        badge.create_text(20, 20, text="✓", fill="white", font=("Segoe UI", 17, "bold"))

        text_col = tk.Frame(body, bg=COLORS["card"])
        text_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            text_col,
            text=title,
            font=FONTS["h2"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        tk.Label(
            text_col,
            text=message,
            font=FONTS["body"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
            wraplength=400,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        RoundedButton(
            outer,
            text="确定",
            command=self.destroy,
            width=100,
            height=36,
            variant="primary",
        ).pack(anchor="e")

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self.destroy())
        self.update_idletasks()
        try:
            px = master.winfo_rootx() + (master.winfo_width() - self.winfo_reqwidth()) // 2
            py = master.winfo_rooty() + (master.winfo_height() - self.winfo_reqheight()) // 2
            self.geometry(f"+{max(40, px)}+{max(40, py)}")
        except tk.TclError:
            pass
        self.wait_window(self)


def show_info(master, message: str, *, title: str = "提示") -> None:
    InfoDialog(master, title=title, message=message)
