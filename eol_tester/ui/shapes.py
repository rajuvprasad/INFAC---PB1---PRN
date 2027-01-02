"""Rounded boxes, drawn once, from which ttk builds buttons, fields and cards of any size."""

from __future__ import annotations

import io
import tkinter as tk
from functools import partial
from tkinter import ttk

from PIL import Image, ImageDraw

SMOOTH = 4  # times larger while drawing, for smooth corners
NO_MINIMUM = {"width": 14, "height": 14}  # else nothing could be smaller than its picture


def blank(width: int, height: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """A transparent picture to draw on, SMOOTH times larger than it is going to be."""
    image = Image.new("RGBA", (width * SMOOTH, height * SMOOTH), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def register(root: tk.Misc, name: str, image: Image.Image, behind: str | None = None, widen: int = 0) -> str:
    """Hand over a picture made with blank(), at its real size, and return its name.

    `behind` fills what is transparent. Tk draws such a picture several times faster.
    `widen` repeats the column in the middle that many times.
    """
    image = image.resize((image.width // SMOOTH, image.height // SMOOTH), Image.LANCZOS)
    if behind:
        full = Image.new("RGBA", image.size, behind)
        full.alpha_composite(image)
        image = full.convert("RGB")
    if widen:
        middle, height = image.width // 2, image.height
        wide = Image.new(image.mode, (image.width + widen, height))
        wide.paste(image.crop((0, 0, middle, height)), (0, 0))
        wide.paste(image.crop((middle, 0, middle + 1, height)).resize((widen, height)), (middle, 0))
        wide.paste(image.crop((middle, 0, image.width, height)), (middle + widen, 0))
        image = wide
    return _photo(root, name, image)


def _photo(root: tk.Misc, name: str, image: Image.Image) -> str:
    data = io.BytesIO()
    image.save(data, "PNG")
    # Created through Tk directly: a PhotoImage object would delete the picture when collected.
    root.tk.call("image", "create", "photo", name, "-data", data.getvalue())
    return name


def add_row_lines(root: tk.Misc, style_name: str, line: str) -> None:
    """A line below every row of a table, and none between its columns."""
    style, element = ttk.Style(root), f"{style_name}.line"
    # As high as the line and without transparency: ttk repeats it over the row, which takes time.
    style.element_create(element, "image", _photo(root, element, Image.new("RGB", (400, 1), line)), sticky="we")
    row = ("Treeitem.row", {"sticky": "nswe"})
    style.layout(f"{style_name}.Row", [row, (element, {"side": "bottom", "sticky": "we"})])


def add_grid(root: tk.Misc, style_name: str) -> None:
    """Lets the rows and the headings of a table show the lines that draw_grid() makes for them.

    They are drawn together with the text. Lines on top of a table would flicker when it changes.
    """
    style, element = ttk.Style(root), f"{style_name}.lines"
    _photo(root, element, Image.new("RGBA", (1, 1)))
    _photo(root, f"{element}.heading", Image.new("RGBA", (1, 1)))
    style.element_create(element, "image", element, sticky="nswe")
    whole = {"sticky": "nswe"}
    style.layout(f"{style_name}.Row", [("Treeitem.row", whole), (element, whole)])
    text = ("Treeheading.padding", {"sticky": "nswe", "children": [("Treeheading.text", {"sticky": "we"})]})
    style.layout(
        f"{style_name}.Heading",
        [("Treeheading.cell", whole), ("Treeheading.image", {"side": "right", "sticky": "ns"}), text],
    )


def draw_grid(root: tk.Misc, style_name: str, widths: list[int], row_height: int, heading: int, line: str) -> str:
    """The lines of one row: above it, and between its columns. Returns the picture of the line beside
    a heading."""
    row = Image.new("RGBA", (sum(widths), row_height), (0, 0, 0, 0))
    draw, right = ImageDraw.Draw(row), 0
    draw.line((0, 0, row.width, 0), fill=line)
    for width in widths[:-1]:
        right += width
        draw.line((right - 1, 0, right - 1, row_height), fill=line)
    _photo(root, f"{style_name}.lines", row)
    return _photo(root, f"{style_name}.lines.heading", Image.new("RGB", (1, heading), line))


def _box(
    root: tk.Misc, name: str, fill: str, line: str | None = None, *, behind: str, width: int = 1, radius: int = 5,
    size: tuple[int, int] = (20, 34), widen: int = 220,
) -> str:  # fmt: skip
    """A rounded box with an outline of the given width, and the colour that is behind its corners.

    ttk repeats the middle of the picture in larger boxes. About the size of a button or a field
    there is little to repeat, which keeps the screens fast.
    """
    image, draw = blank(*size)
    right, bottom = image.width - 1, image.height - 1
    draw.rounded_rectangle((0, 0, right, bottom), radius * SMOOTH, fill=line or fill)
    if line:
        edge = width * SMOOTH
        draw.rounded_rectangle((edge, edge, right - edge, bottom - edge), (radius - width) * SMOOTH, fill=fill)
    return register(root, name, image, behind, widen)


def add_button(
    root: tk.Misc, style_name: str, *, fill: str, text: str, line: str, hover: str, pressed: str,
    off_fill: str, off_text: str, focus: str, behind: str, off_line: str | None = None,
) -> None:  # fmt: skip
    """A button style. The keyboard focus is shown as a thicker outline."""
    style = ttk.Style(root)
    element = f"{style_name}.box"
    box = partial(_box, behind=behind)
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
        **NO_MINIMUM,
        sticky="nswe",
    )
    label = ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})
    style.layout(style_name, [(element, {"sticky": "nswe", "children": [label]})])
    style.configure(style_name, foreground=text)
    style.map(style_name, foreground=[("disabled", off_text)])


def add_fields(
    root: tk.Misc, *, fill: str, line: str, hover: str, focus: str, off_fill: str, off_line: str,
    arrow: str, off_arrow: str, behind: str,
) -> None:  # fmt: skip
    """The boxes of entries and comboboxes. What has the keyboard gets a coloured outline."""
    style = ttk.Style(root)
    box = partial(_box, behind=behind)
    style.element_create(
        "Field.box",
        "image",
        box(root, "Field.box", fill, line),
        ("disabled", box(root, "Field.box.off", off_fill, off_line)),
        ("focus", box(root, "Field.box.focus", fill, focus, width=2)),
        ("active", box(root, "Field.box.hover", fill, hover)),
        border=7,
        padding=1,
        **NO_MINIMUM,
        sticky="nswe",
    )
    style.element_create(
        "Field.arrow",
        "image",
        _arrow(root, "Field.arrow", arrow, fill),
        ("disabled", _arrow(root, "Field.arrow.off", off_arrow, off_fill)),
        sticky="",
    )
    text = [("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]
    style.layout("TEntry", [("Field.box", {"sticky": "nswe", "children": text})])
    choice = [
        ("Field.arrow", {"side": "right", "sticky": "ns"}),
        ("Combobox.padding", {"sticky": "nswe", "children": [("Combobox.textarea", {"sticky": "nswe"})]}),
    ]
    style.layout("TCombobox", [("Field.box", {"sticky": "nswe", "children": choice})])


def add_code_box(root: tk.Misc, style_name: str, *, fill: str, line: str, focus: str, behind: str) -> None:
    """An entry in a colour of its own, which it keeps while it is locked."""
    style = ttk.Style(root)
    element = f"{style_name}.box"
    style.element_create(
        element,
        "image",
        _box(root, element, fill, line, behind=behind),
        ("focus", "!disabled", _box(root, f"{element}.focus", fill, focus, behind=behind, width=2)),
        border=7,
        padding=1,
        **NO_MINIMUM,
        sticky="nswe",
    )
    text = [("Entry.padding", {"sticky": "nswe", "children": [("Entry.textarea", {"sticky": "nswe"})]})]
    style.layout(style_name, [(element, {"sticky": "nswe", "children": text})])


def add_card(root: tk.Misc, style_name: str, *, fill: str, line: str, behind: str) -> None:
    """A frame that is a rounded panel."""
    style = ttk.Style(root)
    element = f"{style_name}.box"
    picture = _box(root, element, fill, line, behind=behind, radius=7, size=(24, 160), widen=376)
    style.element_create(element, "image", picture, border=9, padding=0, **NO_MINIMUM, sticky="nswe")
    style.layout(style_name, [(element, {"sticky": "nswe"})])


def add_tile(
    root: tk.Misc, style_name: str, *, fill: str, line: str, active: str, focus: str, off_fill: str, off_line: str,
    behind: str,
) -> None:  # fmt: skip
    """A panel that can be clicked: its outline shows the mouse and the keyboard focus."""
    style = ttk.Style(root)
    element = f"{style_name}.box"
    box = partial(_box, behind=behind, radius=7, size=(24, 120), widen=200)
    style.element_create(
        element,
        "image",
        box(root, element, fill, line),
        ("disabled", box(root, f"{element}.off", off_fill, off_line)),
        ("active", box(root, f"{element}.active", fill, active, width=2)),
        ("focus", box(root, f"{element}.focus", fill, focus, width=2)),
        border=9,
        padding=0,
        **NO_MINIMUM,
        sticky="nswe",
    )
    style.layout(style_name, [(element, {"sticky": "nswe"})])


def add_check_box(root: tk.Misc, *, fill: str, line: str, ticked: str, off_line: str, off_fill: str) -> None:
    """A square that is filled and gets a tick when it is on."""

    def square(name: str, fill: str, line: str, tick: str | None = None) -> str:
        image, draw = blank(25, 18)  # the rest is the distance to the text
        end = 18 * SMOOTH - 1
        draw.rounded_rectangle((0, 0, end, end), 4 * SMOOTH, fill=line)
        edge = round(1.5 * SMOOTH)
        draw.rounded_rectangle((edge, edge, end - edge, end - edge), 2.5 * SMOOTH, fill=fill)
        if tick:
            points = [(x * SMOOTH, y * SMOOTH) for x, y in ((4.5, 9), (7.7, 12.3), (13.5, 5.7))]
            draw.line(points, fill=tick, width=2 * SMOOTH, joint="curve")
        return register(root, name, image)

    style = ttk.Style(root)
    style.element_create(
        "Tick.box",
        "image",
        square("Tick.box", fill, line),
        ("disabled", "selected", square("Tick.box.off-on", off_line, off_line, fill)),
        ("disabled", square("Tick.box.off", off_fill, off_line)),
        ("selected", square("Tick.box.on", ticked, ticked, fill)),
        ("active", square("Tick.box.hover", fill, ticked)),
        sticky="",
    )
    label = ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [("Checkbutton.label", {"sticky": "nswe"})]})
    parts = [("Tick.box", {"side": "left", "sticky": ""}), label]
    style.layout("TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": parts})])


