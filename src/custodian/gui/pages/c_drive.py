"""C: drive cleanup page — hero storage card, welcome screen, filter bar, responsive cards."""

from __future__ import annotations

import shutil
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from custodian.engine.models import CleanItem, RiskLevel, ScanResult, format_bytes
from custodian.gui import scroll as scroll_util
from custodian.gui import workers
from custodian.gui.detail_dialog import DetailDialog
from custodian.gui.dialogs import ask_confirm, show_info
from custodian.gui.icons import app_icon_photo, photo_image_for
from custodian.gui.ignore_store import load_ignored, save_ignored
from custodian.gui.styles import COLORS, FONTS
from custodian.gui.widgets import CanvasCheck, DiskUsageBar, RoundedButton, _round_rect_points

CARD_GAP = 12


class _CardMetrics:
    """Measure DPI-scaled card dimensions from actual Tk font metrics."""

    def __init__(self, widget: tk.Misc) -> None:
        self.name_font = tkfont.Font(root=widget, font=FONTS["card_name"])
        self.tiny_font = tkfont.Font(root=widget, font=FONTS["tiny"])
        self.size_font = tkfont.Font(root=widget, font=FONTS["card_size"])
        self.small_font = tkfont.Font(root=widget, font=FONTS["small"])

        try:
            dpi = float(widget.winfo_fpixels("1i"))
        except tk.TclError:
            dpi = 96.0
        scale = max(1.0, dpi / 96.0)

        self.icon_size = 44
        self.pad_x = 14
        self.pad_y = 14
        self.name_h = self.name_font.metrics("linespace")
        self.badge_h = self.tiny_font.metrics("linespace") + 6
        self.size_h = self.size_font.metrics("linespace")
        self.btn_h = max(24, self.small_font.metrics("linespace") + 10)
        self.btn_w = max(54, self.small_font.measure("详情") + 22)
        self.ignore_w = self.small_font.measure("忽略") + 10
        self.bot_h = max(self.size_h, self.btn_h)

        self.row1_y = self.pad_y
        self.row2_y = self.row1_y + self.name_h + 7
        self.row3_y = self.row2_y + self.badge_h + 10
        self.content_bottom = self.row3_y + self.bot_h
        self.card_h = max(self.icon_size + self.pad_y * 2, self.content_bottom + self.pad_y)
        self.min_card_w = min(330, max(285, int(275 * scale)))


