"""The application's colours by what they are used for here, and a few shared widgets."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import theme

APP_BG = theme.BACKGROUND
SURFACE = theme.SURFACE
SUBTLE = "#dfe5eb"
BORDER = theme.LINE
TEXT = theme.INK
TEXT_MUTED = theme.MUTED
TEXT_ON_DARK = TEXT_ON_ACCENT = "#ffffff"
HEADER = theme.INK

ACCENT = "#2b6a9b"
ACCENT_FILL = theme.IDLE
ACCENT_SOFT = "#d4e3f2"
SUCCESS, SUCCESS_SOFT = theme.GOOD, "#d9efdf"
DANGER, DANGER_SOFT = theme.BAD, "#f8d9d9"
WARNING, WARNING_SOFT = theme.WARNING, theme.BAND

FONT_FAMILY = "Segoe UI"

BUTTON_STYLES = {
    "primary": "Primary.TButton",
    "success": "Good.TButton",
    "danger": "Bad.TButton",
    "neutral": "TButton",
}


def setup(master: tk.Misc) -> None:
    """Styles only these screens use, on top of theme.setup()."""
    style = ttk.Style(master)
    style.configure("Good.TButton", background=theme.GOOD, foreground="#ffffff", bordercolor=theme.GOOD)
    style.map("Good.TButton", background=[("disabled", "#b5d6be"), ("active", "#156b2e")],
              foreground=[("disabled", "#ffffff")])  # fmt: skip
    style.configure("Bad.TButton", foreground=theme.BAD)
    style.configure("Horizontal.TScale", background=ACCENT_FILL, troughcolor=SUBTLE, bordercolor=BORDER)
    style.map("Horizontal.TScale", background=[("disabled", BORDER), ("active", ACCENT)])
    for name, background in (("Page.TCheckbutton", APP_BG), ("Card.TCheckbutton", SURFACE)):
        style.configure(name, background=background, indicatorbackground=SURFACE, indicatorsize=16)
        style.map(name, background=[("active", background)])


def readable_on(background: str) -> str:
    """Black or white, whichever can be read on this colour."""
    red, green, blue = (int(background[i : i + 2], 16) for i in (1, 3, 5))
    return TEXT if 0.299 * red + 0.587 * green + 0.114 * blue > 150 else TEXT_ON_DARK


def scrollable(parent: tk.Misc, bg: str = APP_BG) -> tk.Frame:
    """An area that scrolls up and down. Fill its `body`."""
    area = tk.Frame(parent, bg=bg)
    canvas = tk.Canvas(area, bg=bg, highlightthickness=0)
    area.body = tk.Frame(canvas, bg=bg)
    window = canvas.create_window((0, 0), window=area.body, anchor="nw")
    bar = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=bar.set)
    canvas.grid(row=0, column=0, sticky="nsew")
    bar.grid(row=0, column=1, sticky="ns")
    area.rowconfigure(0, weight=1)
    area.columnconfigure(0, weight=1)
    area.body.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))

    # The wheel is heard by the whole window, but only used while it is over this area.
    top = area.winfo_toplevel()

    def scroll(event: tk.Event) -> None:
        if str(event.widget).startswith(f"{area}.") and canvas.yview() != (0.0, 1.0):
            canvas.yview_scroll(-1 * (event.delta // 120), "units")

    binding = top.bind("<MouseWheel>", scroll, add="+")

    def forget(event: tk.Event) -> None:
        if event.widget is area:
            try:
                top.unbind("<MouseWheel>", binding)
            except tk.TclError:  # the window itself is being closed
                pass

    area.bind("<Destroy>", forget)
    return area
