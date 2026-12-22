"""C: drive cleanup page — flowing card grid, large checks, mouse-wheel scroll."""

from __future__ import annotations

import shutil
import tkinter as tk
from tkinter import messagebox, ttk

from custodian.engine.models import CleanItem, RiskLevel, ScanResult, format_bytes
from custodian.gui import workers
from custodian.gui.detail_dialog import DetailDialog
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.icons import photo_image_for
from custodian.gui.ignore_store import load_ignored, save_ignored
from custodian.gui import scroll as scroll_util
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import RoundedButton

CARD_W = 156
CARD_H = 286
CARD_PAD_X = 14
CARD_PAD_Y = 14
CHECK_SIZE = 28


class FlowHost(tk.Frame):
    """Place children left-to-right and wrap by available width."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self._cards: list[tk.Widget] = []
        self.bind("<Configure>", self._on_configure)
        self._last_width = 0

    def clear(self) -> None:
        for w in self._cards:
            w.destroy()
        self._cards.clear()
        self.configure(height=1)

    def add(self, widget: tk.Widget) -> None:
        self._cards.append(widget)
        widget.place(x=0, y=0)

    def reflow(self, width: int | None = None) -> None:
        width = width or max(self.winfo_width(), 1)
        if width < 40:
            return
        x = y = 0
        row_h = 0
        for card in self._cards:
            # Prefer requested size; fall back to fixed card size
            cw = max(card.winfo_reqwidth(), CARD_W)
            ch = max(card.winfo_reqheight(), CARD_H)
            if x > 0 and x + cw > width:
                x = 0
                y += row_h + CARD_PAD_Y
                row_h = 0
            card.place(x=x, y=y, width=cw)
            x += cw + CARD_PAD_X
            row_h = max(row_h, ch)
        total_h = y + row_h + 4 if self._cards else 1
        self.configure(height=total_h)
        self._last_width = width

    def _on_configure(self, event) -> None:
        if abs(event.width - self._last_width) >= 8:
            self.reflow(event.width)


class CDrivePage(ttk.Frame):
    def __init__(
        self,
        master,
        *,
        set_status,
        schedule,
        on_ignored_changed=None,
        is_elevated=None,
        request_elevate=None,
        **kwargs,
    ) -> None:
        super().__init__(master, **kwargs)
        self.set_status = set_status
        self.schedule = schedule
        self.on_ignored_changed = on_ignored_changed
        self.is_elevated = is_elevated or (lambda: False)
        self.request_elevate = request_elevate
        self._scan_result: ScanResult | None = None
        self._vars: dict[str, tk.BooleanVar] = {}
        self._items: dict[str, CleanItem] = {}
        self._ignored_names: dict[str, str] = load_ignored()
        self._ignored: set[str] = set(self._ignored_names.keys())
        self._photo_refs: list[tk.PhotoImage] = []
        self._card_widgets: dict[str, tk.Frame] = {}
        self._size_labels: dict[str, tk.Label] = {}
        self._check_labels: dict[str, tk.Label] = {}
        self._flow_hosts: list[FlowHost] = []
        self._reflow_job: str | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Soft "card" header with outer shadow strip
        header_shadow = tk.Frame(self, bg=COLORS["shadow"])
        header_shadow.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 14))
        header = tk.Frame(
            header_shadow, bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"], highlightthickness=1,
        )
        header.pack(fill="both", expand=True, padx=0, pady=(0, 2))
        header.columnconfigure(0, weight=1)

        self.free_label = tk.Label(
            header, text="点击「开始扫描」分析 C 盘",
            font=FONTS["title"],
            fg=COLORS["accent"], bg=COLORS["card"], anchor="w",
        )
        self.free_label.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 6))
        self.meta_label = tk.Label(
            header, text="", font=FONTS["body"],
            fg=COLORS["muted"], bg=COLORS["card"], anchor="w",
        )
        self.meta_label.grid(row=1, column=0, sticky="ew", padx=20)

        self.space_bar = ttk.Progressbar(header, mode="determinate", maximum=100)
        self.space_bar.grid(row=2, column=0, sticky="ew", padx=20, pady=(12, 16))

        btns = tk.Frame(header, bg=COLORS["card"])
        btns.grid(row=0, column=1, rowspan=3, padx=20, pady=16)
        self.scan_btn = RoundedButton(
            btns, text="开始扫描", command=self.start_scan,
            width=148, height=46,
            bg_color="#FFFFFF", fg_color=COLORS["primary"],
            hover_color="#E8F8F0", border_color=COLORS["primary"],
            outline=True,
        )
        self.scan_btn.pack(pady=(0, 12))
        self.clean_btn = RoundedButton(
            btns, text="一键清理", command=self.start_clean,
            width=148, height=48,
            bg_color=COLORS["primary"], fg_color="white",
            hover_color=COLORS["primary_hover"],
        )
        self.clean_btn.pack()
        self.clean_btn.configure(state="disabled")

        canvas_wrap = tk.Frame(self, bg=COLORS["bg"])
        canvas_wrap.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 14))
        canvas_wrap.rowconfigure(0, weight=1)
        canvas_wrap.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_wrap, bg=COLORS["bg"], highlightthickness=0)
        scroll = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.sections = tk.Frame(self.canvas, bg=COLORS["bg"])
        self._win = self.canvas.create_window((0, 0), window=self.sections, anchor="nw")
        self.sections.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._update_disk_meta()

    def activate_scroll(self) -> None:
        scroll_util.set_active(self._on_mousewheel)

    def _on_mousewheel(self, event) -> None:
        scroll_util.scroll_canvas(self.canvas, event)

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self._win, width=event.width)
        if self._reflow_job:
            try:
                self.after_cancel(self._reflow_job)
            except tk.TclError:
                pass
        self._reflow_job = self.after(80, self._reflow_all)

    def _reflow_all(self) -> None:
        self._reflow_job = None
        width = max(self.canvas.winfo_width() - 4, 100)
        for host in self._flow_hosts:
            host.reflow(width)
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_disk_meta(self, selected: int = 0, total: int = 0) -> None:
        try:
            free = shutil.disk_usage("C:\\").free
        except OSError:
            free = 0
        if total > 0:
            self.free_label.configure(
                text=f"{format_bytes(total)} 可释放，已选 {format_bytes(selected)}"
            )
            self.space_bar["value"] = int(min(100, selected / total * 100)) if total else 0
        else:
            self.free_label.configure(text="点击「开始扫描」分析 C 盘")
            self.space_bar["value"] = 0
        self.meta_label.configure(text=f"当前 C 盘可用空间 {format_bytes(free)}")

    def _on_progress(self, message: str, value: float) -> None:
        pct = int(min(100, max(0, value * 100)))
        self.set_status(f"{message} ({pct}%)")
        self.space_bar["value"] = pct
        self.meta_label.configure(text=message)
        # Do not call update_idletasks here — it freezes the UI under load.

    def start_scan(self) -> None:
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.space_bar["value"] = 0
        self.set_status("正在扫描…")
        self._clear_sections()
        workers.start_scan(
            on_progress=self._on_progress,
            on_ok=self._on_scan_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        self.set_status("操作失败")
        messagebox.showerror("错误", err)

    def _on_scan_done(self, result: ScanResult) -> None:
        self._scan_result = result
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        self._rebuild(result)
        self._refresh_totals()
        msg = f"扫描完成，用时 {result.elapsed_seconds:.1f}s"
        if result.errors:
            msg += f"；警告 {len(result.errors)} 条"
        self.set_status(msg)

    def _clear_sections(self) -> None:
        self._vars.clear()
        self._items.clear()
        self._card_widgets.clear()
        self._size_labels.clear()
        self._check_labels.clear()
        self._photo_refs.clear()
        self._flow_hosts.clear()
        for child in self.sections.winfo_children():
            child.destroy()

    def _rebuild(self, result: ScanResult) -> None:
        prev_selected = {i: v.get() for i, v in self._vars.items()}
        self._clear_sections()

        for cat in result.categories:
            section = tk.Frame(self.sections, bg=COLORS["bg"])
            section.pack(fill="x", pady=(8, 16))
            tk.Label(
                section, text=cat.name, font=FONTS["h2"],
                fg=COLORS["text"], bg=COLORS["bg"], anchor="w",
            ).pack(fill="x", padx=6, pady=(0, 2))
            if cat.description:
                tk.Label(
                    section, text=cat.description, font=FONTS["small"],
                    fg=COLORS["muted"], bg=COLORS["bg"], anchor="w",
                ).pack(fill="x", padx=6, pady=(0, 10))

            flow = FlowHost(section, bg=COLORS["bg"])
            flow.pack(fill="x", padx=2)
            self._flow_hosts.append(flow)

            for item in cat.items:
                if item.id in self._ignored:
                    continue
                selected = prev_selected.get(item.id, item.selected)
                card = self._make_card(flow, item, selected)
                self._card_widgets[item.id] = card
                flow.add(card)

        self.update_idletasks()
        self._reflow_all()
        self._wheel_active = True

    def _paint_check(self, item_id: str) -> None:
        lbl = self._check_labels.get(item_id)
        var = self._vars.get(item_id)
        if not lbl or not var:
            return
        if var.get():
            lbl.configure(
                text="✓", bg=COLORS["primary"], fg="white",
                relief="flat", bd=0,
            )
        else:
            lbl.configure(
                text="", bg="#FFFFFF", fg=COLORS["primary"],
                relief="solid", bd=2,
            )

    def _toggle_item(self, item_id: str) -> None:
        var = self._vars.get(item_id)
        if not var:
            return
        var.set(not var.get())
        self._paint_check(item_id)
        self._refresh_totals()

    def _make_card(self, parent: tk.Frame, item: CleanItem, selected: bool) -> tk.Frame:
        # Soft white tile; hover highlights border / background
        shell = tk.Frame(
            parent, bg=COLORS["shadow"], width=CARD_W, height=CARD_H,
        )
        shell.pack_propagate(False)
        card = tk.Frame(
            shell, bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"], highlightthickness=1,
        )
        card.pack(fill="both", expand=True, padx=0, pady=(0, 2))

        var = tk.BooleanVar(value=bool(selected) and item.id not in self._ignored)
        self._vars[item.id] = var
        self._items[item.id] = item

        hover_state = {"on": False}

        def set_hover(on: bool) -> None:
            if hover_state["on"] == on:
                return
            hover_state["on"] = on
            bg = "#F3FBF7" if on else COLORS["card"]
            if on:
                shell.configure(bg=COLORS["primary"])
                card.configure(
                    bg=bg,
                    highlightbackground=COLORS["primary"],
                    highlightthickness=2,
                )
            else:
                shell.configure(bg=COLORS["shadow"])
                card.configure(
                    bg=bg,
                    highlightbackground=COLORS["border_soft"],
                    highlightthickness=1,
                )
            try:
                name_lbl.configure(bg=bg)
                size_lbl.configure(bg=bg)
                icon_wrap.configure(bg=bg)
                icon_lbl.configure(bg=bg)
                ignore_btn.configure(
                    bg=bg,
                    fg=COLORS["primary"] if on else COLORS["muted"],
                )
            except Exception:  # noqa: BLE001
                pass

        def on_enter(_e=None) -> None:
            set_hover(True)

        def on_leave(e=None) -> None:
            if e is not None:
                try:
                    x, y = shell.winfo_pointerxy()
                    w = shell.winfo_containing(x, y)
                    while w is not None:
                        if w is shell:
                            return
                        w = getattr(w, "master", None)
                except tk.TclError:
                    pass
            set_hover(False)

        icon_wrap = tk.Frame(card, bg=COLORS["card"], width=92, height=92)
        icon_wrap.pack(pady=(10, 0))
        icon_wrap.pack_propagate(False)

        try:
            photo = photo_image_for(card, item.id, item.name, size=84)
            self._photo_refs.append(photo)
            icon_lbl = tk.Label(
                icon_wrap, image=photo, bg=COLORS["card"], bd=0, cursor="hand2",
            )
        except tk.TclError:
            icon_lbl = tk.Label(
                icon_wrap, text=item.name[:1],
                bg=COLORS["primary"], fg="white",
                font=FONTS["h1"], cursor="hand2",
            )
        icon_lbl.place(relx=0.5, rely=0.5, anchor="center")

        check = tk.Label(
            icon_wrap,
            text="",
            width=2,
            height=1,
            font=("Segoe UI", 14, "bold"),
            cursor="hand2",
        )
        check.place(
            relx=1.0, rely=1.0, x=-2, y=-2, anchor="se",
            width=CHECK_SIZE, height=CHECK_SIZE,
        )
        self._check_labels[item.id] = check
        self._paint_check(item.id)

        check.bind("<Button-1>", lambda e, iid=item.id: self._toggle_item(iid))
        icon_lbl.bind("<Button-1>", lambda e, iid=item.id: self._toggle_item(iid))

        name = item.name if len(item.name) <= 12 else item.name[:11] + "…"
        name_lbl = tk.Label(
            card, text=name, font=FONTS["card_name"],
            fg="#333333", bg=COLORS["card"],
        )
        name_lbl.pack(pady=(8, 1))

        size_color = COLORS["orange"] if item.size_bytes > 0 else COLORS["muted"]
        size_lbl = tk.Label(
            card,
            text=item.size_label if item.size_bytes > 0 else "0KB",
            font=FONTS["card_size"],
            fg=size_color, bg=COLORS["card"],
        )
        size_lbl.pack()
        self._size_labels[item.id] = size_lbl

        detail_btn = RoundedButton(
            card, text="详情", command=lambda i=item: self._show_detail(i),
            width=108, height=34,
            bg_color=COLORS["orange"], fg_color="white",
            hover_color="#e87a2a",
        )
        detail_btn.pack(pady=(8, 4))

        ignore_btn = tk.Label(
            card, text="忽略", fg=COLORS["muted"], bg=COLORS["card"],
            font=("Microsoft YaHei UI", 11, "underline"), cursor="hand2",
        )
        ignore_btn.pack(pady=(0, 12))
        ignore_btn.bind("<Button-1>", lambda e, i=item: self._ask_ignore(i))

        for w in (shell, card, icon_wrap, icon_lbl, name_lbl, size_lbl, ignore_btn):
            w.bind("<Enter>", on_enter, add="+")
            w.bind("<Leave>", on_leave, add="+")

        return shell

    def _show_detail(self, item: CleanItem) -> None:
        root = self.winfo_toplevel()

        def on_apply(updated: CleanItem) -> None:
            self._items[updated.id] = updated
            if updated.id in self._vars:
                self._vars[updated.id].set(bool(updated.selected))
                self._paint_check(updated.id)
            size_lbl = self._size_labels.get(updated.id)
            if size_lbl:
                size_lbl.configure(
                    text=updated.size_label if updated.size_bytes > 0 else "0KB",
                    fg=COLORS["orange"] if updated.size_bytes > 0 else COLORS["muted"],
                )
            self._refresh_totals()
            self.set_status(
                f"已更新「{updated.name}」：已选 {format_bytes(updated.size_bytes)}"
            )

        DetailDialog(root, item, on_apply=on_apply)

    def _persist_ignored(self) -> None:
        save_ignored(self._ignored_names)
        if self.on_ignored_changed:
            self.on_ignored_changed()

    def _ask_ignore(self, item: CleanItem) -> None:
        root = self.winfo_toplevel()
        ok = ask_confirm(
            root,
            f"忽略【{item.name}】，今后将不对此项扫描清理，您确定忽略？",
            title="Custodian",
        )
        if ok:
            self._ignore_item(item)

    def _ignore_item(self, item: CleanItem) -> None:
        self._ignored.add(item.id)
        self._ignored_names[item.id] = item.name
        if item.id in self._vars:
            self._vars[item.id].set(False)
        card = self._card_widgets.pop(item.id, None)
        if card:
            for host in self._flow_hosts:
                if card in host._cards:
                    host._cards.remove(card)
                    break
            card.destroy()
        self._items.pop(item.id, None)
        self._vars.pop(item.id, None)
        self._size_labels.pop(item.id, None)
        self._check_labels.pop(item.id, None)
        self._reflow_all()
        self._refresh_totals()
        self._persist_ignored()
        self.set_status(f"已忽略：{item.name}")

    def restore_ignored(self, item_id: str, *, silent: bool = False) -> None:
        """Cancel ignore and refresh cards if scan data is available."""
        self._ignored.discard(item_id)
        self._ignored_names.pop(item_id, None)
        self._persist_ignored()
        self.set_status("已取消忽略，重新扫描以显示该项" if self._scan_result else "已取消忽略")
        if self._scan_result is not None:
            self._rebuild(self._scan_result)
            self._refresh_totals()
        if not silent:
            show_info(
                self.winfo_toplevel(),
                "已从忽略列表移除。若未立即出现，请再点一次「开始扫描」即可恢复扫描清理。",
                title="取消忽略项",
            )

    def _sync(self) -> list[CleanItem]:
        out: list[CleanItem] = []
        for item_id, var in self._vars.items():
            if item_id in self._ignored:
                continue
            item = self._items[item_id]
            item.selected = bool(var.get())
            out.append(item)
        return out

    def _refresh_totals(self) -> None:
        items = self._sync()
        selected = sum(i.size_bytes for i in items if i.selected)
        total = sum(i.size_bytes for i in items)
        self._update_disk_meta(selected=selected, total=total)

    def start_clean(self) -> None:
        items = [i for i in self._sync() if i.selected]
        if not items:
            messagebox.showinfo("提示", "请先勾选要清理的项目。")
            return
        need_admin = [i for i in items if i.requires_admin]
        if need_admin and not self.is_elevated():
            names = "、".join(i.name for i in need_admin[:6])
            if messagebox.askyesno(
                "需要管理员权限",
                f"以下项目通常需要管理员权限才能删除：\n\n{names}\n\n"
                "是否先以管理员身份重新启动？\n"
                "选「否」将继续以当前权限清理（可能部分失败）。",
            ):
                if self.request_elevate:
                    self.request_elevate()
                return
        dangerous = [i for i in items if i.risk == RiskLevel.DANGEROUS]
        allow_dangerous = False
        if dangerous:
            names = "、".join(i.name for i in dangerous[:8])
            if not messagebox.askyesno(
                "高风险确认",
                f"以下项目风险较高，确认继续？\n\n{names}\n\n建议先备份重要数据。",
            ):
                return
            allow_dangerous = True
        freed_est = sum(i.size_bytes for i in items)
        if not messagebox.askyesno(
            "确认清理",
            f"即将清理 {len(items)} 项，约 {format_bytes(freed_est)}。\n"
            "缓存/临时文件将直接删除以立即释放空间；\n"
            "较高风险项优先移至回收站。是否继续？",
        ):
            return

        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.space_bar["value"] = 0
        self.free_label.configure(text="正在清理…")
        workers.start_clean(
            items,
            allow_dangerous=allow_dangerous,
            on_progress=self._on_progress,
            on_ok=self._on_clean_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_clean_done(self, result) -> None:
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        msg = (
            f"清理完成：删除约 {result.deleted_files} 个文件，"
            f"释放 {format_bytes(result.freed_bytes)}。"
        )
        if result.log_path:
            msg += f"\n日志：{result.log_path}"
        perm_fails = [f for f in result.failed if "无权限" in f or "占用" in f]
        if result.failed:
            msg += f"\n失败 {len(result.failed)} 项"
            if perm_fails and not self.is_elevated():
                msg += "（多为权限不足，建议以管理员运行后重试）"
            elif perm_fails:
                msg += "（多为文件被占用，可关闭相关软件后重试）"
            else:
                msg += "。"
        self.set_status("清理完成")
        messagebox.showinfo("清理完成", msg)
        if perm_fails and not self.is_elevated() and self.request_elevate:
            if messagebox.askyesno(
                "以管理员重试？",
                "部分文件因权限未能删除。是否以管理员身份重新启动后再清理？",
            ):
                self.request_elevate()
                return
        self.start_scan()
