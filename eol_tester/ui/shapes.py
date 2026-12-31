"""Rounded boxes, drawn once, from which ttk builds buttons, fields and cards of any size."""

from __future__ import annotations

import io
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw

SMOOTH = 4  # times larger while drawing, for smooth corners


def blank(width: int, height: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A transparent picture to draw on, SMOOTH times larger than it is going to be."""
    image = Image.new("RGBA", (width * SMOOTH, height * SMOOTH), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def register(root: tk.Misc, name: str, image: Image.Image) -> str:
    """Hand over a picture made with blank(), at its real size, and return its name."""
    data = io.BytesIO()
    image.resize((image.width // SMOOTH, image.height // SMOOTH), Image.LANCZOS).save(data, "PNG")
    # Created through Tk directly: a PhotoImage object would delete the picture when collected.
    root.tk.call("image", "create", "photo", name, "-data", data.getvalue())
    return name


def box(
    root: tk.Misc, name: str, fill: str, line: str | None = None, *, width: int = 1, radius: int = 5, size: int = 24
) -> str:
    """A rounded box with an outline of the given width."""
    image, draw = blank(size, size)
    end = size * SMOOTH - 1
    draw.rounded_rectangle((0, 0, end, end), radius * SMOOTH, fill=line or fill)
    if line:
        edge = width * SMOOTH
        draw.rounded_rectangle((edge, edge, end - edge, end - edge), (radius - width) * SMOOTH, fill=fill)
    return register(root, name, image)


def add_button(
    root: tk.Misc, style_name: str, *, fill: str, text: str, line: str, hover: str, pressed: str,
    off_fill: str, off_text: str, focus: str, off_line: str | None = None,
) -> None:  # fmt: skip
    """A button style. The keyboard focus is shown as a thicker outline."""
    style = ttk.Style(root)
    element = f"{style_name}.box"
    style.element_create(
        element,
        "image",
        box(root, element, fill, line),
        ("disabled", box(root, f"{element}.off", off_fill, off_line)),
        ("pressed", box(root, f"{element}.pressed", pressed, line)),
        ("focus", "active", box(root, f"{element}.focus-hover", hover, focus, width=2)),
        ("focus", box(root, f"{element}.focus", fill, focus, width=2)),
        ("active", box(root, f"{element}.hover", hover, line)),
        border=7,
        padding=0,
        sticky="nswe",
    )
    label = ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})
    style.layout(style_name, [(element, {"sticky": "nswe", "children": [label]})])
    style.configure(style_name, foreground=text)
    style.map(style_name, foreground=[("disabled", off_text)])
