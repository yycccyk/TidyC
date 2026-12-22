"""Resolve / generate item icons for cleanup cards."""

from __future__ import annotations

import os
import struct
import zlib
from functools import lru_cache
from pathlib import Path

ICON_STYLE: dict[str, tuple[str, str]] = {
    "edge": ("#0078D4", "Ed"),
    "ie": ("#1EBBEE", "e"),
    "office": ("#D83B01", "O"),
    "onedrive": ("#094AB2", "1D"),
    "vscode": ("#007ACC", "VS"),
    "wecom": ("#2F7DED", "企"),
    "doubao": ("#3B82F6", "豆"),
    "downloads": ("#6B7280", "DL"),
    "wechat": ("#07C160", "微"),
    "qq": ("#12B7F5", "QQ"),
    "temp": ("#F59E0B", "T"),
    "recycle": ("#10B981", "R"),
    "update": ("#6366F1", "U"),
    "windows": ("#0078D7", "W"),
    "dump": ("#EF4444", "!"),
    "log": ("#8B5CF6", "L"),
    "cache": ("#14B8A6", "C"),
    "dotnet": ("#512BD4", "N"),
    "thumb": ("#EC4899", "图"),
    "restore": ("#0EA5E9", "还"),
    "hibernate": ("#64748B", "Z"),
    "pagefile": ("#475569", "P"),
    "default": ("#2BB673", "C"),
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
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


_FONT = {
    "E": ["####", "#   ", "### ", "#   ", "####"],
    "O": [" ## ", "#  #", "#  #", "#  #", " ## "],
    "V": ["#  #", "#  #", "#  #", " # #", "  # "],
    "Q": [" ## ", "#  #", "#  #", " ###", "   #"],
    "T": ["###", " # ", " # ", " # ", " # "],
    "U": ["#  #", "#  #", "#  #", "#  #", " ## "],
    "W": ["# # #", "# # #", "#####", "## ##", "#   #"],
    "L": ["#   ", "#   ", "#   ", "#   ", "####"],
    "C": [" ## ", "#  ", "#  ", "#  ", " ## "],
    "P": ["### ", "#  #", "### ", "#   ", "#   "],
    "Z": ["####", "  # ", " #  ", "#   ", "####"],
    "D": ["### ", "#  #", "#  #", "#  #", "### "],
    "N": ["#  #", "## #", "# ##", "#  #", "#  #"],
    "I": ["###", " # ", " # ", " # ", "###"],
    "S": [" ###", "#   ", " ## ", "   #", "### "],
    "R": ["### ", "#  #", "### ", "# # ", "#  #"],
    "!": [" # ", " # ", " # ", "   ", " # "],
    "1": [" ##", "  #", "  #", "  #", " ###"],
    "2": ["### ", "   #", " ## ", "#   ", "####"],
}


def generate_badge_png(key: str, size: int = 72) -> bytes:
    bg, letter = ICON_STYLE.get(key, ICON_STYLE["default"])
    rgb = _hex_rgb(bg)
    pixels: list[list[tuple[int, int, int, int]]] = []
    radius = size * 0.2
    cx = cy = size / 2
    for y in range(size):
        row: list[tuple[int, int, int, int]] = []
        for x in range(size):
            dx = min(x, size - 1 - x)
            dy = min(y, size - 1 - y)
            if dx < radius and dy < radius:
                if (radius - dx) ** 2 + (radius - dy) ** 2 > radius**2 + 0.5:
                    row.append((0, 0, 0, 0))
                    continue
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / (size * 0.75)
            shade = _blend(rgb, (255, 255, 255), max(0.0, 0.22 - dist * 0.22))
            row.append((*shade, 255))
        pixels.append(row)

    # Stamp latin letters when available
    chars = [c for c in letter.upper() if c in _FONT][:2]
    if chars:
        glyphs = [_FONT[c] for c in chars]
        scale = max(2, size // (10 + 4 * len(chars)))
        total_w = sum(max(len(r) for r in g) for g in glyphs) * scale + (len(glyphs) - 1) * scale
        total_h = 5 * scale
        ox = (size - total_w) // 2
        oy = (size - total_h) // 2
        cursor = ox
        for g in glyphs:
            cols = max(len(r) for r in g)
            for gy, row in enumerate(g):
                for gx, ch in enumerate(row.ljust(cols)):
                    if ch != "#":
                        continue
                    for sy in range(scale):
                        for sx in range(scale):
                            x = cursor + gx * scale + sx
                            y = oy + gy * scale + sy
                            if 0 <= x < size and 0 <= y < size and pixels[y][x][3]:
                                pixels[y][x] = (255, 255, 255, 255)
            cursor += cols * scale + scale

    raw = b""
    for y in range(size):
        raw += b"\x00" + b"".join(bytes(p) for p in pixels[y])
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(raw, 9))
        + _png_chunk(b"IEND", b"")
    )


def _cache_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    path = base / "Custodian" / "icons"
    path.mkdir(parents=True, exist_ok=True)
    return path


@lru_cache(maxsize=128)
def icon_file_for(item_id: str, name: str = "", size: int = 72) -> str:
    key = icon_key_for_item(item_id, name)
    packaged = Path(__file__).resolve().parent / "assets" / "icons" / f"{key}.png"
    if packaged.exists():
        return str(packaged)
    out = _cache_dir() / f"{key}_{size}.png"
    if not out.exists() or out.stat().st_size < 32:
        out.write_bytes(generate_badge_png(key, size=size))
    return str(out)


def photo_image_for(master, item_id: str, name: str = "", size: int = 72):
    import tkinter as tk

    path = icon_file_for(item_id, name, size=size)
    return tk.PhotoImage(master=master, file=path)