def add_slider(root: tk.Misc, *, groove: str, knob: str, hover: str, off: str) -> None:
    """A thin line with a round knob. ttk moves the knob by its name, which has to end in "slider"."""

    def line(name: str, colour: str) -> str:
        image, draw = blank(20, 20)
        draw.rounded_rectangle((0, 8 * SMOOTH, image.width - 1, 12 * SMOOTH - 1), 2 * SMOOTH, fill=colour)
        return register(root, name, image)

    def round_knob(name: str, colour: str) -> str:
        image, draw = blank(18, 18)
        draw.ellipse((0, 0, image.width - 1, image.height - 1), fill=colour)
        inner = 5.5 * SMOOTH
        draw.ellipse((inner, inner, image.width - 1 - inner, image.height - 1 - inner), fill="#ffffff")
        return register(root, name, image)

    style = ttk.Style(root)
    style.element_create("Line.Scale.trough", "image", line("Line.Scale.trough", groove), border=(4, 0), padding=0, sticky="ew")
    style.element_create(
        "Line.Scale.slider",
        "image",
        round_knob("Line.Scale.slider", knob),
        ("disabled", round_knob("Line.Scale.slider.off", off)),
        ("active", round_knob("Line.Scale.slider.hover", hover)),
        sticky="",
    )
    slider = ("Line.Scale.slider", {"side": "left", "sticky": ""})
    for name in ("Horizontal.TScale", "Horizontal.Card.TScale"):
        style.layout(name, [("Line.Scale.trough", {"sticky": "nswe", "children": [slider]})])


