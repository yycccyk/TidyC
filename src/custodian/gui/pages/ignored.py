"""忽略项 page — unified modern styling."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from custodian.gui import scroll as scroll_util
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.icons import photo_image_for
from custodian.gui.ignore_store import load_ignored
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import RoundedButton


class IgnoredPage(ttk.Frame):
    def __init__(self, master, *, get_cdrive, set_status, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.get_cdrive = get_cdrive
        self.set_status = set_status
        self._photo_refs: list[tk.PhotoImage] = []

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        head = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        head.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 12))
        head.columnconfigure(0, weight=1)

        left = tk.Frame(head, bg=COLORS["card"])
        left.grid(row=0, column=0, sticky="ew", padx=22, pady=18)
        tk.Label(
            left,
            text="忽略项管理",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x")
        self.subtitle_lbl = tk.Label(
            left,
            text="被忽略的清理项不会出现在 C 盘扫描结果中，可随时在此恢复。",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.subtitle_lbl.pack(fill="x", pady=(4, 0))

        self.restore_all_btn = RoundedButton(
            head,
            text="全部恢复",
            command=self._restore_all,
            width=116,
            height=36,
            variant="outline",
        )
        self.restore_all_btn.grid(row=0, column=1, padx=22, pady=18)

        card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        card.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 14))
        card.rowconfigure(0, weight=1)
        card.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(card, bg=COLORS["card"], highlightthickness=0)
        scroll = ttk.Scrollbar(
            card,
            orient="vertical",
            command=self.canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.inner = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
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
        self._photo_refs.clear()

        cdrive = self.get_cdrive()
        items = dict(getattr(cdrive, "_ignored_names", {}) or load_ignored())

        self.restore_all_btn.configure(state="normal" if items else "disabled")
        self.subtitle_lbl.configure(
            text=f"当前共有 {len(items)} 个被忽略的清理项，可随时恢复并重新纳入扫描。"
            if items
            else "被忽略的清理项不会出现在 C 盘扫描结果中，可随时在此恢复。"
        )

        if not items:
            empty = tk.Frame(self.inner, bg=COLORS["card"])
            empty.pack(fill="both", expand=True, padx=40, pady=80)
            tk.Label(
                empty,
                text="暂无忽略项",
                font=FONTS["h2"],
                fg=COLORS["text"],
                bg=COLORS["card"],
            ).pack()
            tk.Label(
                empty,
                text="在「C盘清理」扫描结果中点击卡片上的「忽略」即可将对应项目加入此列表。",
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(pady=(6, 0))
            return

        for item_id, name in items.items():
            tile = tk.Frame(
                self.inner,
                bg=COLORS["row"],
                highlightbackground=COLORS["border_soft"],
                highlightthickness=1,
            )
            tile.pack(fill="x", padx=18, pady=(12, 0))
            tile.columnconfigure(1, weight=1)

            try:
                photo = photo_image_for(tile, item_id, name, size=36)
                self._photo_refs.append(photo)
                tk.Label(tile, image=photo, bg=COLORS["row"], bd=0).grid(
                    row=0, column=0, rowspan=2, padx=(14, 12), pady=12
                )
            except tk.TclError:
                pass

            tk.Label(
                tile,
                text=name,
                font=FONTS["body_bold"],
                fg=COLORS["text"],
                bg=COLORS["row"],
                anchor="w",
            ).grid(row=0, column=1, sticky="sw", pady=(12, 1))

            tk.Label(
                tile,
                text=item_id,
                font=FONTS["mono"],
                fg=COLORS["muted"],
                bg=COLORS["row"],
                anchor="w",
            ).grid(row=1, column=1, sticky="nw", pady=(0, 12))

            RoundedButton(
                tile,
                text="恢复",
                command=lambda iid=item_id: self._restore(iid),
                width=86,
                height=32,
                variant="outline",
                font=FONTS["small_bold"],
            ).grid(row=0, column=2, rowspan=2, padx=14)

    def _restore(self, item_id: str) -> None:
        cdrive = self.get_cdrive()
        cdrive.restore_ignored(item_id, silent=True)
        self.refresh()
        self.set_status("已恢复忽略项，可回到「C盘清理」重新扫描")
        show_info(
            self.winfo_toplevel(),
            "已取消忽略。请回到「C盘清理」点击「重新扫描」以恢复显示。",
            title="取消忽略项",
        )

    def _restore_all(self) -> None:
        cdrive = self.get_cdrive()
        items = list((getattr(cdrive, "_ignored_names", {}) or load_ignored()).keys())
        if not items:
            return
        if not ask_confirm(
            self.winfo_toplevel(),
            f"确定恢复全部 {len(items)} 个忽略项吗？",
            title="全部恢复",
        ):
            return
        for iid in items:
            cdrive.restore_ignored(iid, silent=True)
        self.refresh()
        self.set_status(f"已恢复全部 {len(items)} 个忽略项")
