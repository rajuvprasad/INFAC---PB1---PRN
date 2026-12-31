"""The icons of the main menu. Each one is drawn on a square of 32 x 32."""

from __future__ import annotations

import tkinter as tk

from PIL import ImageDraw

from .shapes import SMOOTH, blank, register

SIZE = 32
THICK = 2.2


class _Pen:
    """Draws in the units of the square, in one colour."""

    def __init__(self, draw: ImageDraw.ImageDraw, colour: str):
        self._draw, self._colour = draw, colour
        self._width = round(THICK * SMOOTH)

    @staticmethod
    def _at(*numbers: float) -> list[float]:
        return [number * SMOOTH for number in numbers]

    def line(self, *points: float) -> None:
        points = self._at(*points)
        self._draw.line(points, fill=self._colour, width=self._width, joint="curve")
        half = self._width / 2
        for x, y in (points[:2], points[-2:]):  # round ends
            self._draw.ellipse((x - half, y - half, x + half, y + half), fill=self._colour)

    def shape(self, *points: float) -> None:
        """A closed outline."""
        self.line(*points, *points[:2])

    def box(self, x1: float, y1: float, x2: float, y2: float, radius: float = 2.5) -> None:
        self._draw.rounded_rectangle(
            self._at(x1, y1, x2, y2), radius * SMOOTH, outline=self._colour, width=self._width
        )

    def circle(self, x: float, y: float, radius: float) -> None:
        self._draw.ellipse(self._at(x - radius, y - radius, x + radius, y + radius), outline=self._colour, width=self._width)

    def dot(self, x: float, y: float, radius: float) -> None:
        self._draw.ellipse(self._at(x - radius, y - radius, x + radius, y + radius), fill=self._colour)

    def arc(self, x: float, y: float, radius: float, start: float, end: float) -> None:
        """Part of a circle, clockwise from `start` to `end` in degrees; 0 is on the right."""
        self._draw.arc(
            self._at(x - radius, y - radius, x + radius, y + radius), start, end, fill=self._colour, width=self._width
        )

    def fill(self, *points: float) -> None:
        self._draw.polygon(self._at(*points), fill=self._colour)


def _test(pen: _Pen) -> None:
    pen.circle(16, 16, 13)
    pen.fill(12.5, 9.5, 12.5, 22.5, 23, 16)


def _work_data(pen: _Pen) -> None:
    pen.line(4, 28, 28, 28)
    for x, top in ((7, 18), (13.7, 12), (20.4, 15), (27, 5)):
        pen.line(x - 0.5, 23.5, x - 0.5, top)


def _lot_labels(pen: _Pen) -> None:
    pen.shape(4, 5, 16, 5, 28, 17, 17, 28, 4, 16)
    pen.dot(10.5, 11, 2)


def _model_settings(pen: _Pen) -> None:
    for y, knob in ((7, 20), (16, 11), (25, 22)):
        pen.line(4, y, knob - 4, y)
        pen.line(knob + 4, y, 28, y)
        pen.circle(knob, y, 3.6)


def _vision_settings(pen: _Pen) -> None:
    pen.box(3, 9, 29, 27, 3)
    pen.line(10.5, 9, 12.5, 5, 19.5, 5, 21.5, 9)
    pen.circle(16, 17.5, 5.5)


def _port_settings(pen: _Pen) -> None:
    pen.line(11, 4, 11, 10)
    pen.line(21, 4, 21, 10)
    pen.shape(6.5, 11, 25.5, 11, 25.5, 15, 20.5, 21, 11.5, 21, 6.5, 15)
    pen.line(16, 21, 16, 28)


def _admin(pen: _Pen) -> None:
    pen.circle(16, 10, 5.5)
    pen.arc(16, 29, 11.5, 188, 352)
    pen.line(4.8, 27.5, 27.2, 27.5)


def _app_settings(pen: _Pen) -> None:
    pen.circle(16, 16, 9)
    pen.circle(16, 16, 3.4)
    for x, y in ((0, 1), (1, 0), (0.707, 0.707), (0.707, -0.707)):
        for side in (1, -1):
            pen.line(*(16 + side * reach * part for reach in (9.5, 12.8) for part in (x, y)))


def _manual(pen: _Pen) -> None:
    pen.shape(16, 8, 11, 5.5, 4, 5.5, 4, 25, 11, 25, 16, 27.5, 21, 25, 28, 25, 28, 5.5, 21, 5.5)
    pen.line(16, 8, 16, 27)


def _support(pen: _Pen) -> None:
    pen.arc(16, 16, 11, 180, 360)
    pen.box(3, 15, 9, 24, 2.5)
    pen.box(23, 15, 29, 24, 2.5)
    pen.line(26, 24, 25, 27.5, 18, 28.5)


def _exit(pen: _Pen) -> None:
    pen.line(18, 4.5, 6, 4.5, 6, 27.5, 18, 27.5)
    pen.line(13, 16, 28, 16)
    pen.line(22.5, 10.5, 28, 16, 22.5, 21.5)


_ICONS = {
    "test": _test, "work data": _work_data, "lot labels": _lot_labels, "model settings": _model_settings,
    "vision settings": _vision_settings, "port settings": _port_settings, "admin": _admin,
    "app settings": _app_settings, "user manual": _manual, "support": _support, "exit": _exit,
}  # fmt: skip


def icon(master: tk.Misc, name: str, colour: str, behind: str) -> str:
    """The name of the picture, for the option `image` of a label. It is drawn the first time."""
    picture = f"icon {name} {colour} {behind}"
    if picture not in master.tk.splitlist(master.tk.call("image", "names")):
        image, draw = blank(SIZE, SIZE)
        _ICONS[name](_Pen(draw, colour))
        register(master, picture, image, behind)
    return picture
