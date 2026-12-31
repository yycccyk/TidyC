"""Resolve and generate crisp 2x-supersampled vector PNG icons."""

from __future__ import annotations

import math
import os
import struct
import zlib
from functools import lru_cache
from pathlib import Path

ICON_STYLE: dict[str, tuple[str, str]] = {
    "edge": ("#0284C7", "Ed"),
    "ie": ("#0EA5E9", "e"),
    "office": ("#EA580C", "O"),
    "onedrive": ("#0369A1", "1D"),
    "vscode": ("#007ACC", "VS"),
    "wecom": ("#2563EB", "企"),
    "doubao": ("#4F46E5", "豆"),
    "downloads": ("#475569", "DL"),
    "wechat": ("#07C160", "微"),
    "qq": ("#0EA5E9", "QQ"),
    "temp": ("#D97706", "T"),
    "recycle": ("#10B981", "R"),
    "update": ("#6366F1", "U"),
    "windows": ("#0078D4", "W"),
    "dump": ("#EF4444", "!"),
    "log": ("#8B5CF6", "L"),
    "cache": ("#0D9488", "C"),
    "dotnet": ("#7C3AED", "N"),
    "thumb": ("#EC4899", "图"),
    "restore": ("#0284C7", "还"),
    "hibernate": ("#475569", "Z"),
    "pagefile": ("#334155", "P"),
    "default": ("#10B981", "C"),
}


