"""清理项目详情 — searchable file picker with path preview and Explorer locate."""

from __future__ import annotations

import os
import subprocess
import tkinter as tk
from tkinter import ttk
from typing import Callable

from custodian.engine.models import CleanItem, format_bytes
from custodian.engine.size import collect_files, dir_size, file_size
from custodian.gui import scroll as scroll_util
from custodian.gui.icons import photo_image_for
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import CanvasCheck, RoundedButton, risk_badge

MAX_ENUMERATE = 1500


class DetailDialog(tk.Toplevel):
    """Show files under a CleanItem; user can filter, tick/untick, and Confirm."""

    PAGE_SIZE = 50

    def __init__(
        self,
        master,
        item: CleanItem,
        *,
        on_apply: Callable[[CleanItem], None] | None = None,
    ) -> None:
        super().__init__(master)
        self.item = item
        self.on_apply = on_apply
        self.title(f"清理项目详情 — {item.name}")
        self.geometry("780x620")
        self.minsize(660, 480)
        self.configure(bg=COLORS["bg"])
        self.transient(master)
        self.grab_set()

        self._entries: list[tuple[str, int, tk.BooleanVar]] = []
        self._filtered_entries: list[tuple[str, int, tk.BooleanVar]] = []
        self._visible = self.PAGE_SIZE
        self._expanded = True
        self._icon_ref = None
        self._search_var = tk.StringVar(value="")
        self._search_job: str | None = None

        self._build_header()
        self._build_list()
        self._build_footer()
        self._load_files()
        self._apply_filter()
        self._update_summary()

        self.bind("<Escape>", lambda _e: self._close())

        self.update_idletasks()
        try:
            px = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
            py = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 2
            self.geometry(f"+{max(0, px)}+{max(0, py)}")
        except tk.TclError:
            pass

    def _build_header(self) -> None:
        head = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        head.pack(fill="x", padx=18, pady=(16, 10))
        head.columnconfigure(1, weight=1)

        try:
            self._icon_ref = photo_image_for(head, self.item.id, self.item.name, size=44)
            tk.Label(head, image=self._icon_ref, bg=COLORS["card"], bd=0).grid(
                row=0, column=0, rowspan=2, padx=(18, 14), pady=14, sticky="n"
            )
        except tk.TclError:
            pass

        title_row = tk.Frame(head, bg=COLORS["card"])
        title_row.grid(row=0, column=1, sticky="w", pady=(14, 2))
        tk.Label(
            title_row,
            text=self.item.name,
            font=FONTS["h1"],
            fg=COLORS["text"],
            bg=COLORS["card"],
        ).pack(side="left", padx=(0, 8))
        risk_badge(title_row, self.item.risk).pack(side="left")

        self.summary_lbl = tk.Label(
            head,
            text="",
            font=FONTS["small"],
            fg=COLORS["orange"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.summary_lbl.grid(row=1, column=1, sticky="w", pady=(0, 12))

        actions = tk.Frame(head, bg=COLORS["card"])
        actions.grid(row=0, column=2, rowspan=2, padx=18, pady=14, sticky="e")

        sel_all = tk.Label(
            actions,
            text="全选",
            font=FONTS["small"],
            fg=COLORS["link"],
            bg=COLORS["card"],
            cursor="hand2",
        )
        sel_all.pack(side="left", padx=(0, 10))
        sel_all.bind("<ButtonRelease-1>", lambda _e: self._select_all(True))

        cancel_all = tk.Label(
            actions,
            text="取消全部",
            font=FONTS["small"],
            fg=COLORS["link"],
            bg=COLORS["card"],
            cursor="hand2",
        )
        cancel_all.pack(side="left", padx=(0, 14))
        cancel_all.bind("<ButtonRelease-1>", lambda _e: self._select_all(False))

        RoundedButton(
            actions,
            text="确定",
            command=self._confirm,
            width=96,
            height=36,
            variant="primary",
        ).pack(side="left")

        if self.item.description:
            tk.Label(
                head,
                text=self.item.description,
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
                anchor="w",
                wraplength=700,
                justify="left",
            ).grid(row=2, column=0, columnspan=3, sticky="ew", padx=18, pady=(0, 12))

    def _build_list(self) -> None:
        wrap = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        wrap.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        wrap.rowconfigure(2, weight=1)
        wrap.columnconfigure(0, weight=1)

        # Toolbar: group checkbox + filter input
        self.group_bar = tk.Frame(wrap, bg=COLORS["row"])
        self.group_bar.grid(row=0, column=0, sticky="ew")
        self.group_bar.columnconfigure(1, weight=1)

        left = tk.Frame(self.group_bar, bg=COLORS["row"])
        left.grid(row=0, column=0, sticky="w", padx=14, pady=10)

        self.group_var = tk.BooleanVar(value=True)
        self._group_check = CanvasCheck(
            left,
            self.group_var,
            size=20,
            command=self._on_group_toggle,
            bg=COLORS["row"],
        )
        self._group_check.pack(side="left", padx=(0, 10))

        tk.Label(
            left,
            text=self.item.name,
            font=FONTS["body_bold"],
            fg=COLORS["text"],
            bg=COLORS["row"],
        ).pack(side="left")

        self.group_size_lbl = tk.Label(
            left,
            text="",
            font=FONTS["small_bold"],
            fg=COLORS["orange"],
            bg=COLORS["row"],
        )
        self.group_size_lbl.pack(side="left", padx=(10, 0))

        right = tk.Frame(self.group_bar, bg=COLORS["row"])
        right.grid(row=0, column=1, sticky="e", padx=14, pady=8)

        tk.Label(
            right,
            text="筛选",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["row"],
        ).pack(side="left", padx=(0, 6))
        ttk.Entry(right, textvariable=self._search_var, width=22).pack(side="left", padx=(0, 10))
        self._search_var.trace_add("write", self._on_search_changed)

        self.chevron = tk.Label(
            right,
            text="▾",
            font=FONTS["body_bold"],
            fg=COLORS["muted"],
            bg=COLORS["row"],
            cursor="hand2",
            padx=4,
        )
        self.chevron.pack(side="left")
        self.chevron.bind("<ButtonRelease-1>", lambda _e: self._toggle_expand())

        tk.Frame(wrap, bg=COLORS["border_soft"], height=1).grid(row=1, column=0, sticky="ew")

        list_frame = tk.Frame(wrap, bg=COLORS["card"])
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(list_frame, bg=COLORS["card"], highlightthickness=0)
        scroll = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.rows = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.rows, anchor="nw")
        self.rows.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )

        self._prev_scroll = scroll_util.get_active()
        scroll_util.set_active(self._on_mousewheel)
        self.protocol("WM_DELETE_WINDOW", self._close)

        self.more_lbl = tk.Label(
            wrap,
            text="",
            font=FONTS["small"],
            fg=COLORS["link"],
            bg=COLORS["card"],
            cursor="hand2",
        )
        self.more_lbl.grid(row=3, column=0, pady=8)
        self.more_lbl.bind("<ButtonRelease-1>", lambda _e: self._show_more())

    def _build_footer(self) -> None:
        foot = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"],
            highlightthickness=1,
        )
        foot.pack(fill="x", padx=18, pady=(0, 14))
        self.hover_path_var = tk.StringVar(value="悬停列表项可在此查看完整路径")
        tk.Label(
            foot,
            textvariable=self.hover_path_var,
            font=FONTS["mono"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
            padx=12,
            pady=7,
        ).pack(fill="x")

    def _on_mousewheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def _close(self) -> None:
        scroll_util.set_active(self._prev_scroll)
        try:
            root = self.master.winfo_toplevel()
            if hasattr(root, "reactivate_scroll"):
                root.reactivate_scroll()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()

    def _load_files(self) -> None:
        previous = self.item.meta.get("detail_selection")
        files: list[tuple[str, int]] = []

        if previous:
            for path, size, _selected in previous:
                files.append((str(path), int(size)))
            selected_map = {str(p): bool(s) for p, _, s in previous}
        else:
            files = self._enumerate_entries()
            selected_map = {p: True for p, _ in files}

        if not files:
            note = self.item.description or "无可枚举文件（系统特殊项，可按整项清理）"
            var = tk.BooleanVar(value=self.item.selected)
            var.trace_add("write", lambda *_: self._update_summary())
            self._entries.append((f"[整项] {note}", self.item.size_bytes, var))
            return

        for path, size in files:
            var = tk.BooleanVar(value=selected_map.get(path, True))
            var.trace_add("write", lambda *_: self._update_summary())
            self._entries.append((path, size, var))

    def _enumerate_entries(self) -> list[tuple[str, int]]:
        if not self.item.paths:
            return []

        roots: list[tuple[str, int]] = []
        for p in self.item.paths:
            if os.path.exists(p):
                roots.append((p, dir_size(p)))

        try:
            all_files = collect_files(self.item.paths)
        except Exception:  # noqa: BLE001
            all_files = []

        if all_files:
            sized = [(fp, file_size(fp)) for fp in all_files]
            sized.sort(key=lambda x: x[1], reverse=True)
            return sized[:MAX_ENUMERATE]

        return roots

    def _on_search_changed(self, *_args) -> None:
        if self._search_job:
            try:
                self.after_cancel(self._search_job)
            except tk.TclError:
                pass
        self._search_job = self.after(100, self._apply_filter)

    def _apply_filter(self) -> None:
        self._search_job = None
        query = self._search_var.get().strip().lower()
        if query:
            self._filtered_entries = [
                e for e in self._entries if query in e[0].lower()
            ]
        else:
            self._filtered_entries = list(self._entries)
        self._visible = self.PAGE_SIZE
        self._render_rows()

    def _locate_file(self, path: str) -> None:
        if path.startswith("[整项]"):
            return
        if os.path.exists(path):
            try:
                subprocess.Popen(["explorer", f"/select,{os.path.normpath(path)}"])
            except OSError:
                pass

    def _render_rows(self) -> None:
        for child in self.rows.winfo_children():
            child.destroy()
        if not self._expanded:
            self.more_lbl.configure(text="")
            return

        if not self._filtered_entries:
            tk.Label(
                self.rows,
                text="没有匹配的文件路径",
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(pady=36)
            self.more_lbl.configure(text="")
            return

        show = self._filtered_entries[: self._visible]
        for idx, (path, size, var) in enumerate(show):
            bg = COLORS["card"] if idx % 2 == 0 else COLORS["row"]
            row = tk.Frame(self.rows, bg=bg)
            row.pack(fill="x", padx=6, pady=1)
            row.columnconfigure(1, weight=1)

            chk = CanvasCheck(row, var, size=18, bg=bg)
            chk.grid(row=0, column=0, padx=(10, 10), pady=8)

            display = path
            if not path.startswith("[整项]") and len(display) > 74:
                display = display[:32] + " … " + display[-34:]

            path_lbl = tk.Label(
                row,
                text=display,
                font=FONTS["small"],
                fg=COLORS["text_secondary"],
                bg=bg,
                anchor="w",
            )
            path_lbl.grid(row=0, column=1, sticky="ew", pady=8)

            tk.Label(
                row,
                text=format_bytes(size) if size else "—",
                font=FONTS["small_bold"],
                fg=COLORS["text"],
                bg=bg,
                width=10,
                anchor="e",
            ).grid(row=0, column=2, padx=(8, 8), pady=8)

            if not path.startswith("[整项]") and os.path.exists(path):
                loc = tk.Label(
                    row,
                    text="定位",
                    font=FONTS["tiny"],
                    fg=COLORS["link"],
                    bg=bg,
                    cursor="hand2",
                    padx=6,
                )
                loc.grid(row=0, column=3, padx=(0, 8))
                loc.bind("<ButtonRelease-1>", lambda _e, p=path: self._locate_file(p))

            def on_enter(_e, p=path) -> None:
                self.hover_path_var.set(p)

            row.bind("<Enter>", on_enter)
            path_lbl.bind("<Enter>", on_enter)

        remaining = len(self._filtered_entries) - self._visible
        if remaining > 0:
            self.more_lbl.configure(text=f"加载更多 ({remaining} 项)")
        else:
            self.more_lbl.configure(text="")

    def _show_more(self) -> None:
        self._visible = min(len(self._filtered_entries), self._visible + self.PAGE_SIZE)
        self._render_rows()

    def _toggle_expand(self) -> None:
        self._expanded = not self._expanded
        self.chevron.configure(text="▾" if self._expanded else "▸")
        self._render_rows()

    def _on_group_toggle(self) -> None:
        self._select_all(bool(self.group_var.get()))

    def _select_all(self, value: bool) -> None:
        self.group_var.set(value)
        for _, _, var in self._entries:
            var.set(value)
        self._update_summary()

    def _update_summary(self) -> None:
        total = sum(sz for _, sz, _ in self._entries)
        selected = sum(sz for _, sz, var in self._entries if var.get())
        sel_count = sum(1 for _, _, var in self._entries if var.get())
        self.summary_lbl.configure(
            text=f"共 {len(self._entries)} 项 ({format_bytes(total)}) · 已选 {sel_count} 项 ({format_bytes(selected)})"
        )
        self.group_size_lbl.configure(text=format_bytes(selected))
        if self._entries:
            if all(var.get() for _, _, var in self._entries):
                self.group_var.set(True)
            elif not any(var.get() for _, _, var in self._entries):
                self.group_var.set(False)

    def _confirm(self) -> None:
        selected_paths: list[str] = []
        selected_bytes = 0
        detail_selection: list[tuple[str, int, bool]] = []

        for path, size, var in self._entries:
            checked = bool(var.get())
            detail_selection.append((path, size, checked))
            if not checked:
                continue
            if path.startswith("[整项]"):
                selected_paths = list(self.item.paths)
                selected_bytes = self.item.size_bytes
                break
            selected_paths.append(path)
            selected_bytes += size

        if any(p.startswith("[整项]") for p, _, _ in self._entries):
            self.item.selected = bool(self.group_var.get())
        else:
            self.item.paths = selected_paths
            self.item.size_bytes = selected_bytes
            self.item.selected = bool(selected_paths)

        self.item.meta["detail_selection"] = detail_selection
        if self.on_apply:
            self.on_apply(self.item)
        self._close()
