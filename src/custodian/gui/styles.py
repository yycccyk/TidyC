"""Color tokens, typography, and ttk styling for the TidyC UI."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

COLORS = {
    # Layout & surfaces
    "bg": "#F5F7FA",
    "sidebar": "#F0F4F8",
    "sidebar_border": "#E2E8F0",
    "sidebar_dark": "#E2E8F0",
    "sidebar_hover": "#E5ECF4",
    "sidebar_active": "#E6F7F0",
    "sidebar_active_fg": "#047857",
    "sidebar_text": "#334155",
    "sidebar_muted": "#64748B",
    "card": "#FFFFFF",
    "card_hover": "#F8FCFA",
    "card_soft": "#F8FAFC",
    "border": "#DCE3EC",
    "border_soft": "#E6ECF2",
    "shadow": "#E2E8F0",
    # Brand & accents
    "primary": "#10B981",
    "primary_hover": "#059669",
    "primary_soft": "#ECFDF5",
    "primary_dark": "#047857",
    "accent": "#10B981",
    # Text hierarchy
    "text": "#0F172A",
    "text_secondary": "#334155",
    "muted": "#64748B",
    # Semantic & status
    "orange": "#EA580C",
    "warn": "#D97706",
    "link": "#2563EB",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "row": "#F8FAFC",
    "row_alt": "#F1F5F9",
    "safe_bg": "#ECFDF5",
    "safe_fg": "#047857",
    "caution_bg": "#FFF7ED",
    "caution_fg": "#C2410C",
    "danger_bg": "#FEF2F2",
    "danger_fg": "#B91C1C",
    "admin_bg": "#EFF6FF",
    "admin_fg": "#1D4ED8",
    "track": "#E2E8F0",
}

FONTS = {
    "hero": ("Microsoft YaHei UI", 19, "bold"),
    "title": ("Microsoft YaHei UI", 16, "bold"),
    "h1": ("Microsoft YaHei UI", 14, "bold"),
    "h2": ("Microsoft YaHei UI", 12, "bold"),
    "body": ("Microsoft YaHei UI", 10),
    "body_bold": ("Microsoft YaHei UI", 10, "bold"),
    "small": ("Microsoft YaHei UI", 9),
    "small_bold": ("Microsoft YaHei UI", 9, "bold"),
    "tiny": ("Microsoft YaHei UI", 8),
    "btn": ("Microsoft YaHei UI", 10, "bold"),
    "card_name": ("Microsoft YaHei UI", 10, "bold"),
    "card_size": ("Microsoft YaHei UI", 11, "bold"),
    "mono": ("Consolas", 9),
}


def configure_ttk_styles(root: tk.Misc) -> ttk.Style:
    """Configure a cohesive light Fluent-like ttk theme."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Card.TFrame", background=COLORS["card"])

    # Subtle modern scrollbar
    style.configure(
        "Vertical.TScrollbar",
        background="#CBD5E1",
        troughcolor=COLORS["bg"],
        bordercolor=COLORS["bg"],
        darkcolor="#CBD5E1",
        lightcolor="#CBD5E1",
        arrowcolor=COLORS["muted"],
        relief="flat",
        gripcount=0,
        width=10,
    )
    style.map(
        "Vertical.TScrollbar",
        background=[("active", "#94A3B8"), ("pressed", "#64748B")],
    )

    style.configure(
        "TProgressbar",
        troughcolor=COLORS["track"],
        background=COLORS["primary"],
        bordercolor=COLORS["track"],
        lightcolor=COLORS["primary"],
        darkcolor=COLORS["primary"],
        thickness=10,
    )

    style.configure(
        "TEntry",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["border"],
        darkcolor=COLORS["border"],
        insertcolor=COLORS["text"],
        padding=(8, 5),
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", COLORS["primary"])],
        lightcolor=[("focus", COLORS["primary"])],
    )

    style.configure(
        "TSpinbox",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        arrowcolor=COLORS["muted"],
        padding=(6, 4),
    )

    style.configure(
        "Treeview",
        background=COLORS["card"],
        fieldbackground=COLORS["card"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border_soft"],
        rowheight=32,
        font=FONTS["small"],
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["row_alt"],
        foreground=COLORS["text_secondary"],
        bordercolor=COLORS["border_soft"],
        relief="flat",
        font=FONTS["small_bold"],
        padding=(10, 6),
    )
    style.map(
        "Treeview",
        background=[("selected", COLORS["primary_soft"])],
        foreground=[("selected", COLORS["text"])],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", COLORS["sidebar_hover"])],
    )

    return style
