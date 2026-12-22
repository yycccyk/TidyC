"""Large file migrate page."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from custodian.gui import workers
from custodian.gui.styles import COLORS
from custodian.modules.large_files import LargeFileScanResult, migrate_file


class LargeFilesPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self._result: LargeFileScanResult | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        tk.Label(
            self, text="大文件迁移", font=("Microsoft YaHei UI", 14, "bold"),
            fg=COLORS["text"], bg=COLORS["bg"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))
        tk.Label(
            self, text="找出 C 盘上的大文件，并可迁移到其他磁盘以释放空间。",
            font=("Microsoft YaHei UI", 9), fg=COLORS["muted"], bg=COLORS["bg"],
        ).grid(row=1, column=0, sticky="w", padx=12)

        row = tk.Frame(self, bg=COLORS["bg"])
        row.grid(row=2, column=0, sticky="ew", padx=12, pady=8)
        row.columnconfigure(1, weight=1)
        tk.Label(row, text="扫描目录：", bg=COLORS["bg"]).grid(row=0, column=0)
        self.path_var = tk.StringVar(value=r"C:\Users")
        ttk.Entry(row, textvariable=self.path_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(row, text="浏览…", command=self._browse_src).grid(row=0, column=2)

        row2 = tk.Frame(self, bg=COLORS["bg"])
        row2.grid(row=3, column=0, sticky="ew", padx=12)
        tk.Label(row2, text="最小 (MB)：", bg=COLORS["bg"]).pack(side="left")
        self.min_var = tk.IntVar(value=100)
        ttk.Spinbox(row2, from_=10, to=102400, textvariable=self.min_var, width=8).pack(side="left", padx=4)
        tk.Label(row2, text="迁移到：", bg=COLORS["bg"]).pack(side="left", padx=(12, 0))
        self.dest_var = tk.StringVar(value=r"D:\\")
        ttk.Entry(row2, textvariable=self.dest_var, width=24).pack(side="left", padx=4)
        ttk.Button(row2, text="目标盘…", command=self._browse_dest).pack(side="left")
        self.scan_btn = tk.Button(
            row2, text="扫描大文件", command=self.start_scan,
            bg=COLORS["primary"], fg="white", relief="flat",
            font=("Microsoft YaHei UI", 10, "bold"), padx=12, pady=6, cursor="hand2",
        )
        self.scan_btn.pack(side="right", padx=4)
        self.migrate_btn = tk.Button(
            row2, text="迁移选中", command=self.migrate_selected, state="disabled",
            bg=COLORS["card"], fg=COLORS["accent"], relief="solid", bd=1,
            font=("Microsoft YaHei UI", 10), padx=12, pady=6, cursor="hand2",
        )
        self.migrate_btn.pack(side="right", padx=4)

        cols = ("size", "path")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="extended")
        self.tree.heading("size", text="大小")
        self.tree.heading("path", text="路径")
        self.tree.column("size", width=100, stretch=False)
        self.tree.column("path", width=700, stretch=True)
        self.tree.grid(row=4, column=0, sticky="nsew", padx=12, pady=8)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=4, column=1, sticky="ns", pady=8)

    def _browse_src(self) -> None:
        path = filedialog.askdirectory(initialdir=self.path_var.get())
        if path:
            self.path_var.set(path)

    def _browse_dest(self) -> None:
        path = filedialog.askdirectory(initialdir=self.dest_var.get())
        if path:
            self.dest_var.set(path)

    def start_scan(self) -> None:
        root = self.path_var.get().strip()
        if not root or not os.path.isdir(root):
            messagebox.showwarning("提示", "请选择有效扫描目录。")
            return
        self.scan_btn.configure(state="disabled")
        self.migrate_btn.configure(state="disabled")
        self.tree.delete(*self.tree.get_children())
        self.set_status("正在扫描大文件…")
        workers.start_large_scan(
            [root],
            self.min_var.get() * 1024 * 1024,
            on_progress=lambda m, p: self.set_status(m),
            on_ok=self._on_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_done(self, result: LargeFileScanResult) -> None:
        self._result = result
        self.scan_btn.configure(state="normal")
        self.migrate_btn.configure(state="normal" if result.files else "disabled")
        for f in result.files:
            self.tree.insert("", "end", values=(f.size_label, f.path))
        self.set_status(f"找到 {len(result.files)} 个大文件（扫描 {result.scanned} 个文件）")

    def migrate_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中要迁移的文件。")
            return
        dest = self.dest_var.get().strip()
        if not dest or not os.path.isdir(dest):
            messagebox.showwarning("提示", "请选择有效的目标目录。")
            return
        if dest.upper().startswith("C:"):
            if not messagebox.askyesno("确认", "目标仍在 C 盘，迁移可能无法有效释放 C 盘空间。是否继续？"):
                return
        paths = [self.tree.item(i, "values")[1] for i in sel]
        if not messagebox.askyesno("确认迁移", f"将移动 {len(paths)} 个文件到：\n{dest}"):
            return
        ok = 0
        errors: list[str] = []
        for path in paths:
            try:
                migrate_file(path, dest)
                ok += 1
            except OSError as exc:
                errors.append(f"{path}: {exc}")
        msg = f"成功迁移 {ok} 个文件。"
        if errors:
            msg += "\n失败：\n" + "\n".join(errors[:5])
        messagebox.showinfo("完成", msg)
        self.start_scan()
