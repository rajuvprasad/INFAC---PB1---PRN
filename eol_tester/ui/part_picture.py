"""The part photo with the fixture's sensor labels, or the camera checks, on top."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import font
from typing import Callable

from PIL import Image

from ..domain import SensorLabel
from . import theme
from .camera_view import COLOURS
from .widgets import photo

# Label positions are stored in the coordinates of the C# screens, where the
# picture was 1047 x 352 pixels and started at (7, 58).
ORIGIN_X, ORIGIN_Y = 7, 58
WIDTH, HEIGHT = 1047, 352

ON_COLOUR = "#1d4ed8"
OFF_COLOUR = "#d9480f"


def default_position(index: int) -> tuple[int, int]:
    """Where a label sits until it is dragged: in two rows at the top of the picture."""
    return ORIGIN_X + 10 + (index % 8) * 128, ORIGIN_Y + 10 + (index // 8) * 40


class PartPicture(tk.Canvas):
    def __init__(self, parent: tk.Misc, on_move: Callable[[str, int, int], None] | None = None):
        super().__init__(
            parent, background=theme.SURFACE, highlightthickness=1,
            highlightbackground=theme.LINE, width=520, height=180,
        )  # fmt: skip
        self._image: Image.Image | None = None
        self._photo: tk.PhotoImage | None = None
        self._note = ""
        self._labels: dict[str, tuple[SensorLabel, str, str]] = {}
        self._on_move = on_move
        self._dragging: str | None = None
        self.bind("<Configure>", lambda _: self.redraw())
        if on_move:
            self.bind("<Button-1>", self._grab)
            self.bind("<B1-Motion>", self._drag)
            self.bind("<ButtonRelease-1>", lambda _: setattr(self, "_dragging", None))

    def set_image(self, path: str) -> None:
        self._image, self._note = None, ""
        if path:
            try:
                with Image.open(path) as image:
                    self._image = image.convert("RGB")
            except OSError:
                self._note = f"Picture not found: {path}"
        self.redraw()

    def set_note(self, text: str) -> None:
        """What to say while there is no picture."""
        self._image, self._note = None, text
        self.redraw()

    def set_labels(self, labels: list[SensorLabel], states: dict[str, bool] | None = None) -> None:
        """Show labels in use; states maps a label id to its sensor being on."""
        states = states or {}
        self._labels = {}
        for label in labels:
            if label.is_used:
                on = states.get(label.label_id, False)
                text = label.on_text if on else (label.off_text or label.on_text)
                self._labels[label.label_id] = (label, text, ON_COLOUR if on else OFF_COLOUR)
        self._draw_labels()

    def set_checks(self, checks: list[tuple[str, str, str]]) -> None:
        """Show camera checks where the sensor labels would be: camera, check and what was found,
        which is empty until the cable is judged. Each camera has its own column."""
        self._labels = {}
        for column, camera in enumerate(dict.fromkeys(camera for camera, _, _ in checks)):
            own = [(check, found) for name, check, found in checks if name == camera]
            for row, (check, found) in enumerate(own):
                label = SensorLabel(f"{camera} {check}", x=ORIGIN_X + 10 + column * 740, y=ORIGIN_Y + 10 + row * 60)
                colour = COLOURS.get(found, theme.WARNING) if found else theme.MUTED
                self._labels[label.label_id] = (label, f"{label.label_id} {found}".strip(), colour)
        self._draw_labels()

    # ----- drawing -----

    def _scale(self) -> tuple[float, float, float]:
        width, height = self.winfo_width(), self.winfo_height()
        scale = min(width / WIDTH, height / HEIGHT)
        return scale, (width - WIDTH * scale) / 2, (height - HEIGHT * scale) / 2

    def redraw(self) -> None:
        self.delete("all")
        if self.winfo_width() < 50:
            return
        scale, left, top = self._scale()
        middle = left + WIDTH * scale / 2, top + HEIGHT * scale / 2
        if self._image:
            fit = min(1, WIDTH / self._image.width, HEIGHT / self._image.height) * scale
            size = max(1, round(self._image.width * fit)), max(1, round(self._image.height * fit))
            self._photo = photo(self, self._image.resize(size))
            self.create_image(*middle, image=self._photo)
        elif self._note:
            self.create_text(*middle, text=self._note, fill=theme.MUTED, width=self.winfo_width() - 40)
        self._draw_labels()

    def _draw_labels(self) -> None:
        self.delete("label")
        if self.winfo_width() < 50:
            return
        scale, left, top = self._scale()
        family = font.nametofont("TkDefaultFont", self).actual("family")
        for label, text, colour in self._labels.values():
            size, bold = _font_of(label.font)
            tag = f"id:{label.label_id}"
            item = self.create_text(
                left + (label.x - ORIGIN_X) * scale,
                top + (label.y - ORIGIN_Y) * scale,
                text=text, anchor="nw", fill=colour, tags=("label", tag),
                font=(family, max(8, round(size * max(scale, 0.7))), "bold" if bold else "normal"),
            )  # fmt: skip
            if self._on_move is None:  # not while placing labels: keep them all readable
                self.move(item, min(0, self.winfo_width() - 6 - self.bbox(item)[2]), 0)
            x1, y1, x2, y2 = self.bbox(item)
            box = self.create_rectangle(x1 - 4, y1 - 2, x2 + 4, y2 + 2, fill="#ffffff", outline=colour, tags=("label", tag))
            self.tag_lower(box, item)

    # ----- dragging -----

    def _grab(self, event: tk.Event) -> None:
        for item in reversed(self.find_overlapping(event.x, event.y, event.x, event.y)):
            for tag in self.gettags(item):
                if tag.startswith("id:"):
                    self._dragging = tag[3:]
                    scale, left, top = self._scale()
                    label = self._labels[self._dragging][0]
                    self._offset = (
                        event.x - (left + (label.x - ORIGIN_X) * scale),
                        event.y - (top + (label.y - ORIGIN_Y) * scale),
                    )
                    return

    def _drag(self, event: tk.Event) -> None:
        if not self._dragging:
            return
        scale, left, top = self._scale()
        x = round((event.x - self._offset[0] - left) / scale)
        y = round((event.y - self._offset[1] - top) / scale)
        label = self._labels[self._dragging][0]
        label.x = ORIGIN_X + min(max(x, 0), WIDTH - 40)
        label.y = ORIGIN_Y + min(max(y, 0), HEIGHT - 24)
        self._draw_labels()
        self._on_move(self._dragging, label.x, label.y)


def _font_of(description: str) -> tuple[float, bool]:
    """Size and weight from a .NET font such as 'Cambria, 14.25pt, style=Bold'."""
    size = re.search(r"([\d.]+)pt", description)
    return (float(size.group(1)) if size else 12.0), ("Bold" in description or not description)
