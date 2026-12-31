"""Large file migrate page — unified modern Fluent design."""

from __future__ import annotations

import os
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from custodian.gui import scroll as scroll_util
from custodian.gui import workers
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import RoundedButton
from custodian.modules.large_files import LargeFileScanResult, migrate_file


class LargeFilesPage(ttk.Frame):
    def __init__(self, master, *, set_status, schedule, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self._result: LargeFileScanResult | None = None
        self._busy = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Hero header card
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
            text="大文件迁移",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(fill="x")
        self.summary_lbl = tk.Label(
            left,
            text="查找 C 盘占用空间较大的安装包、视频或归档文件，安全迁移至其他磁盘。",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.summary_lbl.pack(fill="x", pady=(4, 0))

        btns = tk.Frame(head, bg=COLORS["card"])
        btns.grid(row=0, column=1, padx=22, pady=16)
        self.scan_btn = RoundedButton(
            btns,
            text="扫描大文件",
            command=self.start_scan,
            width=120,
            height=38,
            variant="outline",
        )
        self.scan_btn.pack(side="left", padx=(0, 10))
        self.migrate_btn = RoundedButton(
            btns,
            text="迁移选中",
            command=self.migrate_selected,
            width=116,
            height=38,
            variant="primary",
        )
        self.migrate_btn.pack(side="left")
        self.migrate_btn.configure(state="disabled")

        # Filter / destination toolbar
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
        ).grid(row=0, column=0, padx=(16, 8), pady=(10, 6))
        self.path_var = tk.StringVar(value=r"C:\Users")
        ttk.Entry(bar, textvariable=self.path_var).grid(
            row=0, column=1, sticky="ew", pady=(10, 6)
        )
        RoundedButton(
            bar,
            text="浏览…",
            command=self._browse_src,
            width=74,
            height=30,
            radius=6,
            variant="subtle",
            font=FONTS["small"],
        ).grid(row=0, column=2, padx=(8, 16), pady=(10, 6))

        tk.Label(
            bar,
            text="最小体积 (MB)",
            font=FONTS["small_bold"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
        ).grid(row=0, column=3, padx=(0, 8), pady=(10, 6))
        self.min_var = tk.IntVar(value=100)
        ttk.Spinbox(bar, from_=10, to=102400, textvariable=self.min_var, width=8).grid(
            row=0, column=4, padx=(0, 16), pady=(10, 6)
        )

        tk.Label(
            bar,
            text="迁移目标",
            font=FONTS["small_bold"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
        ).grid(row=1, column=0, padx=(16, 8), pady=(4, 10))
        self.dest_var = tk.StringVar(value=r"D:\\")
        ttk.Entry(bar, textvariable=self.dest_var).grid(
            row=1, column=1, sticky="ew", pady=(4, 10)
        )
        RoundedButton(
            bar,
            text="目标盘…",
            command=self._browse_dest,
            width=74,
            height=30,
            radius=6,
            variant="subtle",
            font=FONTS["small"],
        ).grid(row=1, column=2, padx=(8, 16), pady=(4, 10))

        self.locate_btn = RoundedButton(
            bar,
            text="打开所在文件夹",
            command=self._locate_selected,
            width=120,
            height=30,
            radius=6,
            variant="subtle",
            font=FONTS["small"],
        )
        self.locate_btn.grid(row=1, column=3, columnspan=2, padx=(0, 16), pady=(4, 10), sticky="e")

        # Treeview card
        tree_card = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        tree_card.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 14))
        tree_card.columnconfigure(0, weight=1)
        tree_card.rowconfigure(0, weight=1)

        cols = ("size", "path")
        self.tree = ttk.Treeview(
            tree_card,
            columns=cols,
            show="headings",
            selectmode="extended",
        )
        self.tree.heading("size", text="文件大小")
        self.tree.heading("path", text="文件路径（支持 Ctrl / Shift 多选）")
        self.tree.column("size", width=110, stretch=False, anchor="e")
        self.tree.column("path", width=700, stretch=True, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        scroll = ttk.Scrollbar(
            tree_card,
            orient="vertical",
            command=self.tree.yview,
            style="Vertical.TScrollbar",
        )
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

    def activate_scroll(self) -> None:
        scroll_util.set_active(self._on_wheel)

    def _on_wheel(self, event) -> None:
        if not scroll_util.pointer_over(self.tree):
            return
        steps = int(-1 * (event.delta / 120))
        if steps == 0:
            steps = -1 if event.delta > 0 else 1
        self.tree.yview_scroll(steps * 3, "units")

    def _browse_src(self) -> None:
        path = filedialog.askdirectory(initialdir=self.path_var.get())
        if path:
            self.path_var.set(path)

    def _browse_dest(self) -> None:
        path = filedialog.askdirectory(initialdir=self.dest_var.get())
        if path:
            self.dest_var.set(path)

    def _locate_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            show_info(self.winfo_toplevel(), "请先在列表中选中一个文件。", title="提示")
            return
        path = self.tree.item(sel[0], "values")[1]
        if os.path.exists(path):
            try:
                subprocess.Popen(["explorer", f"/select,{os.path.normpath(path)}"])
            except OSError:
                pass

    def start_scan(self) -> None:
        if self._busy:
            return
        root = self.path_var.get().strip()
        if not root or not os.path.isdir(root):
            messagebox.showwarning("提示", "请选择有效的扫描目录。")
            return
        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.migrate_btn.configure(state="disabled")
        self.tree.delete(*self.tree.get_children())
        self.summary_lbl.configure(text=f"正在扫描 {root} 中 ≥ {self.min_var.get()} MB 的文件…")
        self.set_status("正在扫描大文件…")
        workers.start_large_scan(
            [root],
            self.min_var.get() * 1024 * 1024,
            on_progress=lambda m, _p: self.set_status(m),
            on_ok=self._on_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        messagebox.showerror("错误", err)

    def _on_done(self, result: LargeFileScanResult) -> None:
        self._busy = False
        self._result = result
        self.scan_btn.configure(state="normal")
        self.migrate_btn.configure(state="normal" if result.files else "disabled")
        for f in result.files:
            self.tree.insert("", "end", values=(f.size_label, f.path))
        self.summary_lbl.configure(
            text=f"共扫描 {result.scanned} 个文件，找到 {len(result.files)} 个大文件（按体积降序排列，最多展示 200 条）"
        )
        self.set_status(f"找到 {len(result.files)} 个大文件（扫描 {result.scanned} 个文件）")

    def migrate_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            show_info(self.winfo_toplevel(), "请先选中要迁移的文件。", title="提示")
            return
        dest = self.dest_var.get().strip()
        if not dest or not os.path.isdir(dest):
            messagebox.showwarning("提示", "请选择有效的目标目录。")
            return
        if dest.upper().startswith("C:"):
            if not ask_confirm(
                self.winfo_toplevel(),
                "目标目录仍在 C 盘，迁移可能无法有效释放 C 盘空间。是否继续？",
                title="目标盘提醒",
            ):
                return
        paths = [self.tree.item(i, "values")[1] for i in sel]
        if not ask_confirm(
            self.winfo_toplevel(),
            f"将移动 {len(paths)} 个文件到：\n{dest}\n\n（若目标存在同名文件将自动重命名避免覆盖）",
            title="确认迁移",
            ok_text="开始迁移",
        ):
            return
        ok = 0
        errors: list[str] = []
        for path in paths:
            try:
                migrate_file(path, dest)
                ok += 1
            except OSError as exc:
                errors.append(f"{path}: {exc}")
        msg = f"成功迁移 {ok} 个文件到 {dest}。"
        if errors:
            msg += "\n\n失败详情：\n" + "\n".join(errors[:5])
        show_info(self.winfo_toplevel(), msg, title="迁移完成")
        self.start_scan()
