"""Smoke tests for generated icons and the tkinter GUI shell."""

from __future__ import annotations

import struct
import tkinter as tk
import zlib
from types import SimpleNamespace

from custodian.engine.models import CleanCategory, CleanItem, RiskLevel, ScanResult
from custodian.gui import scroll as scroll_util
from custodian.gui.detail_dialog import DetailDialog
from custodian.gui.icons import generate_app_icon_png, generate_badge_png
from custodian.gui.main_window import MainWindow


def _decode_png_ihdr_and_idat(data: bytes) -> tuple[int, int, bytes]:
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    pos = 8
    w = h = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        tag = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        if tag == b"IHDR":
            w, h = struct.unpack(">II", payload[:8])
        elif tag == b"IDAT":
            idat.extend(payload)
        pos += 12 + length
    raw = zlib.decompress(bytes(idat))
    return w, h, raw


def test_generated_icons_are_valid_and_non_blank() -> None:
    keys = ["wechat", "wecom", "doubao", "edge", "windows", "thumb", "restore", "default"]
    for key in keys:
        png = generate_badge_png(key, size=48)
        w, h, raw = _decode_png_ihdr_and_idat(png)
        assert (w, h) == (48, 48)
        # Check center region has opaque, non-uniform pixels (symbol drawn over background)
        row_stride = 1 + w * 4
        center_colors = set()
        for y in range(14, 34):
            for x in range(14, 34):
                off = y * row_stride + 1 + x * 4
                r, g, b, a = raw[off : off + 4]
                assert a == 255
                center_colors.add((r, g, b))
        assert len(center_colors) > 3, f"Icon {key} appears blank"

    app_png = generate_app_icon_png(48)
    w, h, _ = _decode_png_ihdr_and_idat(app_png)
    assert (w, h) == (48, 48)


def test_main_window_pages_filters_and_detail_smoke() -> None:
    app = MainWindow()
    app.withdraw()
    try:
        assert "TidyC" in app.title()
        for page_key in ("cdrive", "duplicates", "large_files", "privacy", "ignored"):
            app.show_page(page_key)
            app.update_idletasks()

        app.show_page("cdrive")
        sample = ScanResult(
            categories=[
                CleanCategory(
                    id="section.apps",
                    name="常用软件",
                    description="测试分组",
                    items=[
                        CleanItem(
                            id="apps.edge",
                            name="Edge 浏览器",
                            description="浏览器缓存",
                            size_bytes=2048 * 1024,
                            paths=[],
                            selected=True,
                            risk=RiskLevel.SAFE,
                        ),
                        CleanItem(
                            id="windows.old",
                            name="旧版系统文件",
                            description="Windows.old",
                            size_bytes=0,
                            paths=[],
                            selected=False,
                            risk=RiskLevel.DANGEROUS,
                            requires_admin=True,
                        ),
                    ],
                )
            ],
            elapsed_seconds=0.1,
        )
        cdrive = app._cdrive_page
        cdrive._on_scan_done(sample)
        assert "apps.edge" in cdrive._card_widgets
        assert "windows.old" in cdrive._card_widgets

        # Card height must strictly exceed its content bottom (no vertical clipping)
        app.update_idletasks()
        card = cdrive._card_widgets["apps.edge"]
        assert card._card_h > card.content_bottom

        # RoundedButton must auto-widen when text grows (e.g. "清理 (485.3MB)")
        cdrive.clean_btn.configure(text="清理 (485.3MB)")
        measured_w = cdrive.clean_btn._tk_font.measure("清理 (485.3MB)")
        assert cdrive.clean_btn._btn_w > measured_w

        # Scroll coalescing smoke test (simulate pointer over canvas via monkeypatch)
        orig_pointer_over = scroll_util.pointer_over
        scroll_util.pointer_over = lambda _w: True
        try:
            scroll_util.scroll_canvas(cdrive.canvas, SimpleNamespace(delta=-120))
            scroll_util.scroll_canvas(cdrive.canvas, SimpleNamespace(delta=-120))
            assert scroll_util.is_scrolling()
            app.update()
        finally:
            scroll_util.pointer_over = orig_pointer_over

        # Toggle zero-byte filter
        cdrive.only_non_zero_var.set(True)
        cdrive._apply_filters()
        assert "apps.edge" in cdrive._card_widgets
        assert "windows.old" not in cdrive._card_widgets

        # Search filter
        cdrive.only_non_zero_var.set(False)
        cdrive.search_var.set("Edge")
        cdrive._apply_filters()
        assert "apps.edge" in cdrive._card_widgets
        assert "windows.old" not in cdrive._card_widgets

        # Detail dialog open + close
        dlg = DetailDialog(app, sample.categories[0].items[0])
        dlg.withdraw()
        dlg.update_idletasks()
        dlg._close()
        app.update_idletasks()
    finally:
        try:
            app.destroy()
        except tk.TclError:
            pass
