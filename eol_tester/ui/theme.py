"""Colours, fonts and ttk styles shared by all screens."""

from __future__ import annotations

import tkinter as tk
from tkinter import font, ttk

BACKGROUND = "#eef1f4"
SURFACE = "#ffffff"
INK = "#1c2430"
MUTED = "#5c6773"
LINE = "#cfd6dd"
BRAND = "#c4161c"
BRAND_DARK = "#9c1015"

IDLE = "#4a90c4"
GOOD = "#1c8a3c"
BAD = "#c62828"
WARNING = "#b86a00"
OFF = "#8a949e"

STRIPE = "#f3f6fa"
BAND = "#fff7bf"


def setup(root: tk.Tk) -> None:
    root.configure(background=BACKGROUND)
    family = "Segoe UI" if "Segoe UI" in font.families(root) else None
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        named = font.nametofont(name, root)
        named.configure(size=11)
        if family:
            named.configure(family=family)
    base = font.nametofont("TkDefaultFont", root).actual("family")
    for name, size, weight in (
        ("EolSmall", 10, "normal"),
        ("EolBold", 11, "bold"),
        ("EolLarge", 15, "bold"),
        ("EolTitle", 20, "bold"),
        ("EolField", 13, "normal"),
        ("EolHero", 26, "bold"),
    ):
        # Created through Tk directly: a Font object would delete the font when collected.
        root.tk.call("font", "create", name, "-family", base, "-size", size, "-weight", weight)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BACKGROUND, foreground=INK, bordercolor=LINE, font="TkDefaultFont")
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("TLabelframe", background=BACKGROUND, bordercolor=LINE, relief="solid")
    style.configure("TLabelframe.Label", background=BACKGROUND, foreground=MUTED, font="EolBold")
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Bold.TLabel", font="EolBold")
    style.configure("Heading.TLabel", font="EolLarge")
    style.configure("Header.TFrame", background=SURFACE)
    style.configure("Header.TLabel", background=SURFACE, font="EolTitle")
    style.configure("Machine.TLabel", background=SURFACE, foreground=BRAND, font="EolTitle")
    style.configure("Footer.TLabel", foreground=MUTED, font="EolSmall")

    style.configure("TButton", padding=(12, 6), width=-6, background=SURFACE, bordercolor=LINE)
    style.map("TButton", background=[("disabled", BACKGROUND), ("active", "#e3e8ed")],
              foreground=[("disabled", "#a0a8b0")])  # fmt: skip
    style.configure("Primary.TButton", background=BRAND, foreground="#ffffff", bordercolor=BRAND)
    style.map(
        "Primary.TButton",
        background=[("disabled", "#d9b3b4"), ("active", BRAND_DARK)],
        foreground=[("disabled", "#ffffff")],
    )
    style.configure("Tile.TButton", padding=(18, 22), font="EolLarge")

    for field in ("TEntry", "TCombobox", "TSpinbox"):
        style.configure(field, fieldbackground=SURFACE, padding=5, bordercolor=LINE)
        style.map(field, fieldbackground=[("disabled", BACKGROUND), ("readonly", SURFACE)],
                  foreground=[("disabled", MUTED)])  # fmt: skip
    style.configure("Scan.TEntry", padding=8)
    for field in ("Login.TEntry", "Login.TCombobox"):
        style.configure(field, padding=9, arrowsize=24, arrowcolor=MUTED)
        style.map(field, bordercolor=[("focus", IDLE)], lightcolor=[("focus", IDLE)])
    style.configure("Login.TButton", padding=(14, 9))
    style.configure("Login.Primary.TButton", padding=(14, 11), font="EolBold")

    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, rowheight=26, bordercolor=LINE)
    style.map("Treeview", background=[("selected", "#d4e3f2")], foreground=[("selected", INK)])
    style.configure("Treeview.Heading", background="#dfe5eb", font="EolBold", padding=5, relief="flat")
    style.configure("Spec.Treeview", rowheight=28, font="EolBold")
    style.configure("TNotebook", background=BACKGROUND, bordercolor=LINE)
    style.configure("TNotebook.Tab", padding=(16, 7), background="#dfe5eb")
    style.map("TNotebook.Tab", background=[("selected", SURFACE)], font=[("selected", "EolBold")])
    for bar in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        style.configure(bar, background="#c3ccd5", troughcolor=BACKGROUND, bordercolor=LINE, arrowcolor=MUTED)
        style.map(bar, background=[("disabled", BACKGROUND), ("active", "#aab5c0")])
    # The list of a combobox is a classic widget and would follow the system's dark mode.
    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    style.configure("Horizontal.TProgressbar", background=GOOD, troughcolor="#dfe5eb", bordercolor=LINE)