def add_tabs(root: tk.Misc, *, fill: str, hover: str, line: str, chosen: str) -> None:
    """Flat tabs. The open one is underlined."""

    def tab(name: str, colour: str, line: str, width: int) -> str:
        image, draw = blank(20, 36)
        draw.rectangle((0, 0, image.width, image.height), fill=colour)
        draw.rectangle((0, image.height - width * SMOOTH, image.width, image.height), fill=line)
        return register(root, name, image, fill, 100)

    style = ttk.Style(root)
    style.element_create(
        "Flat.tab",
        "image",
        tab("Flat.tab", fill, line, 1),
        ("selected", tab("Flat.tab.selected", fill, chosen, 3)),
        ("active", tab("Flat.tab.hover", hover, line, 1)),
        border=4,
        padding=0,
        **NO_MINIMUM,
        sticky="nswe",
    )
    label = ("Notebook.padding", {"sticky": "nswe", "children": [("Notebook.label", {"sticky": ""})]})
    style.layout("TNotebook.Tab", [("Flat.tab", {"sticky": "nswe", "children": [label]})])


def _arrow(root: tk.Misc, name: str, colour: str, behind: str) -> str:
    """A small arrow that points down, with room around it."""
    image, draw = blank(28, 16)
    points = [(x * SMOOTH, y * SMOOTH) for x, y in ((9, 6), (13.5, 10.5), (18, 6))]
    draw.line(points, fill=colour, width=round(1.8 * SMOOTH), joint="curve")
    return register(root, name, image, behind)
