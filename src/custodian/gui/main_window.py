"""Main window — peer nav: C盘清理 / 忽略项."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from custodian import __version__
from custodian.engine.winpriv import is_elevated, relaunch_as_admin
from custodian.gui import scroll as scroll_util
from custodian.gui.ignore_store import load_ignored
from custodian.gui.pages.c_drive import CDrivePage
from custodian.gui.pages.ignored import IgnoredPage
from custodian.gui.styles import COLORS, FONTS


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Custodian — C 盘清理 v{__version__}")
        self.geometry("1180x780")
        self.minsize(960, 620)
        self.configure(bg=COLORS["bg"])
        self._elevated = is_elevated()

        try:
            self.tk.call("tk", "scaling", 1.25)
        except tk.TclError:
            pass

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=COLORS["bg"])
        style.configure(
            "TProgressbar",
            troughcolor="#E5F6EE",
            background=COLORS["primary"],
            thickness=14,
        )

        root = tk.Frame(self, bg=COLORS["bg"])
        root.pack(fill="both", expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        # Sidebar
        sidebar = tk.Frame(root, bg=COLORS["sidebar"], width=200)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        tk.Label(
            sidebar, text="Custodian", font=FONTS["h1"],
            fg="white", bg=COLORS["sidebar"], anchor="w",
        ).pack(fill="x", padx=18, pady=(22, 2))
        tk.Label(
            sidebar, text="开源磁盘清理", font=FONTS["small"],
            fg=COLORS["sidebar_text"], bg=COLORS["sidebar"], anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 18))

        self._nav_btns: dict[str, tk.Button] = {}
        self._nav_btns["cdrive"] = self._make_nav(sidebar, "C盘清理", "cdrive")
        self._nav_btns["ignored"] = self._make_nav(sidebar, "忽略项 (0)", "ignored")

        if not self._elevated:
            elev = tk.Button(
                sidebar,
                text="  以管理员运行",
                command=self._elevate,
                bg=COLORS["sidebar"],
                fg="#FFE08A",
                activebackground=COLORS["sidebar_hover"],
                activeforeground="white",
                relief="flat",
                anchor="w",
                font=FONTS["small"],
                padx=14,
                pady=10,
                bd=0,
                cursor="hand2",
            )
            elev.pack(fill="x", padx=8, pady=(18, 3))

        tk.Label(
            sidebar, text=f"v{__version__}",
            fg=COLORS["sidebar_muted"], bg=COLORS["sidebar"],
            font=FONTS["tiny"],
        ).pack(side="bottom", pady=14)

        # Content stack
        content = tk.Frame(root, bg=COLORS["bg"])
        content.grid(row=0, column=1, sticky="nsew")
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        ready = (
            "就绪 — 已获得管理员权限"
            if self._elevated
            else "就绪 — 普通权限（系统项可能无法删除，可点左侧「以管理员运行」）"
        )
        self.status_var = tk.StringVar(value=ready)
        status = tk.Frame(
            self, bg="white",
            highlightbackground=COLORS["border"], highlightthickness=1,
        )
        status.pack(fill="x", side="bottom")
        tk.Label(
            status, textvariable=self.status_var, anchor="w",
            bg="white", fg=COLORS["muted"], font=FONTS["small"],
            padx=14, pady=10,
        ).pack(fill="x")

        def schedule(callback) -> None:
            self.after(0, callback)

        def set_status(text: str) -> None:
            self.status_var.set(text)

        self._cdrive_page = CDrivePage(
            content,
            set_status=set_status,
            schedule=schedule,
            on_ignored_changed=self._on_ignored_changed,
            is_elevated=lambda: self._elevated,
            request_elevate=self._elevate,
        )
        self._cdrive_page.grid(row=0, column=0, sticky="nsew")

        self._ignored_page = IgnoredPage(
            content,
            get_cdrive=lambda: self._cdrive_page,
            set_status=set_status,
        )
        self._ignored_page.grid(row=0, column=0, sticky="nsew")

        scroll_util.install(self)
        self.show_page("cdrive")
        self._on_ignored_changed()

    def _make_nav(self, parent: tk.Frame, text: str, key: str) -> tk.Button:
        btn = tk.Button(
            parent,
            text=f"  {text}",
            command=lambda k=key: self.show_page(k),
            bg=COLORS["sidebar"],
            fg=COLORS["sidebar_text"],
            activebackground=COLORS["sidebar_hover"],
            activeforeground="white",
            relief="flat",
            anchor="w",
            font=FONTS["body_bold"],
            padx=14,
            pady=14,
            bd=0,
            cursor="hand2",
        )
        btn.pack(fill="x", padx=8, pady=3)
        return btn

    def show_page(self, key: str) -> None:
        self._active_page = key
        if key == "ignored":
            self._ignored_page.tkraise()
            self._ignored_page.refresh()
            self._ignored_page.activate_scroll()
        else:
            self._cdrive_page.tkraise()
            self._cdrive_page.activate_scroll()

        for k, btn in self._nav_btns.items():
            if k == key:
                btn.configure(bg=COLORS["sidebar_active"], fg="white")
            else:
                btn.configure(bg=COLORS["sidebar"], fg=COLORS["sidebar_text"])

    def _elevate(self) -> None:
        from tkinter import messagebox

        if self._elevated:
            messagebox.showinfo("提示", "当前已是管理员权限。")
            return
        if not messagebox.askyesno(
            "以管理员运行",
            "将弹出 UAC 确认框并重新启动 Custodian。\n"
            "管理员模式可清理更多系统缓存与更新残留。是否继续？",
        ):
            return
        if relaunch_as_admin():
            self.destroy()
        else:
            messagebox.showwarning(
                "未能提权",
                "未能启动管理员进程（可能取消了 UAC）。\n"
                "也可右键 dist\\Custodian.exe →「以管理员身份运行」。",
            )

    def _on_ignored_changed(self) -> None:
        items = getattr(self._cdrive_page, "_ignored_names", None) or load_ignored()
        count = len(items)
        self._nav_btns["ignored"].configure(text=f"  忽略项 ({count})")
        if self._ignored_page.winfo_ismapped():
            self._ignored_page.refresh()
