"""Duplicate file cleanup page."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from send2trash import send2trash

from custodian.engine.models import format_bytes
from custodian.gui import workers
from custodian.gui.styles import COLORS
from custodian.modules.duplicates import DuplicateScanResult


class DuplicatesPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self._result: DuplicateScanResult | None = None
        self._checks: list[tuple[tk.BooleanVar, str]] = []

        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        tk.Label(
            self, text="重复文件清理", font=("Microsoft YaHei UI", 14, "bold"),
            fg=COLORS["text"], bg=COLORS["bg"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))
        tk.Label(
            self,
            text="按文件大小与内容哈希查找重复项，可勾选后删除多余副本（默认保留每组第一个）。",
            font=("Microsoft YaHei UI", 9), fg=COLORS["muted"], bg=COLORS["bg"],
            wraplength=800, justify="left",
        ).grid(row=1, column=0, sticky="w", padx=12)

        row = tk.Frame(self, bg=COLORS["bg"])
        row.grid(row=2, column=0, sticky="ew", padx=12, pady=8)
        row.columnconfigure(1, weight=1)
        tk.Label(row, text="扫描目录：", bg=COLORS["bg"]).grid(row=0, column=0)
        self.path_var = tk.StringVar(value=os.path.expandvars(r"%USERPROFILE%"))
        ttk.Entry(row, textvariable=self.path_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(row, text="浏览…", command=self._browse).grid(row=0, column=2)

        row2 = tk.Frame(self, bg=COLORS["bg"])
        row2.grid(row=3, column=0, sticky="ew", padx=12, pady=4)
        tk.Label(row2, text="最小文件 (MB)：", bg=COLORS["bg"]).pack(side="left")
        self.min_var = tk.IntVar(value=1)
        ttk.Spinbox(row2, from_=1, to=10240, textvariable=self.min_var, width=8).pack(side="left", padx=6)
        self.scan_btn = tk.Button(
            row2, text="开始扫描", command=self.start_scan,
            bg=COLORS["primary"], fg="white", relief="flat",
            font=("Microsoft YaHei UI", 10, "bold"), padx=12, pady=6, cursor="hand2",
        )
        self.scan_btn.pack(side="right", padx=4)
        self.delete_btn = tk.Button(
            row2, text="删除勾选副本", command=self.delete_selected, state="disabled",
            bg=COLORS["card"], fg=COLORS["accent"], relief="solid", bd=1,
            font=("Microsoft YaHei UI", 10), padx=12, pady=6, cursor="hand2",
        )
        self.delete_btn.pack(side="right", padx=4)

        self.summary = tk.Label(self, text="", bg=COLORS["bg"], fg=COLORS["muted"])
        self.summary.grid(row=4, column=0, sticky="nw", padx=12)

        list_frame = tk.Frame(self, bg=COLORS["bg"])
        list_frame.grid(row=5, column=0, sticky="nsew", padx=12, pady=8)
        self.rowconfigure(5, weight=1)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(list_frame, bg=COLORS["card"], highlightthickness=1, highlightbackground=COLORS["border"])
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.list_inner = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.list_inner, anchor="nw")
        self.list_inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))

    def _browse(self) -> None:
        path = filedialog.askdirectory(initialdir=self.path_var.get())
        if path:
            self.path_var.set(path)

    def start_scan(self) -> None:
        root = self.path_var.get().strip()
        if not root or not os.path.isdir(root):
            messagebox.showwarning("提示", "请选择有效目录。")
            return
        self.scan_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")
        for child in self.list_inner.winfo_children():
            child.destroy()
        self._checks.clear()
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
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_done(self, result: DuplicateScanResult) -> None:
        self._result = result
        self.scan_btn.configure(state="normal")
        self.delete_btn.configure(state="normal" if result.groups else "disabled")
        self.summary.configure(
            text=(
                f"扫描文件 {result.scanned_files} 个，发现 {len(result.groups)} 组重复，"
                f"可节省约 {format_bytes(result.wasted_bytes)}"
            )
        )
        for group in result.groups:
            hdr = tk.Label(
                self.list_inner,
                text=f"{len(group.paths)} 个重复 · {group.size_label} · 浪费 {format_bytes(group.wasted_bytes)}",
                font=("Microsoft YaHei UI", 10, "bold"),
                bg=COLORS["card"], fg=COLORS["text"], anchor="w",
            )
            hdr.pack(fill="x", padx=8, pady=(10, 2))
            for i, path in enumerate(group.paths):
                var = tk.BooleanVar(value=(i != 0))
                self._checks.append((var, path))
                tk.Checkbutton(
                    self.list_inner, text=path, variable=var,
                    bg=COLORS["card"], anchor="w",
                    font=("Consolas", 9),
                ).pack(fill="x", padx=20)
        self.set_status("重复文件扫描完成")

    def delete_selected(self) -> None:
        to_delete = [path for var, path in self._checks if var.get()]
        if not to_delete:
            messagebox.showinfo("提示", "未勾选任何副本。")
            return
        if not messagebox.askyesno("确认删除", f"将把 {len(to_delete)} 个重复文件移至回收站，是否继续？"):
            return
        failed = 0
        for path in to_delete:
            try:
                send2trash(path)
            except OSError:
                failed += 1
        messagebox.showinfo(
            "完成",
            f"已处理 {len(to_delete) - failed} 个文件"
            + (f"，失败 {failed} 个" if failed else "")
            + "。",
        )
        self.start_scan()
