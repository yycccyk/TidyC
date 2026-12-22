"""Privacy cleanup page."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from custodian.engine.models import CleanItem, RiskLevel, format_bytes
from custodian.gui import workers
from custodian.gui.styles import COLORS
from custodian.modules.privacy import PrivacyScanResult


class PrivacyPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, on_count=None, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self.on_count = on_count
        self._items: list[CleanItem] = []
        self._vars: dict[str, tk.BooleanVar] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        head = tk.Frame(self, bg=COLORS["bg"])
        head.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        head.columnconfigure(0, weight=1)
        tk.Label(
            head, text="隐私清理", font=("Microsoft YaHei UI", 14, "bold"),
            fg=COLORS["text"], bg=COLORS["bg"],
        ).grid(row=0, column=0, sticky="w")
        self.summary = tk.Label(
            head, text="扫描使用痕迹与历史记录",
            font=("Microsoft YaHei UI", 9), fg=COLORS["muted"], bg=COLORS["bg"],
        )
        self.summary.grid(row=1, column=0, sticky="w")
        self.scan_btn = tk.Button(
            head, text="扫描痕迹", command=self.start_scan,
            bg=COLORS["card"], fg=COLORS["accent"], relief="solid", bd=1,
            font=("Microsoft YaHei UI", 10), padx=12, pady=6, cursor="hand2",
        )
        self.scan_btn.grid(row=0, column=1, rowspan=2, padx=4)
        self.clean_btn = tk.Button(
            head, text="清理勾选项", command=self.start_clean, state="disabled",
            bg=COLORS["primary"], fg="white", relief="flat",
            font=("Microsoft YaHei UI", 10, "bold"), padx=12, pady=6, cursor="hand2",
        )
        self.clean_btn.grid(row=0, column=2, rowspan=2, padx=4)

        card = tk.Frame(self, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        card.grid(row=2, column=0, sticky="nsew", padx=12, pady=8)
        self.list_frame = card

    def start_scan(self) -> None:
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.set_status("正在扫描隐私痕迹…")
        workers.start_privacy_scan(
            on_progress=lambda m, p: self.set_status(m),
            on_ok=self._on_scan_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_scan_done(self, result: PrivacyScanResult) -> None:
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        self._items = result.items
        self._rebuild(result.items)
        count = sum(1 for i in result.items if i.paths or i.size_bytes > 0)
        if self.on_count:
            self.on_count(count)
        self.summary.configure(
            text=(
                f"发现约 {count} 类痕迹，可释放 {format_bytes(result.total_bytes)}，"
                f"已选 {format_bytes(result.selected_bytes)}"
            )
        )
        self.set_status("隐私扫描完成")

    def _rebuild(self, items: list[CleanItem]) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()
        self._vars.clear()
        for item in items:
            row = tk.Frame(self.list_frame, bg=COLORS["card"])
            row.pack(fill="x", padx=12, pady=4)
            var = tk.BooleanVar(value=item.selected)
            self._vars[item.id] = var
            tk.Checkbutton(
                row, text=item.name, variable=var, command=self._refresh,
                bg=COLORS["card"], anchor="w", font=("Microsoft YaHei UI", 10),
            ).pack(side="left", fill="x", expand=True)
            size = item.size_label if item.size_bytes else "—"
            color = COLORS["accent"] if item.size_bytes else COLORS["muted"]
            tk.Label(
                row, text=size, fg=color, bg=COLORS["card"],
                font=("Microsoft YaHei UI", 10, "bold"), width=10, anchor="e",
            ).pack(side="right")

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
            text=f"发现约 {count} 类痕迹，可释放 {format_bytes(total)}，已选 {format_bytes(selected)}"
        )

    def start_clean(self) -> None:
        items = [i for i in self._sync() if i.selected]
        if not items:
            messagebox.showinfo("提示", "请勾选要清理的项目。")
            return
        if any(i.risk == RiskLevel.DANGEROUS for i in items):
            if not messagebox.askyesno("确认", "包含敏感历史项，清理后不可恢复。是否继续？"):
                return
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        workers.start_privacy_clean(
            items,
            on_progress=lambda m, p: self.set_status(m),
            on_ok=self._on_clean_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_clean_done(self, result) -> None:
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        msg = f"已清理，释放约 {format_bytes(result.freed_bytes)}。"
        if result.log_path:
            msg += f"\n日志：{result.log_path}"
        messagebox.showinfo("完成", msg)
        self.start_scan()
