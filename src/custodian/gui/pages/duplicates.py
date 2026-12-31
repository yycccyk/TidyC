"""Duplicate file cleanup page — unified modern Fluent design."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from send2trash import send2trash

from custodian.engine.models import format_bytes
from custodian.gui import scroll as scroll_util
from custodian.gui import workers
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import CanvasCheck, PillBadge, RoundedButton
from custodian.modules.duplicates import DuplicateScanResult


class DuplicatesPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self._result: DuplicateScanResult | None = None
        self._checks: list[tuple[tk.BooleanVar, str]] = []
        self._busy = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Header card
        head = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        head.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        head.columnconfigure(0, weight=1)

        left = tk.Frame(head, bg=COLORS["card"])
        left.grid(row=0, column=0, sticky="ew", padx=22, pady=16)
        tk.Label(
            left,
            text="重复文件清理",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x")
        self.summary = tk.Label(
            left,
            text="按文件体积与 MD5 内容哈希比对重复项，默认保留每组第 1 份，多余副本移入回收站。",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.summary.pack(fill="x", pady=(4, 0))

        btns = tk.Frame(head, bg=COLORS["card"])
        btns.grid(row=0, column=1, padx=22, pady=16)
        self.scan_btn = RoundedButton(
            btns,
            text="开始扫描",
            command=self.start_scan,
            width=120,
            height=38,
            variant="outline",
        )
        self.scan_btn.pack(side="left", padx=(0, 10))
        self.delete_btn = RoundedButton(
            btns,
            text="移入回收站",
            command=self.delete_selected,
            width=124,
            height=38,
            variant="primary",
        )
        self.delete_btn.pack(side="left")
        self.delete_btn.configure(state="disabled")

        # Filter / path toolbar
        bar = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"],
            highlightthickness=1,
        )
        bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        bar.columnconfigure(1, weight=1)

        tk.Label(
            bar,
            text="扫描目录",
            font=FONTS["small_bold"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
        ).grid(row=0, column=0, padx=(16, 8), pady=10)

        self.path_var = tk.StringVar(value=os.path.expandvars(r"%USERPROFILE%"))
        ttk.Entry(bar, textvariable=self.path_var).grid(row=0, column=1, sticky="ew", pady=8)

        RoundedButton(
            bar,
            text="浏览…",
            command=self._browse,
            width=76,
            height=30,
            radius=6,
            variant="subtle",
            font=FONTS["small"],
        ).grid(row=0, column=2, padx=(8, 16))

        tk.Label(
            bar,
            text="最小文件 (MB)",
            font=FONTS["small_bold"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
        ).grid(row=0, column=3, padx=(0, 8))
        self.min_var = tk.IntVar(value=1)
        ttk.Spinbox(bar, from_=1, to=10240, textvariable=self.min_var, width=8).grid(
            row=0, column=4, padx=(0, 16)
        )

        # Result list card
        list_card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        list_card.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 14))
        list_card.columnconfigure(0, weight=1)
        list_card.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(list_card, bg=COLORS["card"], highlightthickness=0)
        scroll = ttk.Scrollbar(
            list_card,
            orient="vertical",
            command=self.canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.list_inner = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.list_inner, anchor="nw")
        self.list_inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )
        self._show_empty(
            "选择扫描目录后点击「开始扫描」",
            "工具会先按文件体积快速分组，再计算 MD5 校验，精准定位内容完全相同的重复文件。",
        )

    def activate_scroll(self) -> None:
        scroll_util.set_active(self._on_wheel)

    def _on_wheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def _show_empty(self, title: str, desc: str) -> None:
        for child in self.list_inner.winfo_children():
            child.destroy()
        box = tk.Frame(self.list_inner, bg=COLORS["card"])
        box.pack(fill="both", expand=True, padx=40, pady=80)
        tk.Label(
            box, text=title, font=FONTS["h2"], fg=COLORS["text"], bg=COLORS["card"]
        ).pack()
        tk.Label(
            box, text=desc, font=FONTS["small"], fg=COLORS["muted"], bg=COLORS["card"]
        ).pack(pady=(6, 0))

    def _browse(self) -> None:
        path = filedialog.askdirectory(initialdir=self.path_var.get())
        if path:
            self.path_var.set(path)

    def start_scan(self) -> None:
        if self._busy:
            return
        root = self.path_var.get().strip()
        if not root or not os.path.isdir(root):
            messagebox.showwarning("提示", "请选择有效的扫描目录。")
            return
        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")
        self._checks.clear()
        self._show_empty("正在扫描重复文件…", "请稍候，正在遍历目录并校验重复内容。")
        self.set_status("正在扫描重复文件…")
        workers.start_duplicate_scan(
            [root],
            self.min_var.get() * 1024 * 1024,
            on_progress=lambda m, p: self.set_status(f"{m} ({int(p * 100)}%)"),
            on_ok=self._on_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_done(self, result: DuplicateScanResult) -> None:
        self._busy = False
        self._result = result
        self.scan_btn.configure(state="normal")
        self.delete_btn.configure(state="normal" if result.groups else "disabled")
        self.summary.configure(
            text=(
                f"已扫描 {result.scanned_files} 个文件 · 发现 {len(result.groups)} 组重复 · "
                f"可节省约 {format_bytes(result.wasted_bytes)}"
            )
        )
        for child in self.list_inner.winfo_children():
            child.destroy()

        if not result.groups:
            self._show_empty(
                "未发现重复文件",
                f"在当前阈值 (≥ {self.min_var.get()} MB) 下没有找到完全相同的文件。",
            )
            self.set_status("重复文件扫描完成 — 未发现重复项")
            return

        for group in result.groups:
            grp_card = tk.Frame(
                self.list_inner,
                bg=COLORS["row"],
                highlightbackground=COLORS["border_soft"],
                highlightthickness=1,
            )
            grp_card.pack(fill="x", padx=16, pady=(12, 0))

            hdr = tk.Frame(grp_card, bg=COLORS["row"])
            hdr.pack(fill="x", padx=14, pady=(10, 6))
            tk.Label(
                hdr,
                text=f"{len(group.paths)} 个相同文件 · 单文件 {group.size_label}",
                font=FONTS["body_bold"],
                fg=COLORS["text"],
                bg=COLORS["row"],
            ).pack(side="left")
            PillBadge(
                hdr,
                f"可释放 {format_bytes(group.wasted_bytes)}",
                bg=COLORS["caution_bg"],
                fg=COLORS["caution_fg"],
            ).pack(side="right")

            for i, path in enumerate(group.paths):
                row_bg = COLORS["card"]
                row = tk.Frame(grp_card, bg=row_bg)
                row.pack(fill="x", padx=8, pady=(0, 4 if i == len(group.paths) - 1 else 2))
                row.columnconfigure(1, weight=1)

                var = tk.BooleanVar(value=(i != 0))
                self._checks.append((var, path))

                CanvasCheck(row, var, size=18, bg=row_bg).grid(
                    row=0, column=0, padx=(10, 10), pady=8
                )
                tk.Label(
                    row,
                    text=path,
                    font=FONTS["mono"],
                    fg=COLORS["text_secondary"],
                    bg=row_bg,
                    anchor="w",
                ).grid(row=0, column=1, sticky="ew", pady=8)

                if i == 0:
                    PillBadge(
                        row,
                        "建议保留",
                        bg=COLORS["safe_bg"],
                        fg=COLORS["safe_fg"],
                    ).grid(row=0, column=2, padx=10)

        self.set_status("重复文件扫描完成")

    def delete_selected(self) -> None:
        to_delete = [path for var, path in self._checks if var.get()]
        if not to_delete:
            show_info(self.winfo_toplevel(), "未勾选任何重复副本。", title="提示")
            return
        if not ask_confirm(
            self.winfo_toplevel(),
            f"将把 {len(to_delete)} 个重复副本移入回收站（可从回收站恢复），是否继续？",
            title="确认清理重复文件",
            ok_text="移入回收站",
        ):
            return
        failed = 0
        for path in to_delete:
            try:
                send2trash(path)
            except OSError:
                failed += 1
        show_info(
            self.winfo_toplevel(),
            f"已移入回收站 {len(to_delete) - failed} 个文件"
            + (f"，失败 {failed} 个" if failed else "")
            + "。",
            title="处理完成",
        )
        self.start_scan()