class ItemCard(tk.Canvas):
    """Single-Canvas cleanup item card (1 HWND per card, DPI-safe, zero clip)."""

    _RISK_STYLE = {
        RiskLevel.SAFE: ("安全", COLORS["safe_bg"], COLORS["safe_fg"]),
        RiskLevel.CAUTION: ("谨慎", COLORS["caution_bg"], COLORS["caution_fg"]),
        RiskLevel.DANGEROUS: ("高风险", COLORS["danger_bg"], COLORS["danger_fg"]),
    }

    def __init__(
        self,
        master,
        item: CleanItem,
        var: tk.BooleanVar,
        metrics: _CardMetrics,
        photo: tk.PhotoImage | None,
        *,
        on_toggle,
        on_detail,
        on_ignore,
    ) -> None:
        self.item = item
        self._var = var
        self._m = metrics
        self._photo = photo
        self._on_toggle = on_toggle
        self._on_detail = on_detail
        self._on_ignore = on_ignore

        self._card_w = metrics.min_card_w
        self._card_h = metrics.card_h
        self.content_bottom = metrics.content_bottom
        self._hovered = False
        self._hover_zone = ""  # "" | "detail" | "ignore"
        self._detail_box = (0.0, 0.0, 0.0, 0.0)
        self._ignore_box = (0.0, 0.0, 0.0, 0.0)

        super().__init__(
            master,
            width=self._card_w,
            height=self._card_h,
            bg=COLORS["bg"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        self._trace_id = var.trace_add("write", lambda *_: self._redraw())
        self.bind("<Destroy>", self._on_destroy)
        self.bind("<Configure>", self._on_configure)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self._redraw()

    def _on_destroy(self, _event=None) -> None:
        try:
            self._var.trace_remove("write", self._trace_id)
        except (tk.TclError, ValueError):
            pass

    def _on_configure(self, event) -> None:
        if event.width > 40 and (event.width != self._card_w or event.height != self._card_h):
            self._card_w = event.width
            self._card_h = event.height
            self._redraw()

    def _ellipsize(self, text: str, max_px: int, font: tkfont.Font) -> str:
        if max_px <= 20 or font.measure(text) <= max_px:
            return text
        ellipsis = "…"
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if font.measure(text[:mid] + ellipsis) <= max_px:
                lo = mid
            else:
                hi = mid - 1
        return text[:lo] + ellipsis

    def update_item(self, item: CleanItem) -> None:
        self.item = item
        self._redraw()

    def _zone_at(self, x: float, y: float) -> str:
        dx0, dy0, dx1, dy1 = self._detail_box
        if dx0 <= x <= dx1 and dy0 <= y <= dy1:
            return "detail"
        ix0, iy0, ix1, iy1 = self._ignore_box
        if ix0 <= x <= ix1 and iy0 <= y <= iy1:
            return "ignore"
        return ""

    def _on_motion(self, event) -> None:
        if scroll_util.is_scrolling():
            return
        zone = self._zone_at(event.x, event.y)
        if not self._hovered or zone != self._hover_zone:
            self._hovered = True
            self._hover_zone = zone
            self._redraw()

    def _on_leave(self, _event=None) -> None:
        if self._hovered or self._hover_zone:
            self._hovered = False
            self._hover_zone = ""
            self._redraw()

    def _on_click(self, event) -> None:
        zone = self._zone_at(event.x, event.y)
        if zone == "detail":
            self._on_detail(self.item)
        elif zone == "ignore":
            self._on_ignore(self.item)
        else:
            self._var.set(not self._var.get())
            self._on_toggle()

    def _draw_pill(
        self, x: float, y: float, text: str, bg: str, fg: str
    ) -> float:
        m = self._m
        tw = m.tiny_font.measure(text)
        pw = tw + 12
        ph = m.badge_h
        pts = _round_rect_points(x, y, x + pw, y + ph, 5)
        self.create_polygon(pts, smooth=True, splinesteps=20, fill=bg, outline=bg)
        self.create_text(
            x + pw / 2.0,
            y + ph / 2.0,
            text=text,
            font=m.tiny_font,
            fill=fg,
        )
        return x + pw + 6

    def _redraw(self) -> None:
        self.delete("all")
        m = self._m
        w = max(self._card_w, 180)
        h = max(self._card_h, m.card_h)

        card_bg = COLORS["card_hover"] if self._hovered else COLORS["card"]
        border = COLORS["primary"] if self._hovered else COLORS["border_soft"]

        # Card container
        pts = _round_rect_points(1.0, 1.0, w - 1.0, h - 1.0, 10)
        self.create_polygon(
            pts,
            smooth=True,
            splinesteps=28,
            fill=card_bg,
            outline=border,
            width=1.4 if self._hovered else 1.0,
        )

        # Left icon
        icon_x = m.pad_x
        icon_y = m.pad_y
        if self._photo is not None:
            self.create_image(icon_x, icon_y, image=self._photo, anchor="nw")
        else:
            ipts = _round_rect_points(
                icon_x, icon_y, icon_x + m.icon_size, icon_y + m.icon_size, 10
            )
            self.create_polygon(
                ipts, smooth=True, splinesteps=20, fill=COLORS["primary"], outline=""
            )
            self.create_text(
                icon_x + m.icon_size / 2.0,
                icon_y + m.icon_size / 2.0,
                text=self.item.name[:1],
                font=FONTS["h2"],
                fill="white",
            )

        cx = icon_x + m.icon_size + 12
        right_edge = w - m.pad_x

        # Row 1: Checkbox + Item name
        chk_sz = max(18, min(22, m.name_h))
        chk_x0 = right_edge - chk_sz
        chk_y0 = m.row1_y + max(0, (m.name_h - chk_sz) / 2.0)
        checked = bool(self._var.get())
        chk_fill = COLORS["primary"] if checked else "#FFFFFF"
        chk_border = COLORS["primary"] if (checked or self._hovered) else "#CBD5E1"
        cpts = _round_rect_points(chk_x0, chk_y0, chk_x0 + chk_sz, chk_y0 + chk_sz, 5)
        self.create_polygon(
            cpts, smooth=True, splinesteps=20, fill=chk_fill, outline=chk_border, width=1.4
        )
        if checked:
            self.create_line(
                chk_x0 + chk_sz * 0.27,
                chk_y0 + chk_sz * 0.52,
                chk_x0 + chk_sz * 0.44,
                chk_y0 + chk_sz * 0.69,
                chk_x0 + chk_sz * 0.74,
                chk_y0 + chk_sz * 0.33,
                fill="white",
                width=2.1,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )

        name_max_w = int(chk_x0 - cx - 8)
        title = self._ellipsize(self.item.name, name_max_w, m.name_font)
        self.create_text(
            cx,
            m.row1_y + m.name_h / 2.0,
            text=title,
            font=m.name_font,
            fill=COLORS["text"],
            anchor="w",
        )

        # Row 2: Risk + Admin pills
        bx = float(cx)
        r_label, r_bg, r_fg = self._RISK_STYLE.get(
            self.item.risk, self._RISK_STYLE[RiskLevel.SAFE]
        )
        bx = self._draw_pill(bx, m.row2_y, r_label, r_bg, r_fg)
        if self.item.requires_admin:
            self._draw_pill(bx, m.row2_y, "管理员", COLORS["admin_bg"], COLORS["admin_fg"])

        # Row 3: Size + Ignore link + Detail button
        row3_cy = m.row3_y + m.bot_h / 2.0
        size_txt = self.item.size_label if self.item.size_bytes > 0 else "0 KB"
        size_fg = (
            COLORS["primary_dark"]
            if self.item.size_bytes > 0 and self.item.risk == RiskLevel.SAFE
            else (COLORS["orange"] if self.item.size_bytes > 0 else COLORS["muted"])
        )
        self.create_text(
            cx,
            row3_cy,
            text=size_txt,
            font=m.size_font,
            fill=size_fg,
            anchor="w",
        )

        # Detail button
        dx1 = float(right_edge)
        dx0 = dx1 - m.btn_w
        dy0 = row3_cy - m.btn_h / 2.0
        dy1 = dy0 + m.btn_h
        self._detail_box = (dx0, dy0, dx1, dy1)
        det_fill = "#E2E8F0" if self._hover_zone == "detail" else "#F1F5F9"
        det_border = COLORS["primary"] if self._hover_zone == "detail" else COLORS["border"]
        dpts = _round_rect_points(dx0, dy0, dx1, dy1, 6)
        self.create_polygon(
            dpts, smooth=True, splinesteps=20, fill=det_fill, outline=det_border, width=1.1
        )
        self.create_text(
            (dx0 + dx1) / 2.0,
            row3_cy,
            text="详情",
            font=m.small_font,
            fill=COLORS["text"] if self._hover_zone == "detail" else COLORS["text_secondary"],
        )

        # Ignore link
        ix1 = dx0 - 8
        ix0 = ix1 - m.ignore_w
        self._ignore_box = (ix0, dy0, ix1, dy1)
        ign_fg = (
            COLORS["link"]
            if self._hover_zone == "ignore"
            else (COLORS["text_secondary"] if self._hovered else COLORS["muted"])
        )
        self.create_text(
            (ix0 + ix1) / 2.0,
            row3_cy,
            text="忽略",
            font=m.small_font,
            fill=ign_fg,
        )


class FlowHost(tk.Frame):
    """Responsive grid that computes column counts from DPI-aware metrics."""

    def __init__(self, master, metrics: _CardMetrics, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self._metrics = metrics
        self._cards: list[tk.Widget] = []
        self._last_width = 0
        self.bind("<Configure>", self._on_configure)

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
        if width < 60:
            return
        if not self._cards:
            self.configure(height=1)
            self._last_width = width
            return

        min_w = self._metrics.min_card_w
        card_h = self._metrics.card_h
        cols = max(1, (width + CARD_GAP) // (min_w + CARD_GAP))
        cw = max(240, (width - (cols - 1) * CARD_GAP) // cols)

        for idx, card in enumerate(self._cards):
            row = idx // cols
            col = idx % cols
            x = col * (cw + CARD_GAP)
            y = row * (card_h + CARD_GAP)
            card.place(x=x, y=y, width=cw, height=card_h)

        rows = (len(self._cards) + cols - 1) // cols
        total_h = rows * card_h + max(0, rows - 1) * CARD_GAP + 4
        self.configure(height=total_h)
        self._last_width = width

    def _on_configure(self, event) -> None:
        if abs(event.width - self._last_width) >= 6:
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

        self._card_metrics = _CardMetrics(self)
        self._photo_refs: list[tk.PhotoImage] = []
        self._card_widgets: dict[str, ItemCard] = {}
        self._section_stats: dict[str, tuple[tk.Label, tk.Label, list[str]]] = {}
        self._flow_hosts: list[FlowHost] = []
        self._reflow_job: str | None = None
        self._busy = False

        self.only_non_zero_var = tk.BooleanVar(value=False)
        self.search_var = tk.StringVar(value="")
        self._search_job: str | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._build_hero_card()
        self._build_filter_bar()
        self._build_scroll_area()
        self._show_welcome()
        self._update_disk_meta()

    def _build_hero_card(self) -> None:
        header = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        header.columnconfigure(0, weight=1)

        left = tk.Frame(header, bg=COLORS["card"])
        left.grid(row=0, column=0, sticky="ew", padx=22, pady=18)
        left.columnconfigure(0, weight=1)

        self.free_label = tk.Label(
            left,
            text="C 盘存储概览",
            font=FONTS["hero"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.free_label.grid(row=0, column=0, sticky="ew")

        self.meta_label = tk.Label(
            left,
            text="",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            anchor="w",
        )
        self.meta_label.grid(row=1, column=0, sticky="ew", pady=(4, 12))

        self.space_bar = DiskUsageBar(left, height=10, bg=COLORS["card"])
        self.space_bar.grid(row=2, column=0, sticky="ew")

        legend = tk.Frame(left, bg=COLORS["card"])
        legend.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._legend_items = []
        for color, text in (
            ("#3B82F6", "已用空间"),
            (COLORS["primary"], "可释放"),
            (COLORS["track"], "剩余可用"),
        ):
            dot = tk.Label(legend, text="●", font=("Segoe UI", 8), fg=color, bg=COLORS["card"])
            dot.pack(side="left")
            lbl = tk.Label(legend, text=text, font=FONTS["tiny"], fg=COLORS["muted"], bg=COLORS["card"])
            lbl.pack(side="left", padx=(2, 12))
            self._legend_items.extend([dot, lbl])

        btns = tk.Frame(header, bg=COLORS["card"])
        btns.grid(row=0, column=1, padx=(8, 22), pady=18)

        self.scan_btn = RoundedButton(
            btns,
            text="开始扫描",
            command=self.start_scan,
            width=128,
            height=38,
            variant="outline",
        )
        self.scan_btn.pack(side="left", padx=(0, 10))

        self.clean_btn = RoundedButton(
            btns,
            text="一键清理",
            command=self.start_clean,
            width=138,
            height=38,
            variant="primary",
        )
        self.clean_btn.pack(side="left")
        self.clean_btn.configure(state="disabled")

    def _build_filter_bar(self) -> None:
        self.filter_bar = tk.Frame(
            self,
            bg=COLORS["card"],
            highlightbackground=COLORS["border_soft"],
            highlightthickness=1,
        )
        # Shown only after scan results arrive
        self.filter_bar.columnconfigure(3, weight=1)

        quick = tk.Frame(self.filter_bar, bg=COLORS["card"])
        quick.grid(row=0, column=0, padx=(14, 8), pady=8)

        for label, cmd in (
            ("仅选安全项", self._select_safe_only),
            ("全选", lambda: self._select_all(True)),
            ("全不选", lambda: self._select_all(False)),
        ):
            btn = tk.Label(
                quick,
                text=label,
                font=FONTS["small"],
                fg=COLORS["link"],
                bg=COLORS["card"],
                cursor="hand2",
                padx=6,
                pady=2,
            )
            btn.pack(side="left", padx=(0, 6))
            btn.bind("<ButtonRelease-1>", lambda _e, fn=cmd: fn())

        tk.Frame(self.filter_bar, bg=COLORS["border_soft"], width=1, height=18).grid(
            row=0, column=1, padx=6
        )

        chk_wrap = tk.Frame(self.filter_bar, bg=COLORS["card"], cursor="hand2")
        chk_wrap.grid(row=0, column=2, padx=8)
        self._nz_check = CanvasCheck(
            chk_wrap,
            self.only_non_zero_var,
            size=18,
            command=self._apply_filters,
            bg=COLORS["card"],
        )
        self._nz_check.pack(side="left", padx=(0, 6))
        nz_lbl = tk.Label(
            chk_wrap,
            text="仅看可清理项 (>0B)",
            font=FONTS["small"],
            fg=COLORS["text_secondary"],
            bg=COLORS["card"],
            cursor="hand2",
        )
        nz_lbl.pack(side="left")
        nz_lbl.bind("<ButtonRelease-1>", lambda _e: self._nz_check._toggle())

        search_wrap = tk.Frame(self.filter_bar, bg=COLORS["card"])
        search_wrap.grid(row=0, column=4, padx=(8, 14), pady=8)
        tk.Label(
            search_wrap,
            text="筛选",
            font=FONTS["small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
        ).pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(
            search_wrap,
            textvariable=self.search_var,
            width=22,
        )
        self.search_entry.pack(side="left")
        self.search_var.trace_add("write", self._on_search_changed)

    def _build_scroll_area(self) -> None:
        canvas_wrap = tk.Frame(self, bg=COLORS["bg"])
        canvas_wrap.grid(row=2, column=0, sticky="nsew", padx=20, pady=(4, 14))
        canvas_wrap.rowconfigure(0, weight=1)
        canvas_wrap.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            canvas_wrap, bg=COLORS["bg"], highlightthickness=0, yscrollincrement=20
        )
        scroll = ttk.Scrollbar(
            canvas_wrap,
            orient="vertical",
            command=self.canvas.yview,
            style="Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.sections = tk.Frame(self.canvas, bg=COLORS["bg"])
        self._win = self.canvas.create_window((0, 0), window=self.sections, anchor="nw")
        self.sections.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _show_welcome(self) -> None:
        self._clear_sections()
        self.filter_bar.grid_remove()

        box = tk.Frame(self.sections, bg=COLORS["bg"])
        box.pack(fill="both", expand=True, pady=(18, 12))

        hero = tk.Frame(
            box,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        hero.pack(fill="x", pady=(0, 14))

        inner = tk.Frame(hero, bg=COLORS["card"])
        inner.pack(padx=32, pady=28)

        try:
            badge = app_icon_photo(inner, size=56)
            self._photo_refs.append(badge)
            tk.Label(inner, image=badge, bg=COLORS["card"], bd=0).pack(pady=(0, 12))
        except tk.TclError:
            pass

        tk.Label(
            inner,
            text="一键安全释放 C 盘空间",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["card"],
        ).pack()
        tk.Label(
            inner,
            text="覆盖常用软件缓存、微信/QQ 专清及 Windows 临时更新残留，逐项预览、可控清理。",
            font=FONTS["body"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
        ).pack(pady=(6, 18))

        RoundedButton(
            inner,
            text="立即扫描 C 盘",
            command=self.start_scan,
            width=168,
            height=42,
            variant="primary",
        ).pack()

        # 2x2 capability highlights
        grid = tk.Frame(box, bg=COLORS["bg"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="feat")
        grid.columnconfigure(1, weight=1, uniform="feat")

        features = [
            ("三级风险分级", "安全项默认勾选；谨慎项与高风险项（如休眠文件、Windows.old）默认不勾选并二次确认。"),
            ("系统路径白名单", "核心目录（System32、WinSxS、Program Files、注册表配置）受保护拦截，绝不误删。"),
            ("微信 / QQ 专清", "自动识别微信、QQ/TIM 缓存目录，支持点开「详情」按文件体积精细勾选。"),
            ("全程 JSONL 审计", "每次清理记录写入 %LOCALAPPDATA%\\Custodian\\logs，可随时在左侧打开日志复查。"),
        ]
        for idx, (title, desc) in enumerate(features):
            r, c = divmod(idx, 2)
            card = tk.Frame(
                grid,
                bg=COLORS["card"],
                highlightbackground=COLORS["border_soft"],
                highlightthickness=1,
            )
            card.grid(
                row=r,
                column=c,
                sticky="nsew",
                padx=(0 if c == 0 else 6, 6 if c == 0 else 0),
                pady=(0 if r == 0 else 6, 6 if r == 0 else 0),
            )
            tk.Label(
                card,
                text=title,
                font=FONTS["body_bold"],
                fg=COLORS["text"],
                bg=COLORS["card"],
                anchor="w",
            ).pack(fill="x", padx=18, pady=(14, 4))
            tk.Label(
                card,
                text=desc,
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
                anchor="w",
                justify="left",
                wraplength=360,
            ).pack(fill="x", padx=18, pady=(0, 14))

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
        self._reflow_job = self.after(60, self._reflow_all)

    def _reflow_all(self) -> None:
        self._reflow_job = None
        width = max(self.canvas.winfo_width() - 4, 120)
        for host in self._flow_hosts:
            host.reflow(width)
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_disk_meta(self, selected: int = 0, total: int = 0) -> None:
        try:
            usage = shutil.disk_usage("C:\\")
            disk_total = usage.total
            disk_used = usage.used
            disk_free = usage.free
        except OSError:
            disk_total = disk_used = disk_free = 0

        if total > 0:
            self.free_label.configure(
                text=f"发现 {format_bytes(total)} 可释放 · 已选 {format_bytes(selected)}"
            )
        else:
            self.free_label.configure(
                text="C 盘存储概览" if self._scan_result is None else "未发现需要清理的冗余项"
            )

        if disk_total > 0:
            self.meta_label.configure(
                text=(
                    f"C 盘已用 {format_bytes(disk_used)} / 总计 {format_bytes(disk_total)}"
                    f" · 剩余可用 {format_bytes(disk_free)}"
                )
            )
            if not self._busy:
                self.space_bar.set_disk(
                    disk_used / disk_total,
                    selected / disk_total if selected > 0 else 0.0,
                )
        else:
            self.meta_label.configure(text="点击「开始扫描」分析 C 盘可清理空间")
            if not self._busy:
                self.space_bar.set_disk(0.0, 0.0)

        if self._scan_result is not None and not self._busy:
            self.clean_btn.configure(
                text=f"清理 ({format_bytes(selected)})" if selected > 0 else "一键清理",
                state="normal" if selected > 0 else "disabled",
            )

    def _on_progress(self, message: str, value: float) -> None:
        pct = int(min(100, max(0, value * 100)))
        self.set_status(f"{message} ({pct}%)")
        self.space_bar.set_progress(value)
        self.meta_label.configure(text=f"{message} ({pct}%)")

    def start_scan(self) -> None:
        if self._busy:
            return
        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.free_label.configure(text="正在扫描 C 盘…")
        self.space_bar.set_progress(0.0)
        self.set_status("正在扫描 C 盘…")
        self.filter_bar.grid_remove()
        self._clear_sections()
        workers.start_scan(
            on_progress=self._on_progress,
            on_ok=self._on_scan_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_err(self, err: str) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal" if self._scan_result else "disabled")
        self.set_status("操作失败")
        self._update_disk_meta()
        messagebox.showerror("错误", err)

    def _on_scan_done(self, result: ScanResult) -> None:
        self._busy = False
        self._scan_result = result
        self.scan_btn.configure(state="normal", text="重新扫描")
        self.filter_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))
        self._rebuild(result)
        self._refresh_totals()
        msg = f"扫描完成，用时 {result.elapsed_seconds:.1f}s"
        if result.errors:
            msg += f"；跳过或警告 {len(result.errors)} 项"
        self.set_status(msg)

    def _clear_sections(self) -> None:
        self._vars.clear()
        self._items.clear()
        self._card_widgets.clear()
        self._section_stats.clear()
        self._photo_refs.clear()
        self._flow_hosts.clear()
        for child in self.sections.winfo_children():
            child.destroy()

    def _on_search_changed(self, *_args) -> None:
        if self._search_job:
            try:
                self.after_cancel(self._search_job)
            except tk.TclError:
                pass
        self._search_job = self.after(120, self._apply_filters)

    def _apply_filters(self) -> None:
        self._search_job = None
        if self._scan_result is not None:
            self._rebuild(self._scan_result)
            self._refresh_totals()

    def _select_all(self, value: bool) -> None:
        for iid, var in self._vars.items():
            if iid not in self._ignored:
                var.set(value)
        self._refresh_totals()

    def _select_safe_only(self) -> None:
        for iid, var in self._vars.items():
            item = self._items.get(iid)
            if item is not None:
                var.set(item.risk == RiskLevel.SAFE and item.size_bytes > 0)
        self._refresh_totals()

    def _toggle_section(self, item_ids: list[str]) -> None:
        vars_in_sec = [self._vars[iid] for iid in item_ids if iid in self._vars]
        if not vars_in_sec:
            return
        target = not all(v.get() for v in vars_in_sec)
        for v in vars_in_sec:
            v.set(target)
        self._refresh_totals()

    def _rebuild(self, result: ScanResult) -> None:
        prev_selected = {i: v.get() for i, v in self._vars.items()}
        self._clear_sections()

        only_nz = bool(self.only_non_zero_var.get())
        query = self.search_var.get().strip().lower()

        visible_sections = 0
        for cat in result.categories:
            visible_items = []
            for item in cat.items:
                if item.id in self._ignored:
                    continue
                if only_nz and item.size_bytes <= 0:
                    continue
                if query and query not in f"{item.name} {item.description} {item.id}".lower():
                    continue
                visible_items.append(item)

            if not visible_items:
                continue
            visible_sections += 1

            section = tk.Frame(self.sections, bg=COLORS["bg"])
            section.pack(fill="x", pady=(6, 14))

            # Section header row
            hdr = tk.Frame(section, bg=COLORS["bg"])
            hdr.pack(fill="x", padx=2, pady=(0, 8))
            hdr.columnconfigure(0, weight=1)

            title_box = tk.Frame(hdr, bg=COLORS["bg"])
            title_box.grid(row=0, column=0, sticky="w")
            tk.Label(
                title_box,
                text=cat.name,
                font=FONTS["h2"],
                fg=COLORS["text"],
                bg=COLORS["bg"],
                anchor="w",
            ).pack(side="left")
            if cat.description:
                tk.Label(
                    title_box,
                    text=f"  ·  {cat.description}",
                    font=FONTS["small"],
                    fg=COLORS["muted"],
                    bg=COLORS["bg"],
                    anchor="w",
                ).pack(side="left")

            right_box = tk.Frame(hdr, bg=COLORS["bg"])
            right_box.grid(row=0, column=1, sticky="e")

            stat_lbl = tk.Label(
                right_box,
                text="",
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["bg"],
            )
            stat_lbl.pack(side="left", padx=(0, 12))

            item_ids = [it.id for it in visible_items]
            toggle_lbl = tk.Label(
                right_box,
                text="本组全选",
                font=FONTS["small"],
                fg=COLORS["link"],
                bg=COLORS["bg"],
                cursor="hand2",
            )
            toggle_lbl.pack(side="left")
            toggle_lbl.bind("<ButtonRelease-1>", lambda _e, ids=item_ids: self._toggle_section(ids))
            self._section_stats[cat.id] = (stat_lbl, toggle_lbl, item_ids)

            flow = FlowHost(section, self._card_metrics, bg=COLORS["bg"])
            flow.pack(fill="x")
            self._flow_hosts.append(flow)

            for item in visible_items:
                selected = prev_selected.get(item.id, item.selected)
                card = self._make_card(flow, item, selected)
                self._card_widgets[item.id] = card
                flow.add(card)

        if visible_sections == 0:
            empty = tk.Frame(
                self.sections,
                bg=COLORS["card"],
                highlightbackground=COLORS["border_soft"],
                highlightthickness=1,
            )
            empty.pack(fill="x", pady=24)
            tk.Label(
                empty,
                text="没有符合当前筛选条件的项目",
                font=FONTS["h2"],
                fg=COLORS["text"],
                bg=COLORS["card"],
            ).pack(pady=(32, 6))
            tk.Label(
                empty,
                text="尝试清空搜索关键词或取消勾选「仅看可清理项」。",
                font=FONTS["small"],
                fg=COLORS["muted"],
                bg=COLORS["card"],
            ).pack(pady=(0, 32))

        self.update_idletasks()
        self._reflow_all()

    def _toggle_item(self, item_id: str) -> None:
        var = self._vars.get(item_id)
        if not var:
            return
        var.set(not var.get())
        self._refresh_totals()

    def _make_card(self, parent: tk.Frame, item: CleanItem, selected: bool) -> ItemCard:
        var = tk.BooleanVar(value=bool(selected) and item.id not in self._ignored)
        self._vars[item.id] = var
        self._items[item.id] = item

        photo = None
        try:
            photo = photo_image_for(parent, item.id, item.name, size=44)
            self._photo_refs.append(photo)
        except tk.TclError:
            pass

        return ItemCard(
            parent,
            item,
            var,
            self._card_metrics,
            photo,
            on_toggle=self._refresh_totals,
            on_detail=self._show_detail,
            on_ignore=self._ask_ignore,
        )

    def _show_detail(self, item: CleanItem) -> None:
        root = self.winfo_toplevel()

        def on_apply(updated: CleanItem) -> None:
            self._items[updated.id] = updated
            if updated.id in self._vars:
                self._vars[updated.id].set(bool(updated.selected))
            card = self._card_widgets.get(updated.id)
            if card is not None:
                card.update_item(updated)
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
            title="忽略确认",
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
                "已从忽略列表移除。若未立即出现，请再点一次「重新扫描」即可恢复扫描清理。",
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

        # Update per-section subtotals
        for stat_lbl, toggle_lbl, item_ids in self._section_stats.values():
            sec_items = [self._items[iid] for iid in item_ids if iid in self._items]
            sec_total = sum(i.size_bytes for i in sec_items)
            sec_sel = sum(i.size_bytes for i in sec_items if i.selected)
            stat_lbl.configure(
                text=f"共 {format_bytes(sec_total)} · 已选 {format_bytes(sec_sel)}"
            )
            all_sel = bool(sec_items) and all(i.selected for i in sec_items)
            toggle_lbl.configure(text="取消本组" if all_sel else "本组全选")

        self._update_disk_meta(selected=selected, total=total)

    def start_clean(self) -> None:
        if self._busy:
            return
        items = [i for i in self._sync() if i.selected]
        if not items:
            show_info(self.winfo_toplevel(), "请先勾选要清理的项目。", title="提示")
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
            if not ask_confirm(
                self.winfo_toplevel(),
                f"以下高风险项目清理后不可自动恢复：\n{names}\n\n确认继续清理？",
                title="高风险确认",
                ok_text="继续清理",
                kind="danger",
            ):
                return
            allow_dangerous = True
        freed_est = sum(i.size_bytes for i in items)
        if not ask_confirm(
            self.winfo_toplevel(),
            f"即将清理 {len(items)} 项，预计释放 {format_bytes(freed_est)}。\n"
            "缓存/临时文件将直接删除；较高风险项优先移至回收站。是否继续？",
            title="确认清理",
            ok_text="开始清理",
        ):
            return

        self._busy = True
        self.scan_btn.configure(state="disabled")
        self.clean_btn.configure(state="disabled")
        self.space_bar.set_progress(0.0)
        self.free_label.configure(text="正在清理选中项目…")
        workers.start_clean(
            items,
            allow_dangerous=allow_dangerous,
            on_progress=self._on_progress,
            on_ok=self._on_clean_done,
            on_err=self._on_err,
            schedule=self.schedule,
        )

    def _on_clean_done(self, result) -> None:
        self._busy = False
        self.scan_btn.configure(state="normal")
        self.clean_btn.configure(state="normal")
        msg = (
            f"清理完成：删除约 {result.deleted_files} 个文件，"
            f"释放 {format_bytes(result.freed_bytes)}。"
        )
        if result.log_path:
            msg += f"\n\n审计日志：{result.log_path}"
        perm_fails = [f for f in result.failed if "无权限" in f or "占用" in f]
        if result.failed:
            msg += f"\n\n跳过/失败 {len(result.failed)} 项"
            if perm_fails and not self.is_elevated():
                msg += "（多为权限不足，建议以管理员运行后重试）"
            elif perm_fails:
                msg += "（多为文件被占用，可关闭相关软件后重试）"
            else:
                msg += "。"
        self.set_status("清理完成")
        show_info(self.winfo_toplevel(), msg, title="清理完成")
        if perm_fails and not self.is_elevated() and self.request_elevate:
            if messagebox.askyesno(
                "以管理员重试？",
                "部分文件因权限未能删除。是否以管理员身份重新启动后再清理？",
            ):
                self.request_elevate()
                return
        self.start_scan()
