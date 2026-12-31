"""Privacy cleanup page — unified modern Fluent design."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from custodian.engine.models import CleanItem, RiskLevel, format_bytes
from custodian.gui import scroll as scroll_util
from custodian.gui import workers
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import CanvasCheck, PillBadge, RoundedButton, risk_badge
from custodian.modules.privacy import PrivacyScanResult


class PrivacyPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, on_count=None, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self.on_count = on_count
        self._items: list[CleanItem] = []
        self._vars: dict[str, tk.BooleanVar] = {}
        self._busy = False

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
            text="隐私痕迹清理",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x")
        self.summary = tk.Label(
            left,
            text="扫描最近文档、跳转列表、剪贴板缓存、缩略图与 Edge 历史等使用痕迹",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.summary.pack(fill="x", pady=(4, 0))

        btns = tk.Frame(head, bg=COLORS["card"])
        btns.grid(row=0, column=1, padx=22, pady=18)
        self.scan_btn = RoundedButton(
            btns,
            text="扫描痕迹",
            command=self.start_scan,
            width=116,
            height=38,
            variant="outline",
        )
        self.scan_btn.pack(side="left", padx=(0, 10))
        self.clean_btn = RoundedButton(
            btns,
            text="清理勾选项",
            command=self.start_clean,
            width=124,
            height=38,
            variant="primary",
        )
        self.clean_btn.pack(side="left")
        self.clean_btn.configure(state="disabled")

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

        self.list_frame = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )
        self._show_empty()

    def activate_scroll(self) -> None:
        scroll_util.set_active(self._on_wheel)

    def _on_wheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def _show_empty(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        box = tk.Frame(self.list_frame, bg=COLORS["card"])
        box.pack(fill="both", expand=True, padx=40, pady=80)
        tk.Label(
            box,
            text="点击「扫描痕迹」检查系统与浏览记录",
            font=FONTS["h2"],
            fg=COLORS["text"],
            bg=COLORS["card"],
        ).pack()
        tk.Label(
            box,
            text="涵盖最近使用的文档、跳转列表、预读取、缩略图、剪贴板缓存及 Edge 历史缓存。",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
        ).pack(pady=(6, 0))

    def start_scan(self) -> None:
        if self._busy:
            return
        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.set_status("正在扫描隐私痕迹…")
        workers.start_privacy_scan(
            on_progress=lambda m, _p: self.set_status(m),
            on_ok=self._on_scan_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_scan_done(self, result: PrivacyScanResult) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        self._items = result.items
        self._rebuild(result.items)
        count = sum(1 for i in result.items if i.paths or i.size_bytes > 0)
        if self.on_count:
            self.on_count(count)
        self.summary.configure(
            text=(
                f"发现 {count} 类痕迹 · 总计 {format_bytes(result.total_bytes)} · "
                f"已选 {format_bytes(result.selected_bytes)}"
            )
        )
        self.set_status("隐私扫描完成")

    def _rebuild(self, items: list[CleanItem]) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        self._vars.clear()

        for item in items:
            row = tk.Frame(
                self.list_frame,
                bg=COLORS["row"],
                highlightbackground=COLORS["border_soft"],
                highlightthickness=1,
            )
            row.pack(fill="x", padx=18, pady=(10, 0))
            row.columnconfigure(1, weight=1)

            var = tk.BooleanVar(value=item.selected)
            self._vars[item.id] = var

            chk = CanvasCheck(
                row,
                var,
                size=18,
                command=self._refresh,
                bg=COLORS["row"],
            )
            chk.grid(row=0, column=0, rowspan=2, padx=(14, 12), pady=12)

            title_box = tk.Frame(row, bg=COLORS["row"])
            title_box.grid(row=0, column=1, sticky="w", pady=(10, 2))
            lbl = tk.Label(
                title_box,
                text=item.name,
                font=FONTS["body_bold"],
                fg=COLORS["text"],
                bg=COLORS["row"],
                cursor="hand2",
            )
            lbl.pack(side="left", padx=(0, 8))
            lbl.bind("<ButtonRelease-1>", lambda _e, c=chk: c._toggle())
            risk_badge(title_box, item.risk).pack(side="left", padx=(0, 4))
            if item.requires_admin:
                PillBadge(
                    title_box,
                    "管理员",
                    bg=COLORS["admin_bg"],
                    fg=COLORS["admin_fg"],
                ).pack(side="left")

            desc = item.description or (item.paths[0] if item.paths else "无可清理路径")
            tk.Label(
                row,
                text=desc,
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["row"],
                anchor="w",
            ).grid(row=1, column=1, sticky="ew", pady=(0, 10))

            size = item.size_label if item.size_bytes else "—"
            color = COLORS["primary_dark"] if item.size_bytes else COLORS["muted"]
            tk.Label(
                row,
                text=size,
                fg=color,
                bg=COLORS["row"],
                font=FONTS["card_size"],
                width=10,
                anchor="e",
            ).grid(row=0, column=2, rowspan=2, padx=(8, 16))

    def _sync(self) -> list[CleanItem]:
        for item in self._items:
            var = self._vars.get(item.id)
            if var is not None:
                item.selected = bool(var.get())
        return self._items

    def _refresh(self) -> None:
        items = self._sync()
        selected = sum(i.size_bytes for i in items if i.selected)
        total = sum(i.size_bytes for i in items)
        count = sum(1 for i in items if i.paths or i.size_bytes > 0)
        self.summary.configure(
            text=f"发现 {count} 类痕迹 · 总计 {format_bytes(total)} · 已选 {format_bytes(selected)}"
        )

    def start_clean(self) -> None:
        if self._busy:
            return
        items = [i for i in self._sync() if i.selected]
        if not items:
            show_info(self.winfo_toplevel(), "请先勾选要清理的隐私项目。", title="提示")
            return
        if not ask_confirm(
            self.winfo_toplevel(),
            f"确认清理已勾选的 {len(items)} 项隐私痕迹吗？（受保护策略将移入回收站或清理缓存）",
            title="确认隐私清理",
            ok_text="开始清理",
        ):
            return
        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        workers.start_privacy_clean(
            items,
            on_progress=lambda m, _p: self.set_status(m),
            on_ok=self._on_clean_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_clean_done(self, result) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        msg = f"隐私痕迹清理完成，释放约 {format_bytes(result.freed_bytes)}。"
        if result.log_path:
            msg += f"\n\n审计日志：{result.log_path}"
        show_info(self.winfo_toplevel(), msg, title="清理完成")
        self.start_scan()
