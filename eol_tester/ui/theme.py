"""Colours, fonts and ttk styles shared by all screens."""

from __future__ import annotations

import tkinter as tk
from tkinter import font, ttk

from . import shapes

BACKGROUND = "#eef1f4"
SURFACE = "#ffffff"
INK = "#1c2430"
MUTED = "#5c6773"
LINE = "#cfd6dd"
GRID = "#a9b4bf"  # between the cells of a table that is read from a distance
BRAND = "#c4161c"
BRAND_DARK = "#9c1015"
ACCENT = "#2b6a9b"  # what has the keyboard focus, and links

IDLE = "#4a90c4"
GOOD = "#1c8a3c"
BAD = "#c62828"
WARNING = "#b86a00"
GOOD_SOFT = "#e9f6ed"
BAD_SOFT = "#fdefef"
OFF = "#8a949e"

SELECTED = "#d4e3f2"
HEAD = "#e6ebf0"
STRIPE = "#f7f9fb"
BAND = "#fff7bf"

# The boxes for the codes and the button for the next part, as operators know them from EOL_TESTER.
YELLOW = "#ffff00"
AQUA = "#00ffff"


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
        ("EolTiny", 8, "bold"),
        ("EolSmall", 10, "normal"),
        ("EolBold", 11, "bold"),
        ("EolHead", 10, "bold"),
        ("EolCard", 12, "bold"),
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
    shapes.add_card(root, "Card.TFrame", fill=SURFACE, line=LINE, behind=BACKGROUND)
    style.configure("Body.TFrame", background=SURFACE)
    shapes.add_tile(root, "Tile.TFrame", fill=SURFACE, line=LINE, active=BRAND, focus=ACCENT, off_fill="#e9edf1",
                    off_line=LINE, behind=BACKGROUND)  # fmt: skip
    shapes.add_tile(root, "Main.Tile.TFrame", fill=BRAND, line=BRAND, active=INK, focus=INK, off_fill="#e9edf1",
                    off_line=LINE, behind=BACKGROUND)  # fmt: skip
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Bold.TLabel", font="EolBold")
    style.configure("Heading.TLabel", font="EolLarge")
    for name in ("TLabel", "Muted.TLabel", "Bold.TLabel", "Heading.TLabel"):
        style.configure(f"Card.{name}", background=SURFACE)
    style.configure("Card.Title.TLabel", background=SURFACE, font="EolCard")
    style.configure("Header.TFrame", background=SURFACE)
    style.configure("Header.TLabel", background=SURFACE, font="EolTitle")
    style.configure("Caption.TLabel", background=SURFACE, foreground=MUTED)
    style.configure("Machine.TLabel", background=SURFACE, foreground=BRAND, font="EolTitle")
    style.configure("Footer.TLabel", foreground=MUTED, font="EolSmall")

    # The background is only seen behind the round corners.
    style.configure("TButton", padding=(14, 7), width=-6, background=BACKGROUND)
    style.map("TButton", background=[("disabled", BACKGROUND), ("active", BACKGROUND)])
    shapes.add_button(
        root, "TButton", fill=SURFACE, text=INK, line="#bcc5ce", hover="#e6ebf0", pressed="#d5dce3",
        off_fill="#e9edf1", off_text="#98a2ac", off_line=LINE, focus=ACCENT, behind=BACKGROUND,
    )  # fmt: skip
    shapes.add_button(
        root, "Primary.TButton", fill=BRAND, text="#ffffff", line=BRAND, hover=BRAND_DARK, pressed="#7d0c10",
        off_fill="#dfb9bb", off_text="#ffffff", focus=INK, behind=BACKGROUND,
    )  # fmt: skip

    # The days of the calendar have no outline until the mouse is over them.
    style.configure("Day.TButton", padding=(2, 6), width=4)
    shapes.add_button(
        root, "Day.TButton", fill=SURFACE, text=INK, line=SURFACE, hover=SELECTED, pressed="#b9d2e9",
        off_fill=SURFACE, off_text="#b4bdc6", focus=ACCENT, behind=SURFACE,
    )  # fmt: skip
    shapes.add_button(
        root, "Chosen.Day.TButton", fill=ACCENT, text="#ffffff", line=ACCENT, hover="#22557c", pressed="#1a4262",
        off_fill=SURFACE, off_text="#b4bdc6", focus=INK, behind=SURFACE,
    )  # fmt: skip
    shapes.add_fields(
        root, fill=SURFACE, line="#bcc5ce", hover="#8f9ba7", focus=ACCENT, off_fill="#e9edf1", off_line=LINE,
        arrow=MUTED, off_arrow="#b4bdc6", behind=BACKGROUND,
    )  # fmt: skip
    for field in ("TEntry", "TCombobox"):
        style.configure(field, padding=(8, 6), background=BACKGROUND, selectbackground=SELECTED, selectforeground=INK)
        style.map(field, foreground=[("disabled", MUTED)], selectbackground=[("readonly", SURFACE)],
                  background=[("disabled", BACKGROUND)])  # fmt: skip
    style.configure("TSpinbox", fieldbackground=SURFACE, padding=5, bordercolor="#bcc5ce", arrowcolor=MUTED,
                    lightcolor=SURFACE, darkcolor=SURFACE, background=SURFACE)  # fmt: skip
    style.configure("Scan.TEntry", padding=(8, 7))
    for name, colour, line in (("Employee.TEntry", YELLOW, "#b3b300"), ("Alc.TEntry", AQUA, "#00a3a3")):
        shapes.add_code_box(root, name, fill=colour, line=line, focus=INK, behind=BACKGROUND)
        style.configure(name, padding=(8, 7))
        style.map(name, foreground=[("disabled", INK)])
    shapes.add_button(
        root, "Next.TButton", fill=YELLOW, text=INK, line="#b3b300", hover="#e6e600", pressed="#cccc00",
        off_fill="#fafac8", off_text="#808080", off_line="#d6d6a0", focus=INK, behind=BACKGROUND,
    )  # fmt: skip
    shapes.add_button(
        root, "Start.TButton", fill=GOOD, text="#ffffff", line="#0f5a27", hover="#17733a", pressed="#0f5a27",
        off_fill="#dfe7e2", off_text="#8d9a92", off_line="#c3cec7", focus=INK, behind=BACKGROUND,
    )  # fmt: skip
    style.configure("Start.TButton", padding=(14, 4), font="EolLarge", anchor="center")
    style.configure("Next.TButton", padding=(4, 7), font="EolCard", anchor="center")
    for field in ("Login.TEntry", "Login.TCombobox"):
        style.configure(field, padding=(10, 9))
    style.configure("Login.TButton", padding=(14, 9))
    style.configure("Login.Primary.TButton", padding=(14, 11), font="EolBold")

    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, rowheight=30, bordercolor=LINE,
                    lightcolor=SURFACE, darkcolor=SURFACE)  # fmt: skip
    style.map("Treeview", background=[("selected", SELECTED)], foreground=[("selected", INK)])
    style.configure("Treeview.Heading", background=HEAD, foreground=MUTED, font="EolHead", padding=(6, 7),
                    relief="flat", bordercolor=LINE, lightcolor=HEAD, darkcolor=HEAD)  # fmt: skip
    style.map("Treeview.Heading", background=[("active", HEAD)])
    style.configure("Compact.Treeview", rowheight=26)
    style.configure("Compact.Treeview.Heading", padding=(4, 5))
    shapes.add_row_lines(root, "Compact.Treeview", line=GRID)
    style.configure("Spec.Treeview", rowheight=28, bordercolor=GRID)
    style.configure("Spec.Treeview.Heading", padding=(4, 5), font="EolBold", foreground=INK)
    shapes.add_grid(root, "Spec.Treeview")
    style.configure("TNotebook", background=BACKGROUND, bordercolor=BACKGROUND, lightcolor=BACKGROUND,
                    darkcolor=BACKGROUND, tabmargins=0)  # fmt: skip
    shapes.add_check_box(root, fill=SURFACE, line="#8f9ba7", ticked=ACCENT, off_line="#c4ccd4", off_fill="#e9edf1")
    style.configure("Scan.TCheckbutton", background=BACKGROUND, font="EolHead", padding=0)
    style.map("Scan.TCheckbutton", background=[("active", BACKGROUND)], foreground=[("disabled", MUTED)])
    shapes.add_slider(root, groove="#c9d2da", knob=ACCENT, hover=INK, off="#b4bdc6")
    style.configure("Horizontal.Card.TScale", background=SURFACE)
    shapes.add_tabs(root, fill=BACKGROUND, hover="#e0e7ee", line=LINE, chosen=ACCENT)
    style.configure("TNotebook.Tab", padding=(18, 9), font="EolBold", foreground=MUTED, background=BACKGROUND)
    style.map("TNotebook.Tab", foreground=[("selected", ACCENT)], background=[("selected", BACKGROUND)],
              padding=[], expand=[])  # fmt: skip
    # Slim, without arrows, and not to be seen when there is nothing to scroll.
    for bar, sides in (("Vertical", "ns"), ("Horizontal", "ew")):
        thumb = (f"{bar}.Scrollbar.thumb", {"sticky": "nswe", "expand": True})
        style.layout(f"{bar}.TScrollbar", [(f"{bar}.Scrollbar.trough", {"sticky": sides, "children": [thumb]})])
        style.configure(f"{bar}.TScrollbar", troughcolor=BACKGROUND, background="#b9c3cd", bordercolor=BACKGROUND,
                        lightcolor="#b9c3cd", darkcolor="#b9c3cd", gripcount=0, arrowsize=12)  # fmt: skip
        style.map(f"{bar}.TScrollbar", **{
            part: [("disabled", BACKGROUND), ("active", "#93a0ad")] for part in ("background", "lightcolor", "darkcolor")
        })  # fmt: skip
    # The list of a combobox is a classic widget and would follow the system's dark mode.
    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", SELECTED)
    root.option_add("*TCombobox*Listbox.selectForeground", INK)
    root.option_add("*TCombobox*Listbox.font", "TkDefaultFont")
    style.configure("Horizontal.TProgressbar", background=GOOD, troughcolor="#dfe5eb", bordercolor=LINE)
