"""忽略项 page — peer of C盘清理."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from custodian.gui import scroll as scroll_util
from custodian.gui.dialogs import show_info
from custodian.gui.ignore_store import load_ignored
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import RoundedButton


class IgnoredPage(ttk.Frame):
    def __init__(self, master, *, get_cdrive, set_status, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.get_cdrive = get_cdrive
        self.set_status = set_status

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        head = tk.Frame(
            self, bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"], highlightthickness=1,
        )
        head.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 12))
        tk.Label(
            head, text="忽略项", font=FONTS["title"],
            fg=COLORS["text"], bg=COLORS["card"], anchor="w",
        ).pack(fill="x", padx=20, pady=(16, 4))
        tk.Label(
            head,
            text="这些项目不会出现在 C 盘扫描结果中。可在此恢复后重新扫描清理。",
            font=FONTS["body"], fg=COLORS["muted"], bg=COLORS["card"], anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 16))

        body = tk.Frame(self, bg=COLORS["bg"])
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 16))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)

        card = tk.Frame(
            body, bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"], highlightthickness=1,
        )
        card.grid(row=0, column=0, sticky="nsew")
        card.rowconfigure(0, weight=1)
        card.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(card, bg=COLORS["card"], highlightthickness=0)
        scroll = ttk.Scrollbar(card, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.inner = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )
        self.refresh()

    def activate_scroll(self) -> None:
        scroll_util.set_active(self._on_wheel)

    def _on_wheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def refresh(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()

        cdrive = self.get_cdrive()
        items = dict(getattr(cdrive, "_ignored_names", {}) or load_ignored())

        if not items:
            tk.Label(
                self.inner,
                text="暂无忽略项\n\n在「C盘清理」扫描结果中点击卡片上的「忽略」即可添加。",
                font=FONTS["body"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
                justify="center",
            ).pack(fill="both", expand=True, padx=40, pady=60)
            return

        for item_id, name in items.items():
            row = tk.Frame(self.inner, bg=COLORS["card"])
            row.pack(fill="x", padx=20, pady=10)
            row.columnconfigure(0, weight=1)

            tile = tk.Frame(
                row, bg=COLORS["row"],
                highlightbackground=COLORS["border_soft"], highlightthickness=1,
            )
            tile.pack(fill="x")
            tile.columnconfigure(0, weight=1)

            tk.Label(
                tile, text=name, font=FONTS["body_bold"],
                fg=COLORS["text"], bg=COLORS["row"], anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=16, pady=14)

            tk.Label(
                tile, text=item_id, font=FONTS["tiny"],
                fg=COLORS["muted"], bg=COLORS["row"], anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 14))

            btn_wrap = tk.Frame(tile, bg=COLORS["row"])
            btn_wrap.grid(row=0, column=1, rowspan=2, padx=16)

            RoundedButton(
                btn_wrap,
                text="恢复",
                command=lambda iid=item_id: self._restore(iid),
                width=100,
                height=38,
                radius=12,
                bg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                fg_color="white",
            ).pack()

    def _restore(self, item_id: str) -> None:
        cdrive = self.get_cdrive()
        cdrive.restore_ignored(item_id, silent=True)
        self.refresh()
        self.set_status("已恢复忽略项，可回到 C盘清理 重新扫描")
        show_info(
            self.winfo_toplevel(),
            "已取消忽略。请回到「C盘清理」点击「开始扫描」以重新出现在列表中。",
            title="取消忽略项",
        )
