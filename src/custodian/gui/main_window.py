"""Main window — modern Fluent-inspired navigation across all 5 tools."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox

from custodian import __version__
from custodian.engine.audit import default_log_dir
from custodian.engine.winpriv import is_elevated, relaunch_as_admin
from custodian.gui import scroll as scroll_util
from custodian.gui.icons import app_icon_photo
from custodian.gui.ignore_store import load_ignored
from custodian.gui.pages.c_drive import CDrivePage
from custodian.gui.pages.duplicates import DuplicatesPage
from custodian.gui.pages.ignored import IgnoredPage
from custodian.gui.pages.large_files import LargeFilesPage
from custodian.gui.pages.privacy import PrivacyPage
from custodian.gui.styles import COLORS, FONTS, configure_ttk_styles
from custodian.gui.widgets import NavButton


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"TidyC — Windows 磁盘清理 v{__version__}")

        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(1140, max(900, sw - 80))
        h = min(740, max(580, sh - 80))
        px = max(0, (sw - w) // 2)
        py = max(0, (sh - h) // 2)
        self.geometry(f"{w}x{h}+{px}+{py}")
        self.minsize(900, 580)
        self.configure(bg=COLORS["bg"])

        self._elevated = is_elevated()
        self._active_page = "cdrive"
        self._app_icon = None
        self._brand_icon = None

        configure_ttk_styles(self)

        try:
            self._app_icon = app_icon_photo(self, size=48)
            self.iconphoto(True, self._app_icon)
        except tk.TclError:
            pass

        # Root layout: main area (sidebar + content) above thin status bar
        shell = tk.Frame(self, bg=COLORS["bg"])
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(0, weight=1)

        # Sidebar + 1px right border
        sidebar_wrap = tk.Frame(shell, bg=COLORS["sidebar_border"], width=220)
        sidebar_wrap.grid(row=0, column=0, sticky="nsw")
        sidebar_wrap.grid_propagate(False)

        sidebar = tk.Frame(sidebar_wrap, bg=COLORS["sidebar"])
        sidebar.pack(fill="both", expand=True, padx=(0, 1))

        # Brand header
        brand = tk.Frame(sidebar, bg=COLORS["sidebar"])
        brand.pack(fill="x", padx=16, pady=(20, 16))
        try:
            self._brand_icon = app_icon_photo(brand, size=36)
            tk.Label(brand, image=self._brand_icon, bg=COLORS["sidebar"], bd=0).pack(
                side="left", padx=(0, 10)
            )
        except tk.TclError:
            pass
        title_col = tk.Frame(brand, bg=COLORS["sidebar"])
        title_col.pack(side="left", fill="x")
        tk.Label(
            title_col,
            text="TidyC",
            font=FONTS["h1"],
            fg=COLORS["text"],
            bg=COLORS["sidebar"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            title_col,
            text="开源 Windows 清理工具",
            font=FONTS["tiny"],
            fg=COLORS["sidebar_muted"],
            bg=COLORS["sidebar"],
            anchor="w",
        ).pack(fill="x")

        # Navigation group: 清理工具
        tk.Label(
            sidebar,
            text="清理工具",
            font=FONTS["tiny"],
            fg=COLORS["sidebar_muted"],
            bg=COLORS["sidebar"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(4, 6))

        self._nav_btns: dict[str, NavButton] = {}
        nav_specs = [
            ("cdrive", "C盘清理", "🧹", None),
            ("duplicates", "重复文件", "📑", None),
            ("large_files", "大文件迁移", "📦", None),
            ("privacy", "隐私清理", "🛡", None),
        ]
        for key, label, icon_txt, badge in nav_specs:
            btn = NavButton(
                sidebar,
                label,
                icon_txt,
                command=lambda k=key: self.show_page(k),
                badge=badge,
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav_btns[key] = btn

        # Subtle divider
        tk.Frame(sidebar, bg=COLORS["sidebar_border"], height=1).pack(
            fill="x", padx=16, pady=(14, 12)
        )

        # Navigation group: 管理
        tk.Label(
            sidebar,
            text="管理与日志",
            font=FONTS["tiny"],
            fg=COLORS["sidebar_muted"],
            bg=COLORS["sidebar"],
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 6))

        ign_btn = NavButton(
            sidebar,
            "忽略项",
            "🙈",
            command=lambda: self.show_page("ignored"),
            badge="0",
        )
        ign_btn.pack(fill="x", padx=8, pady=2)
        self._nav_btns["ignored"] = ign_btn

        log_btn = NavButton(
            sidebar,
            "清理日志",
            "📄",
            command=self._open_logs_dir,
        )
        log_btn.pack(fill="x", padx=8, pady=2)

        # Footer area: version + permission card
        footer = tk.Frame(sidebar, bg=COLORS["sidebar"])
        footer.pack(side="bottom", fill="x", padx=14, pady=14)

        if self._elevated:
            perm = tk.Frame(
                footer,
                bg=COLORS["safe_bg"],
                highlightbackground="#A7F3D0",
                highlightthickness=1,
            )
            perm.pack(fill="x", pady=(0, 10))
            tk.Label(
                perm,
                text="✓ 管理员模式已启用",
                font=FONTS["small_bold"],
                fg=COLORS["safe_fg"],
                bg=COLORS["safe_bg"],
                anchor="w",
                padx=10,
                pady=7,
            ).pack(fill="x")
        else:
            perm = tk.Frame(
                footer,
                bg=COLORS["caution_bg"],
                highlightbackground="#FDBA74",
                highlightthickness=1,
                cursor="hand2",
            )
            perm.pack(fill="x", pady=(0, 10))
            lbl = tk.Label(
                perm,
                text="⚠ 普通权限 · 点击提权",
                font=FONTS["small_bold"],
                fg=COLORS["caution_fg"],
                bg=COLORS["caution_bg"],
                anchor="w",
                padx=10,
                pady=7,
                cursor="hand2",
            )
            lbl.pack(fill="x")
            for w_item in (perm, lbl):
                w_item.bind("<ButtonRelease-1>", lambda _e: self._elevate())

        tk.Label(
            footer,
            text=f"v{__version__} · MIT 开源",
            fg=COLORS["sidebar_muted"],
            bg=COLORS["sidebar"],
            font=FONTS["tiny"],
            anchor="w",
        ).pack(fill="x", padx=2)

        # Content stack
        content = tk.Frame(shell, bg=COLORS["bg"])
        content.grid(row=0, column=1, sticky="nsew")
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        # Bottom status bar
        ready = (
            "就绪 — 已获得管理员权限，可完整清理系统项"
            if self._elevated
            else "就绪 — 当前为普通权限（系统更新/日志等建议在左下角切换管理员模式）"
        )
        self.status_var = tk.StringVar(value=ready)
        status_wrap = tk.Frame(self, bg=COLORS["border_soft"])
        status_wrap.pack(fill="x", side="bottom")
        status = tk.Frame(status_wrap, bg=COLORS["card"])
        status.pack(fill="x", pady=(1, 0))

        tk.Label(
            status,
            text="●",
            font=("Segoe UI", 8),
            fg=COLORS["primary"],
            bg=COLORS["card"],
            padx=12,
        ).pack(side="left")
        tk.Label(
            status,
            textvariable=self.status_var,
            anchor="w",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONTS["small"],
            pady=7,
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            status,
            text="F5 快捷扫描",
            bg=COLORS["card"],
            fg=COLORS["sidebar_muted"],
            font=FONTS["tiny"],
            padx=14,
        ).pack(side="right")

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
        self._duplicates_page = DuplicatesPage(
            content,
            set_status=set_status,
            schedule=schedule,
        )
        self._large_files_page = LargeFilesPage(
            content,
            set_status=set_status,
            schedule=schedule,
        )
        self._privacy_page = PrivacyPage(
            content,
            set_status=set_status,
            schedule=schedule,
            on_count=self._on_privacy_count,
        )
        self._ignored_page = IgnoredPage(
            content,
            get_cdrive=lambda: self._cdrive_page,
            set_status=set_status,
        )

        self._pages = {
            "cdrive": self._cdrive_page,
            "duplicates": self._duplicates_page,
            "large_files": self._large_files_page,
            "privacy": self._privacy_page,
            "ignored": self._ignored_page,
        }
        for page in self._pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        scroll_util.install(self)
        self.bind("<F5>", self._on_f5)
        self.show_page("cdrive")
        self._on_ignored_changed()

    def _on_f5(self, _event=None) -> None:
        page = self._pages.get(self._active_page)
        if page is not None and hasattr(page, "start_scan"):
            page.start_scan()

    def reactivate_scroll(self) -> None:
        page = self._pages.get(self._active_page)
        if page is not None and hasattr(page, "activate_scroll"):
            page.activate_scroll()

    def show_page(self, key: str) -> None:
        if key not in self._pages:
            return
        self._active_page = key
        page = self._pages[key]
        page.tkraise()
        if key == "ignored":
            self._ignored_page.refresh()
        if hasattr(page, "activate_scroll"):
            page.activate_scroll()

        for k, btn in self._nav_btns.items():
            btn.set_active(k == key)

    def _open_logs_dir(self) -> None:
        log_dir = default_log_dir()
        try:
            os.startfile(str(log_dir))
            self.status_var.set(f"已打开日志目录：{log_dir}")
        except OSError as exc:
            messagebox.showinfo("清理日志目录", f"日志位于：\n{log_dir}\n\n({exc})")

    def _elevate(self) -> None:
        if self._elevated:
            messagebox.showinfo("提示", "当前已是管理员权限。")
            return
        if not messagebox.askyesno(
            "以管理员运行",
            "将弹出 UAC 确认框并重新启动 TidyC。\n"
            "管理员模式可清理更多系统缓存与更新残留。是否继续？",
        ):
            return
        if relaunch_as_admin():
            self.destroy()
        else:
            messagebox.showwarning(
                "未能提权",
                "未能启动管理员进程（可能取消了 UAC）。\n"
                "也可右键 dist\\TidyC.exe →「以管理员身份运行」。",
            )

    def _on_privacy_count(self, count: int) -> None:
        btn = self._nav_btns.get("privacy")
        if btn:
            btn.set_badge(str(count) if count > 0 else None)

    def _on_ignored_changed(self) -> None:
        items = getattr(self._cdrive_page, "_ignored_names", None) or load_ignored()
        count = len(items)
        self._nav_btns["ignored"].set_badge(str(count) if count > 0 else "0")
        if self._ignored_page.winfo_ismapped():
            self._ignored_page.refresh()
