"""Polished confirmation dialogs."""

from __future__ import annotations

import tkinter as tk

from custodian.gui.styles import COLORS, FONTS


class ConfirmDialog(tk.Toplevel):
    """WPS-style confirm: warning icon + message + 取消 / 确定."""

    def __init__(
        self,
        master,
        *,
        title: str = "Custodian",
        message: str,
        ok_text: str = "确定",
        cancel_text: str = "取消",
    ) -> None:
        super().__init__(master)
        self.result = False
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=COLORS["card"])
        self.transient(master)
        self.grab_set()

        outer = tk.Frame(self, bg=COLORS["card"], padx=28, pady=24)
        outer.pack(fill="both", expand=True)

        # Title row
        top = tk.Frame(outer, bg=COLORS["card"])
        top.pack(fill="x", pady=(0, 18))
        tk.Label(
            top, text="●", fg=COLORS["primary"], bg=COLORS["card"],
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")
        tk.Label(
            top, text=title, font=FONTS["body_bold"],
            fg=COLORS["text"], bg=COLORS["card"],
        ).pack(side="left", padx=6)

        body = tk.Frame(outer, bg=COLORS["card"])
        body.pack(fill="x", pady=(0, 28))

        # Orange warning circle
        warn = tk.Canvas(body, width=56, height=56, bg=COLORS["card"], highlightthickness=0)
        warn.pack(side="left", padx=(0, 16))
        warn.create_oval(4, 4, 52, 52, fill=COLORS["warn"], outline="")
        warn.create_text(28, 28, text="!", fill="white", font=("Segoe UI", 28, "bold"))

        tk.Label(
            body, text=message, font=FONTS["body"],
            fg="#444444", bg=COLORS["card"],
            wraplength=360, justify="left", anchor="w",
        ).pack(side="left", fill="x", expand=True)

        btns = tk.Frame(outer, bg=COLORS["card"])
        btns.pack(fill="x")
        btns.columnconfigure(0, weight=1)

        cancel = tk.Button(
            btns, text=cancel_text, command=self._cancel,
            bg="#F7F7F7", fg="#555555",
            activebackground="#EEEEEE",
            relief="solid", bd=1,
            font=FONTS["body"],
            padx=22, pady=8, cursor="hand2",
            highlightthickness=0,
        )
        cancel.pack(side="right", padx=(10, 0))

        ok = tk.Button(
            btns, text=ok_text, command=self._ok,
            bg=COLORS["primary"], fg="white",
            activebackground=COLORS["primary_hover"],
            relief="flat", bd=0,
            font=FONTS["btn"],
            padx=26, pady=8, cursor="hand2",
        )
        ok.pack(side="right")

        self.bind("<Escape>", lambda e: self._cancel())
        self.bind("<Return>", lambda e: self._ok())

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


def ask_confirm(master, message: str, *, title: str = "Custodian") -> bool:
    dlg = ConfirmDialog(master, title=title, message=message)
    return bool(dlg.result)


class InfoDialog(tk.Toplevel):
    """Simple info popup with a single 确定 button."""

    def __init__(self, master, *, title: str = "提示", message: str) -> None:
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.configure(bg=COLORS["card"])
        self.transient(master)
        self.grab_set()

        outer = tk.Frame(self, bg=COLORS["card"], padx=28, pady=24)
        outer.pack(fill="both", expand=True)

        tk.Label(
            outer, text=title, font=FONTS["h2"],
            fg=COLORS["text"], bg=COLORS["card"], anchor="w",
        ).pack(fill="x", pady=(0, 12))

        tk.Label(
            outer, text=message, font=FONTS["body"],
            fg="#555555", bg=COLORS["card"],
            wraplength=420, justify="left", anchor="w",
        ).pack(fill="x", pady=(0, 22))

        tk.Button(
            outer, text="确定", command=self.destroy,
            bg=COLORS["primary"], fg="white",
            activebackground=COLORS["primary_hover"],
            relief="flat", bd=0, font=FONTS["btn"],
            padx=28, pady=9, cursor="hand2",
        ).pack(anchor="e")

        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self.destroy())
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