def icon_key_for_item(item_id: str, name: str = "") -> str:
    text = f"{item_id} {name}".lower()
    rules = [
        ("edge", "edge"),
        ("ie", "ie"),
        ("office", "office"),
        ("onedrive", "onedrive"),
        ("vscode", "vscode"),
        ("wecom", "wecom"),
        ("wxwork", "wecom"),
        ("doubao", "doubao"),
        ("download", "downloads"),
        ("wechat", "wechat"),
        ("微信", "wechat"),
        ("qq", "qq"),
        ("tim", "qq"),
        ("temp", "temp"),
        ("临时", "temp"),
        ("recycle", "recycle"),
        ("回收", "recycle"),
        ("update", "update"),
        ("更新", "update"),
        ("补丁", "update"),
        ("windows.old", "windows"),
        ("还原", "restore"),
        ("restore", "restore"),
        ("hibernate", "hibernate"),
        ("休眠", "hibernate"),
        ("pagefile", "pagefile"),
        ("虚拟内存", "pagefile"),
        ("dump", "dump"),
        ("转储", "dump"),
        ("log", "log"),
        ("日志", "log"),
        ("cache", "cache"),
        ("缓存", "cache"),
        ("dotnet", "dotnet"),
        (".net", "dotnet"),
        ("thumb", "thumb"),
        ("缩略", "thumb"),
        ("诊断", "windows"),
        ("安全中心", "windows"),
        ("安装包", "windows"),
        ("其他", "windows"),
    ]
    for needle, key in rules:
        if needle in text:
            return key
    return "default"


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def _hex_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _blend(
    c1: tuple[int, int, int], c2: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


class _Canvas2D:
    """Lightweight pure-Python RGBA surface rendered at 2x resolution."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.buf = bytearray(size * size * 4)

    def blend_px(self, x: int, y: int, rgba: tuple[int, int, int, int]) -> None:
        if x < 0 or y < 0 or x >= self.size or y >= self.size:
            return
        sa = rgba[3] / 255.0
        if sa <= 0.0:
            return
        idx = (y * self.size + x) * 4
        da = self.buf[idx + 3] / 255.0
        out_a = sa + da * (1.0 - sa)
        if out_a <= 1e-6:
            return
        for c in range(3):
            val = (rgba[c] * sa + self.buf[idx + c] * da * (1.0 - sa)) / out_a
            self.buf[idx + c] = int(max(0, min(255, round(val))))
        self.buf[idx + 3] = int(max(0, min(255, round(out_a * 255))))

    def fill_squircle_gradient(self, rgb: tuple[int, int, int]) -> None:
        s = self.size
        radius = s * 0.24
        light = _blend(rgb, (255, 255, 255), 0.16)
        dark = _blend(rgb, (15, 23, 42), 0.14)
        for y in range(s):
            dy = min(y, s - 1 - y)
            for x in range(s):
                dx = min(x, s - 1 - x)
                alpha = 1.0
                if dx < radius and dy < radius:
                    dist = math.hypot(radius - dx, radius - dy)
                    if dist > radius + 0.7:
                        continue
                    if dist > radius - 0.7:
                        alpha = max(0.0, min(1.0, (radius + 0.7 - dist) / 1.4))
                t = (x + y) / (2.0 * max(1, s - 1))
                col = _blend(light, dark, t)
                idx = (y * s + x) * 4
                self.buf[idx] = col[0]
                self.buf[idx + 1] = col[1]
                self.buf[idx + 2] = col[2]
                self.buf[idx + 3] = int(alpha * 255)

    def _paint_sdf(
        self,
        xmin: int,
        ymin: int,
        xmax: int,
        ymax: int,
        dist_fn,
        color: tuple[int, int, int],
        alpha: float = 1.0,
    ) -> None:
        for y in range(max(0, ymin), min(self.size, ymax + 1)):
            for x in range(max(0, xmin), min(self.size, xmax + 1)):
                d = dist_fn(x + 0.5, y + 0.5)
                if d <= 0.75:
                    cov = max(0.0, min(1.0, 0.75 - d)) * alpha
                    if cov > 0:
                        self.blend_px(x, y, (*color, int(cov * 255)))

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: float = 1.0,
    ) -> None:
        s = self.size
        self._paint_sdf(
            int(cx * s - r * s - 2),
            int(cy * s - r * s - 2),
            int(cx * s + r * s + 2),
            int(cy * s + r * s + 2),
            lambda x, y: math.hypot(x - cx * s, y - cy * s) - r * s,
            color,
            alpha,
        )

    def ring(
        self,
        cx: float,
        cy: float,
        r: float,
        thickness: float,
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: float = 1.0,
    ) -> None:
        s = self.size
        hw = thickness * s * 0.5
        pad = r * s + hw + 2
        self._paint_sdf(
            int(cx * s - pad),
            int(cy * s - pad),
            int(cx * s + pad),
            int(cy * s + pad),
            lambda x, y: abs(math.hypot(x - cx * s, y - cy * s) - r * s) - hw,
            color,
            alpha,
        )

    def round_box(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        r: float,
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: float = 1.0,
    ) -> None:
        s = self.size
        cx = (x0 + x1) * 0.5 * s
        cy = (y0 + y1) * 0.5 * s
        bx = (x1 - x0) * 0.5 * s - r * s
        by = (y1 - y0) * 0.5 * s - r * s
        rad = r * s

        def sdf(x: float, y: float) -> float:
            qx = abs(x - cx) - bx
            qy = abs(y - cy) - by
            return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - rad

        self._paint_sdf(
            int(x0 * s - 2),
            int(y0 * s - 2),
            int(x1 * s + 2),
            int(y1 * s + 2),
            sdf,
            color,
            alpha,
        )

    def line(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        thickness: float,
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: float = 1.0,
    ) -> None:
        s = self.size
        ax, ay = x0 * s, y0 * s
        bx, by = x1 * s, y1 * s
        hw = thickness * s * 0.5
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy or 1.0

        def sdf(x: float, y: float) -> float:
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / denom))
            px = ax + t * dx
            py = ay + t * dy
            return math.hypot(x - px, y - py) - hw

        self._paint_sdf(
            int(min(ax, bx) - hw - 2),
            int(min(ay, by) - hw - 2),
            int(max(ax, bx) + hw + 2),
            int(max(ay, by) + hw + 2),
            sdf,
            color,
            alpha,
        )

    def triangle(
        self,
        p0: tuple[float, float],
        p1: tuple[float, float],
        p2: tuple[float, float],
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: float = 1.0,
    ) -> None:
        s = self.size
        ax, ay = p0[0] * s, p0[1] * s
        bx, by = p1[0] * s, p1[1] * s
        cx, cy = p2[0] * s, p2[1] * s

        def _sign(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
            return (px - x2) * (y1 - y2) - (x1 - x2) * (py - y2)

        def _seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy or 1.0)))
            return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

        def sdf(x: float, y: float) -> float:
            d1 = _sign(x, y, ax, ay, bx, by)
            d2 = _sign(x, y, bx, by, cx, cy)
            d3 = _sign(x, y, cx, cy, ax, ay)
            has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
            has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
            edge = min(_seg(x, y, ax, ay, bx, by), _seg(x, y, bx, by, cx, cy), _seg(x, y, cx, cy, ax, ay))
            return edge if (has_neg and has_pos) else -edge

        self._paint_sdf(
            int(min(ax, bx, cx) - 2),
            int(min(ay, by, cy) - 2),
            int(max(ax, bx, cx) + 2),
            int(max(ay, by, cy) + 2),
            sdf,
            color,
            alpha,
        )

    def downsample_2x(self) -> tuple[int, bytes]:
        out_size = self.size // 2
        s = self.size
        raw = bytearray()
        for y in range(out_size):
            raw.append(0)
            y0, y1 = y * 2, y * 2 + 1
            for x in range(out_size):
                x0, x1 = x * 2, x * 2 + 1
                idxs = (
                    (y0 * s + x0) * 4,
                    (y0 * s + x1) * 4,
                    (y1 * s + x0) * 4,
                    (y1 * s + x1) * 4,
                )
                r = g = b = a = 0
                for idx in idxs:
                    r += self.buf[idx]
                    g += self.buf[idx + 1]
                    b += self.buf[idx + 2]
                    a += self.buf[idx + 3]
                raw.extend((r >> 2, g >> 2, b >> 2, a >> 2))
        return out_size, bytes(raw)


def _draw_symbol(cv: _Canvas2D, key: str, bg_rgb: tuple[int, int, int]) -> None:
    w = (255, 255, 255)
    if key == "wechat":
        cv.circle(0.42, 0.44, 0.19, w, 0.95)
        cv.triangle((0.29, 0.56), (0.37, 0.58), (0.28, 0.68), w, 0.95)
        cv.circle(0.62, 0.58, 0.15, w, 0.85)
        cv.triangle((0.66, 0.69), (0.73, 0.66), (0.76, 0.76), w, 0.85)
        cv.circle(0.36, 0.42, 0.028, bg_rgb)
        cv.circle(0.48, 0.42, 0.028, bg_rgb)
    elif key == "qq":
        cv.round_box(0.24, 0.28, 0.76, 0.68, 0.18, w, 0.95)
        cv.triangle((0.36, 0.66), (0.48, 0.66), (0.34, 0.79), w, 0.95)
        cv.circle(0.38, 0.48, 0.04, bg_rgb)
        cv.circle(0.50, 0.48, 0.04, bg_rgb)
        cv.circle(0.62, 0.48, 0.04, bg_rgb)
    elif key == "wecom":
        cv.round_box(0.38, 0.23, 0.62, 0.34, 0.04, w, 0.88)
        cv.round_box(0.24, 0.32, 0.76, 0.72, 0.08, w, 0.96)
        cv.line(0.26, 0.48, 0.74, 0.48, 0.045, bg_rgb, 0.85)
        cv.round_box(0.45, 0.45, 0.55, 0.53, 0.02, w)
    elif key == "doubao":
        cv.triangle((0.50, 0.20), (0.58, 0.50), (0.42, 0.50), w, 0.96)
        cv.triangle((0.50, 0.80), (0.58, 0.50), (0.42, 0.50), w, 0.96)
        cv.triangle((0.20, 0.50), (0.50, 0.42), (0.50, 0.58), w, 0.96)
        cv.triangle((0.80, 0.50), (0.50, 0.42), (0.50, 0.58), w, 0.96)
    elif key in {"edge", "ie"}:
        cv.ring(0.50, 0.50, 0.25, 0.065, w)
        cv.line(0.26, 0.50, 0.74, 0.50, 0.055, w, 0.9)
        cv.line(0.50, 0.26, 0.50, 0.74, 0.055, w, 0.9)
        cv.ring(0.50, 0.50, 0.12, 0.045, w, 0.7)
    elif key == "office":
        cv.round_box(0.29, 0.22, 0.71, 0.78, 0.07, w, 0.95)
        cv.line(0.38, 0.40, 0.62, 0.40, 0.055, bg_rgb)
        cv.line(0.38, 0.52, 0.62, 0.52, 0.055, bg_rgb)
        cv.line(0.38, 0.64, 0.54, 0.64, 0.055, bg_rgb)
    elif key == "onedrive":
        cv.circle(0.38, 0.55, 0.14, w, 0.96)
        cv.circle(0.52, 0.44, 0.16, w, 0.96)
        cv.circle(0.65, 0.56, 0.12, w, 0.96)
        cv.round_box(0.34, 0.53, 0.68, 0.69, 0.06, w, 0.96)
    elif key == "vscode":
        cv.line(0.41, 0.34, 0.25, 0.50, 0.065, w)
        cv.line(0.25, 0.50, 0.41, 0.66, 0.065, w)
        cv.line(0.59, 0.34, 0.75, 0.50, 0.065, w)
        cv.line(0.75, 0.50, 0.59, 0.66, 0.065, w)
        cv.line(0.54, 0.30, 0.46, 0.70, 0.055, w, 0.88)
    elif key == "downloads":
        cv.line(0.50, 0.24, 0.50, 0.58, 0.075, w)
        cv.line(0.35, 0.45, 0.50, 0.60, 0.075, w)
        cv.line(0.65, 0.45, 0.50, 0.60, 0.075, w)
        cv.line(0.28, 0.72, 0.72, 0.72, 0.07, w)
    elif key == "temp":
        cv.ring(0.50, 0.50, 0.25, 0.065, w)
        cv.line(0.50, 0.50, 0.50, 0.35, 0.06, w)
        cv.line(0.50, 0.50, 0.62, 0.56, 0.06, w)
    elif key == "recycle":
        cv.round_box(0.32, 0.35, 0.68, 0.75, 0.05, w, 0.95)
        cv.line(0.27, 0.31, 0.73, 0.31, 0.06, w)
        cv.line(0.43, 0.24, 0.57, 0.24, 0.055, w)
        cv.line(0.42, 0.45, 0.42, 0.66, 0.045, bg_rgb)
        cv.line(0.50, 0.45, 0.50, 0.66, 0.045, bg_rgb)
        cv.line(0.58, 0.45, 0.58, 0.66, 0.045, bg_rgb)
    elif key == "update":
        cv.ring(0.50, 0.50, 0.22, 0.065, w)
        cv.triangle((0.68, 0.34), (0.76, 0.50), (0.58, 0.48), w)
        cv.triangle((0.32, 0.66), (0.24, 0.50), (0.42, 0.52), w)
    elif key == "windows":
        cv.round_box(0.26, 0.26, 0.47, 0.47, 0.03, w, 0.95)
        cv.round_box(0.53, 0.26, 0.74, 0.47, 0.03, w, 0.95)
        cv.round_box(0.26, 0.53, 0.47, 0.74, 0.03, w, 0.95)
        cv.round_box(0.53, 0.53, 0.74, 0.74, 0.03, w, 0.95)
    elif key == "dump":
        cv.triangle((0.50, 0.22), (0.22, 0.74), (0.78, 0.74), w, 0.95)
        cv.line(0.50, 0.40, 0.50, 0.56, 0.065, bg_rgb)
        cv.circle(0.50, 0.65, 0.038, bg_rgb)
    elif key == "log":
        cv.round_box(0.28, 0.23, 0.72, 0.77, 0.06, w, 0.95)
        cv.line(0.37, 0.38, 0.63, 0.38, 0.05, bg_rgb)
        cv.line(0.37, 0.50, 0.63, 0.50, 0.05, bg_rgb)
        cv.line(0.37, 0.62, 0.55, 0.62, 0.05, bg_rgb)
    elif key == "cache":
        cv.round_box(0.27, 0.27, 0.73, 0.40, 0.04, w, 0.95)
        cv.round_box(0.27, 0.45, 0.73, 0.57, 0.04, w, 0.88)
        cv.round_box(0.27, 0.62, 0.73, 0.74, 0.04, w, 0.80)
    elif key == "dotnet":
        cv.ring(0.50, 0.50, 0.20, 0.08, w)
        cv.circle(0.50, 0.50, 0.07, w)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            cv.circle(0.50 + 0.27 * math.cos(rad), 0.50 + 0.27 * math.sin(rad), 0.042, w)
    elif key == "thumb":
        cv.round_box(0.24, 0.28, 0.76, 0.72, 0.07, w, 0.95)
        cv.circle(0.38, 0.42, 0.055, bg_rgb)
        cv.triangle((0.30, 0.66), (0.48, 0.48), (0.64, 0.66), bg_rgb)
        cv.triangle((0.46, 0.66), (0.60, 0.52), (0.70, 0.66), bg_rgb)
    elif key == "restore":
        cv.round_box(0.30, 0.24, 0.70, 0.58, 0.08, w, 0.95)
        cv.triangle((0.30, 0.52), (0.70, 0.52), (0.50, 0.78), w, 0.95)
        cv.line(0.39, 0.50, 0.47, 0.58, 0.06, bg_rgb)
        cv.line(0.47, 0.58, 0.62, 0.42, 0.06, bg_rgb)
    elif key == "hibernate":
        cv.circle(0.48, 0.50, 0.24, w, 0.96)
        cv.circle(0.59, 0.43, 0.19, bg_rgb, 1.0)
    elif key == "pagefile":
        cv.round_box(0.25, 0.30, 0.75, 0.44, 0.04, w, 0.95)
        cv.round_box(0.25, 0.56, 0.75, 0.70, 0.04, w, 0.95)
        cv.circle(0.35, 0.37, 0.03, bg_rgb)
        cv.circle(0.35, 0.63, 0.03, bg_rgb)
    else:
        # Shield + checkmark (default & app badge)
        cv.round_box(0.29, 0.23, 0.71, 0.57, 0.08, w, 0.96)
        cv.triangle((0.29, 0.51), (0.71, 0.51), (0.50, 0.79), w, 0.96)
        cv.line(0.39, 0.49, 0.47, 0.57, 0.065, bg_rgb)
        cv.line(0.47, 0.57, 0.62, 0.40, 0.065, bg_rgb)


def _encode_png(size: int, raw: bytes) -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(raw, 9))
        + _png_chunk(b"IEND", b"")
    )


def generate_badge_png(key: str, size: int = 48) -> bytes:
    bg_hex, _ = ICON_STYLE.get(key, ICON_STYLE["default"])
    rgb = _hex_rgb(bg_hex)
    cv = _Canvas2D(size * 2)
    cv.fill_squircle_gradient(rgb)
    _draw_symbol(cv, key, rgb)
    out_size, raw = cv.downsample_2x()
    return _encode_png(out_size, raw)


def generate_app_icon_png(size: int = 64) -> bytes:
    return generate_badge_png("default", size=size)


def _cache_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    path = base / "Custodian" / "icons" / "v2"
    path.mkdir(parents=True, exist_ok=True)
    return path


@lru_cache(maxsize=128)
def icon_file_for(item_id: str, name: str = "", size: int = 48) -> str:
    key = icon_key_for_item(item_id, name)
    packaged = Path(__file__).resolve().parent / "assets" / "icons" / f"{key}.png"
    if packaged.exists():
        return str(packaged)
    out = _cache_dir() / f"{key}_{size}.png"
    if not out.exists() or out.stat().st_size < 32:
        out.write_bytes(generate_badge_png(key, size=size))
    return str(out)


def photo_image_for(master, item_id: str, name: str = "", size: int = 48):
    import tkinter as tk

    path = icon_file_for(item_id, name, size=size)
    return tk.PhotoImage(master=master, file=path)


def app_icon_photo(master, size: int = 48):
    import tkinter as tk

    out = _cache_dir() / f"_app_{size}.png"
    if not out.exists() or out.stat().st_size < 32:
        out.write_bytes(generate_app_icon_png(size=size))
    return tk.PhotoImage(master=master, file=str(out))
