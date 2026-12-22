"""清理项目详情 — scrollable file picker (WPS-style)."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk
from typing import Callable

from custodian.engine.models import CleanItem, format_bytes
from custodian.engine.size import collect_files, dir_size, file_size
from custodian.gui import scroll as scroll_util
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import BigCheck, RoundedButton

# Soft cap so opening details stays responsive
MAX_ENUMERATE = 1500


class DetailDialog(tk.Toplevel):
    """Show files under a CleanItem; user can tick/untick then Confirm."""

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
        self.title("清理项目详情")
        self.geometry("760x600")
        self.minsize(680, 500)
        self.configure(bg=COLORS["card"])
        self.transient(master)
        self.grab_set()

        self._entries: list[tuple[str, int, tk.BooleanVar]] = []
        self._visible = self.PAGE_SIZE
        self._expanded = True

        self._build_header()
        self._build_list()
        self._load_files()
        self._render_rows()
        self._update_summary()

        self.bind("<Escape>", lambda e: self._close())

        self.update_idletasks()
        try:
            px = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
            py = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 2
            self.geometry(f"+{max(0, px)}+{max(0, py)}")
        except tk.TclError:
            pass

    def _build_header(self) -> None:
        head = tk.Frame(self, bg=COLORS["card"])
        head.pack(fill="x", padx=22, pady=(18, 12))
        head.columnconfigure(1, weight=1)

        tk.Label(
            head, text="📋", font=("Segoe UI Emoji", 40),
            bg=COLORS["card"], fg=COLORS["link"],
        ).grid(row=0, column=0, rowspan=2, padx=(0, 16), sticky="n")

        tk.Label(
            head, text=self.item.name, font=FONTS["h1"],
            fg=COLORS["text"], bg=COLORS["card"], anchor="w",
        ).grid(row=0, column=1, sticky="w")

        self.summary_lbl = tk.Label(
            head, text="", font=FONTS["body"],
            fg=COLORS["orange"], bg=COLORS["card"], anchor="w",
        )
        self.summary_lbl.grid(row=1, column=1, sticky="w", pady=(6, 0))

        actions = tk.Frame(head, bg=COLORS["card"])
        actions.grid(row=0, column=2, rowspan=2, sticky="e")

        cancel_all = tk.Label(
            actions, text="取消全部", font=FONTS["body"],
            fg=COLORS["link"], bg=COLORS["card"], cursor="hand2",
        )
        cancel_all.pack(side="left", padx=(0, 18))
        cancel_all.bind("<Button-1>", lambda e: self._select_all(False))

        RoundedButton(
            actions, text="确定", command=self._confirm,
            width=110, height=42, radius=14,
            bg_color=COLORS["primary"], fg_color="white",
            hover_color=COLORS["primary_hover"],
        ).pack(side="left")

        if self.item.description:
            tk.Label(
                self, text=self.item.description, font=FONTS["small"],
                fg=COLORS["muted"], bg=COLORS["card"], anchor="w",
                wraplength=700, justify="left",
            ).pack(fill="x", padx=22, pady=(0, 8))

    def _build_list(self) -> None:
        wrap = tk.Frame(
            self, bg=COLORS["card"],
            highlightbackground=COLORS["border"], highlightthickness=1,
        )
        wrap.pack(fill="both", expand=True, padx=22, pady=(0, 18))
        wrap.rowconfigure(1, weight=1)
        wrap.columnconfigure(0, weight=1)

        self.group_bar = tk.Frame(wrap, bg=COLORS["card"])
        self.group_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        self.group_bar.columnconfigure(2, weight=1)

        self.group_var = tk.BooleanVar(value=True)
        self._group_check = BigCheck(
            self.group_bar, self.group_var,
            size=28, command=self._on_group_toggle, bg=COLORS["card"],
        )
        self._group_check.grid(row=0, column=0, padx=(10, 10), pady=6)

        tk.Label(
            self.group_bar, text="📁", font=("Segoe UI Emoji", 15), bg=COLORS["card"],
        ).grid(row=0, column=1)

        tk.Label(
            self.group_bar, text=self.item.name, font=FONTS["body_bold"],
            fg=COLORS["text"], bg=COLORS["card"], anchor="w",
        ).grid(row=0, column=2, sticky="w", padx=8)

        self.group_size_lbl = tk.Label(
            self.group_bar, text="", font=FONTS["body_bold"],
            fg=COLORS["orange"], bg=COLORS["card"],
        )
        self.group_size_lbl.grid(row=0, column=3, padx=10)

        self.chevron = tk.Label(
            self.group_bar, text="▼", font=FONTS["body"],
            fg=COLORS["muted"], bg=COLORS["card"], cursor="hand2",
        )
        self.chevron.grid(row=0, column=4, padx=(0, 8))
        self.chevron.bind("<Button-1>", lambda e: self._toggle_expand())

        list_frame = tk.Frame(wrap, bg=COLORS["card"])
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(list_frame, bg=COLORS["card"], highlightthickness=0)
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.rows = tk.Frame(self.canvas, bg=COLORS["card"])
        self._win = self.canvas.create_window((0, 0), window=self.rows, anchor="nw")
        self.rows.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._win, width=e.width),
        )

        self._prev_scroll = scroll_util.get_active()
        scroll_util.set_active(self._on_mousewheel)
        self.protocol("WM_DELETE_WINDOW", self._close)

        self.more_lbl = tk.Label(
            wrap, text="", font=FONTS["body"],
            fg=COLORS["link"], bg=COLORS["card"], cursor="hand2",
        )
        self.more_lbl.grid(row=2, column=0, pady=12)
        self.more_lbl.bind("<Button-1>", lambda e: self._show_more())

    def _on_mousewheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def _close(self) -> None:
        scroll_util.set_active(self._prev_scroll)
        try:
            root = self.master.winfo_toplevel()
            key = getattr(root, "_active_page", "cdrive")
            if key == "ignored" and hasattr(root, "_ignored_page"):
                root._ignored_page.activate_scroll()
            elif hasattr(root, "_cdrive_page"):
                root._cdrive_page.activate_scroll()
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
        """Build list of (path, size). Prefer files; fall back to roots."""
        if not self.item.paths:
            return []

        # Fast path: list each configured root with its size (dirs OK)
        roots: list[tuple[str, int]] = []
        for p in self.item.paths:
            if not os.path.exists(p):
                continue
            roots.append((p, dir_size(p)))

        # Also expand into files for finer control (capped)
        expanded: list[tuple[str, int]] = []
        try:
            all_files = collect_files(self.item.paths)
        except Exception:  # noqa: BLE001
            all_files = []

        if all_files:
            # Sort by size desc, keep top N
            sized: list[tuple[str, int]] = []
            for fp in all_files:
                sized.append((fp, file_size(fp)))
            sized.sort(key=lambda x: x[1], reverse=True)
            expanded = sized[:MAX_ENUMERATE]
            return expanded

        return roots

    def _render_rows(self) -> None:
        for child in self.rows.winfo_children():
            child.destroy()
        if not self._expanded:
            self.more_lbl.configure(text="")
            return

        show = self._entries[: self._visible]
        for idx, (path, size, var) in enumerate(show):
            bg = COLORS["card"] if idx % 2 == 0 else COLORS["row"]
            row = tk.Frame(self.rows, bg=bg)
            row.pack(fill="x", padx=6, pady=1)
            row.columnconfigure(1, weight=1)

            chk = BigCheck(row, var, size=24, bg=bg)
            chk.grid(row=0, column=0, padx=(14, 10), pady=12)

            display = path
            if not path.startswith("[整项]") and len(display) > 68:
                display = display[:30] + " … " + display[-28:]

            path_lbl = tk.Label(
                row, text=display, font=FONTS["small"],
                fg="#555555", bg=bg, anchor="w",
            )
            path_lbl.grid(row=0, column=1, sticky="ew", pady=10)
            # Full path tooltip via status-like hover text on the label itself briefly
            path_lbl.bind("<Enter>", lambda e, full=path, lbl=path_lbl: lbl.configure(text=full if len(full) < 100 else full[:97] + "…"))
            path_lbl.bind("<Leave>", lambda e, short=display, lbl=path_lbl: lbl.configure(text=short))

            tk.Label(
                row, text=format_bytes(size) if size else "—",
                font=FONTS["body"], fg=COLORS["text"], bg=bg, width=10, anchor="e",
            ).grid(row=0, column=2, padx=(8, 16), pady=10)

            def _wheel(event) -> None:
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

            for w in (row, path_lbl):
                w.bind("<MouseWheel>", _wheel)

        remaining = len(self._entries) - self._visible
        if remaining > 0:
            self.more_lbl.configure(text=f"查看更多({remaining})")
        else:
            self.more_lbl.configure(text="")

    def _show_more(self) -> None:
        self._visible = min(len(self._entries), self._visible + self.PAGE_SIZE)
        self._render_rows()

    def _toggle_expand(self) -> None:
        self._expanded = not self._expanded
        self.chevron.configure(text="▼" if self._expanded else "▶")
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
        self.summary_lbl.configure(
            text=f"共 {format_bytes(total)}，已选 {format_bytes(selected)}"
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
                # Keep original paths for special items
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
