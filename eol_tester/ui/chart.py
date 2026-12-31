"""A live line chart on a Tk canvas."""

from __future__ import annotations

import math
import tkinter as tk
from collections import deque

from . import theme

# Colour-blind-safe order, checked against the white surface.
SERIES_COLOURS = ("#1f6fc9", "#d9571f", "#00886b", "#a86a00")
SURFACE = theme.SURFACE
GRID = "#e6ebf0"
INK = theme.INK
MUTED = theme.MUTED

LEFT, RIGHT, TOP = 46, 14, 28
FONT = "EolSmall"


class LineChart(tk.Canvas):
    """Shows the last `capacity` cables. A series keeps its colour when others are hidden."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        unit: str,
        series: tuple[str, ...],
        *,
        limits: tuple[float, float] | None = None,
        capacity: int = 1000,
        height: int = 150,
    ):
        super().__init__(
            parent, background=SURFACE, highlightthickness=1, highlightbackground=theme.LINE, height=height
        )
        self._title = title
        self._unit = unit
        self._colours = dict(zip(series, SERIES_COLOURS))
        self._visible = list(series)
        self._limits = limits
        self._allowed: dict[str, tuple[float, float]] = {}  # the lowest and highest good value of a series
        self._points: deque[dict[str, float]] = deque(maxlen=capacity)
        self._first_number = 1
        self.bind("<Configure>", lambda _: self.redraw())
        self.bind("<Motion>", self._hover)
        self.bind("<Leave>", lambda _: self.delete("hover"))

    def show_series(self, names: list[str], allowed: dict[str, tuple[float, float]] | None = None) -> None:
        """`allowed` holds the lowest and the highest good value of a series."""
        self._visible = [name for name in self._colours if name in names]
        self._allowed = allowed or {}
        self.redraw()

    @property
    def _shared_limits(self) -> tuple[float, float] | None:
        """The limits, if all series have the same. Several pairs would only be confusing."""
        pairs = {self._allowed.get(name) for name in self._visible}
        return pairs.pop() if len(pairs) == 1 else None

    def load(self, points: list[dict[str, float]]) -> None:
        self._points.clear()
        self._points.extend(points)
        self._first_number = 1
        self.redraw()

    def add(self, point: dict[str, float]) -> None:
        if len(self._points) == self._points.maxlen:
            self._first_number += 1
        self._points.append(point)
        self.redraw()

    # ----- drawing -----

    def _value(self, point: dict[str, float], name: str) -> float | None:
        value = point.get(name)
        return None if value is None or math.isnan(value) else value

    def _scale(self) -> tuple[float, float, float]:
        """Lowest and highest value of the axis, and the distance between its lines."""
        values = [
            value
            for point in self._points
            for name in self._visible
            if (value := self._value(point, name)) is not None
        ]
        low, high = self._limits or (0.0, 1.0)
        values += self._shared_limits or ()
        low, high = min([low, *values]), max([high, *values])
        lines = min(max((self.winfo_height() - TOP - self._bottom) // 20, 1), 4)
        step = _nice_step((high - low) / lines)
        return math.floor(low / step) * step, math.ceil(high / step) * step, step

    @property
    def _bottom(self) -> int:
        """The space under the lines. A low chart, beside an alert, goes without the cable numbers."""
        return 20 if self.winfo_height() >= 80 else 8

    def _x(self, index: int) -> float:
        width = self.winfo_width() - LEFT - RIGHT
        return LEFT + width * index / max(len(self._points) - 1, 1)

    def _y(self, value: float) -> float:
        low, high = self._span
        height = self.winfo_height() - TOP - self._bottom
        return TOP + height * (high - value) / (high - low)

    def redraw(self) -> None:
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 120 or height < 50:
            return
        low, high, step = self._scale()
        self._span = low, high

        only = f" {self._visible[0]}" if len(self._visible) == 1 else ""
        self.create_text(
            LEFT, 13, text=f"{self._title}{only} ({self._unit})", anchor="w", fill=INK, font="EolBold"
        )
        if not only:
            self._draw_legend(width)
        decimals = next(d for d in range(9) if math.isclose(round(step, d), step))
        for n in range(round((high - low) / step) + 1):
            value = low + n * step
            y = self._y(value)
            self.create_line(LEFT, y, width - RIGHT, y, fill=GRID)
            self.create_text(LEFT - 6, y, text=f"{value:.{decimals}f}", anchor="e", fill=MUTED, font=FONT)

        for value in self._shared_limits or ():
            y = self._y(value)
            self.create_line(LEFT, y, width - RIGHT, y, fill=theme.BAD, dash=(5, 4))

        if not self._points:
            self.create_text(width / 2, height / 2, text="No cables tested yet", fill=MUTED, font=FONT)
            return
        last = self._first_number + len(self._points) - 1
        if self._bottom >= 20:
            self.create_text(LEFT, height - 9, text=self._first_number, anchor="w", fill=MUTED, font=FONT)
            if last > self._first_number:
                self.create_text(width - RIGHT, height - 9, text=last, anchor="e", fill=MUTED, font=FONT)

        for name in self._visible:
            self._draw_series(name)

    def _draw_legend(self, width: int) -> None:
        x = width - RIGHT
        for name in reversed(self._visible):
            label = self.create_text(x, 13, text=name, anchor="e", fill=INK, font=FONT)
            x = self.bbox(label)[0] - 5
            self.create_line(x - 14, 13, x, 13, fill=self._colours[name], width=3)
            x -= 28

    def _draw_series(self, name: str) -> None:
        run: list[float] = []

        def finish() -> None:
            if len(run) >= 4:
                self.create_line(*run, fill=self._colours[name], width=2, joinstyle="round")
            elif run:
                self._dot(*run, name)

        for index, point in enumerate(self._points):
            value = self._value(point, name)
            if value is None:  # an unreadable value leaves a gap
                finish()
                run = []
            else:
                run += [self._x(index), self._y(value)]
        finish()

    def _dot(self, x: float, y: float, name: str, tag: str = "") -> None:
        self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=self._colours[name], outline=SURFACE, width=2, tags=tag)

    # ----- hover -----

    def _hover(self, event: tk.Event) -> None:
        self.delete("hover")
        if not self._points or not LEFT - 8 <= event.x <= self.winfo_width() - RIGHT + 8:
            return
        plot = self.winfo_width() - LEFT - RIGHT
        index = round((event.x - LEFT) / plot * max(len(self._points) - 1, 1))
        index = min(max(index, 0), len(self._points) - 1)
        x = self._x(index)
        self.create_line(x, TOP, x, self.winfo_height() - self._bottom, fill=MUTED, tags="hover")
        lines = [f"Cable {self._first_number + index}"]
        for name in self._visible:
            value = self._value(self._points[index], name)
            lines.append(f"{name}  {'–' if value is None else f'{value:.2f}'}")
            if value is not None:
                self._dot(x, self._y(value), name, "hover")
        right = x < self.winfo_width() * 0.75
        text = self.create_text(
            x + (12 if right else -12), 8, text="\n".join(lines),
            anchor="nw" if right else "ne", fill=INK, font=FONT, tags="hover",
        )  # fmt: skip
        left, top, end, bottom = self.bbox(text)
        box = self.create_rectangle(left - 6, top - 4, end + 6, bottom + 4, fill=SURFACE, outline=theme.LINE, tags="hover")
        self.tag_lower(box, text)


def _nice_step(rough: float) -> float:
    power = 10 ** math.floor(math.log10(rough))
    return next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= rough * 0.999)
