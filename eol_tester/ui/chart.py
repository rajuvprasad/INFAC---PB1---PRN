"""The charts of the test screen, on black as in the EOL_TESTER application."""

from __future__ import annotations

import math
import tkinter as tk
from collections import deque
from datetime import datetime

SERIES_COLOURS = ("#418cf0", "#fcb441", "#e0400a", "#056492")
SURFACE = "#000000"
GRID = "#3c3c3c"
AXIS = "#dcdcdc"
INK = "#ffffff"
BOX, BOX_INK = "#ffffff", "#000000"  # the legend, and the values under the mouse
BAR = "#006400"

LEFT, RIGHT, TOP = 46, 84, 22  # the space around the lines; the legend is on the right
FONT, TITLE_FONT = "EolTiny", "EolHead"
DASH = (6, 2, 2, 2, 2, 2)
BANDS = 5  # between the lowest and the highest line


class Chart(tk.Canvas):
    """The title, the lines and the axes. A subclass draws its data between them."""

    def __init__(self, parent: tk.Misc, title: str, *, height: int = 90):
        super().__init__(parent, background=SURFACE, highlightthickness=0, height=height)
        self._title = title
        self._span = (0.0, 1.0)
        self.bind("<Configure>", lambda _: self.redraw())

    def _scale(self) -> tuple[float, float]:
        """The lowest and highest value of the axis."""
        raise NotImplementedError

    def _draw(self) -> None:
        raise NotImplementedError

    @property
    def _bottom(self) -> int:
        """The space under the lines. A low chart, beside an alert, goes without its numbers there."""
        return 20 if self.winfo_height() >= 70 else 6

    @property
    def _right(self) -> int:
        return self.winfo_width() - RIGHT

    @property
    def _base(self) -> int:
        return self.winfo_height() - self._bottom

    def _y(self, value: float) -> float:
        low, high = self._span
        return self._base - (value - low) / (high - low) * (self._base - TOP)

    def redraw(self) -> None:
        self.delete("all")
        if self._right - LEFT < 60 or self._base - TOP < 12:
            return
        low, high = self._span = self._scale()
        self.create_text((LEFT + self._right) / 2, TOP / 2 + 1, text=self._title, fill=INK, font=TITLE_FONT)
        step = (high - low) / BANDS
        decimals = next((d for d in range(9) if math.isclose(round(step, d), step)), 9)
        gap = (self._base - TOP) / BANDS
        every = next((n for n in (1, 2) if n * gap >= 13), BANDS)  # so that the numbers do not touch
        for n in range(BANDS + 1):
            y = self._y(low + n * step)
            self.create_line(LEFT, y, self._right, y, fill=GRID, dash=DASH)
            if n % every == 0:
                number = round(low + n * step, decimals) + 0.0  # never "-0"
                self.create_text(LEFT - 6, y, text=f"{number:,.{decimals}f}", anchor="e", fill=INK, font=FONT)
        self._draw()
        self.create_line(LEFT, TOP, LEFT, self._base, self._right, self._base, fill=AXIS)

    def _number_below(self, x: float, text: object) -> None:
        if self._bottom >= 20:
            self.create_text(x, self._base + 10, text=text, fill=INK, font=FONT)

    def _box(self, lines: int) -> tuple[int, int]:
        """The white box on the right, for this many lines. Returns where the first one is."""
        left, top = self._right + 10, TOP + 2
        self.create_rectangle(left, top, self.winfo_width() - 8, top + 6 + 14 * lines, fill=BOX, outline=AXIS)
        return left + 6, top + 10


class LineChart(Chart):
    """Shows the last `capacity` cables. A series keeps its colour when others are hidden."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        series: tuple[str, ...],
        *,
        empty: tuple[float, float],  # the axis while there are no values
        capacity: int = 1000,
        height: int = 90,
    ):
        super().__init__(parent, title, height=height)
        self._colours = dict(zip(series, SERIES_COLOURS))
        self._visible = list(series)
        self._empty = empty
        self._points: deque[dict[str, float]] = deque(maxlen=capacity)
        self._first_number = 1
        self.bind("<Motion>", self._hover)
        self.bind("<Leave>", lambda _: self.delete("hover"))

    def show_series(self, names: list[str]) -> None:
        self._visible = [name for name in self._colours if name in names]
        self.redraw()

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

    def _scale(self) -> tuple[float, float]:
        """Just around the values, with round numbers at the lines."""
        found = (self._value(point, name) for point in self._points for name in self._visible)
        values = [value for value in found if value is not None]
        if not values:
            return self._empty
        low, high = min(values), max(values)
        room = (high - low) * 0.1 or abs(low) * 0.1 or 1.0
        low, high = low - room, high + room
        step = _nice_step((high - low) / BANDS)
        while (begin := math.floor(low / step) * step) + BANDS * step < high:
            step = _nice_step(step * 1.01)
        return begin, begin + BANDS * step

    def _x(self, index: int) -> float:
        return LEFT + (self._right - LEFT) * index / max(len(self._points) - 1, 1)

    def _draw(self) -> None:
        # A line at whole cable numbers, at most about eight. An empty chart shows 1 to 8.
        steps = max(len(self._points) - 1, 1) if self._points else 7
        for index in range(0, steps + 1, math.ceil(steps / 8)):
            if index and index >= len(self._points) > 0:  # only one cable so far
                break
            x = LEFT + (self._right - LEFT) * index / steps
            self.create_line(x, TOP, x, self._base, fill=GRID, dash=DASH)
            self._number_below(x, self._first_number + index)
        for name in self._visible:
            self._draw_series(name)
        if self._visible:
            x, y = self._box(len(self._visible))
            for name in self._visible:
                self.create_line(x, y, x + 16, y, fill=self._colours[name], width=3)
                self.create_text(x + 23, y, text=name, anchor="w", fill=BOX_INK, font=FONT)
                y += 14

    def _draw_series(self, name: str) -> None:
        run: list[tuple[float, float]] = []

        def finish() -> None:
            if len(run) > 1:
                self.create_line(
                    *_curve(run), fill=self._colours[name], width=2, smooth="raw", splinesteps=8, capstyle="round"
                )
            elif run:
                self._dot(*run[0], name)

        for index, point in enumerate(self._points):
            value = self._value(point, name)
            if value is None:  # an unreadable value leaves a gap
                finish()
                run = []
            else:
                run.append((self._x(index), self._y(value)))
        finish()

    def _dot(self, x: float, y: float, name: str, tag: str = "") -> None:
        self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=self._colours[name], outline=INK, tags=tag)

    # ----- hover -----

    def _hover(self, event: tk.Event) -> None:
        self.delete("hover")
        if not self._points or not LEFT - 8 <= event.x <= self._right + 8:
            return
        index = round((event.x - LEFT) / (self._right - LEFT) * max(len(self._points) - 1, 1))
        index = min(max(index, 0), len(self._points) - 1)
        x = self._x(index)
        self.create_line(x, TOP, x, self._base, fill=AXIS, tags="hover")
        lines = [f"Cable {self._first_number + index}"]
        for name in self._visible:
            value = self._value(self._points[index], name)
            lines.append(f"{name}  {'–' if value is None else f'{value:.2f}'}")
            if value is not None:
                self._dot(x, self._y(value), name, "hover")
        right = x < self.winfo_width() * 0.75
        text = self.create_text(
            x + (12 if right else -12), 6, text="\n".join(lines),
            anchor="nw" if right else "ne", fill=BOX_INK, font=FONT, tags="hover",
        )  # fmt: skip
        left, top, end, bottom = self.bbox(text)
        box = self.create_rectangle(left - 6, top - 3, end + 6, bottom + 3, fill=BOX, outline=AXIS, tags="hover")
        self.tag_lower(box, text)


class HourChart(Chart):
    """The good cables of today, a bar for each hour. The hour that is not over has an outline."""

    CHECK_MS = 20_000  # how often to look whether the next hour has begun

    def __init__(self, parent: tk.Misc, title: str, *, height: int = 90):
        super().__init__(parent, title, height=height)
        self._counts: dict[int, int] = {}
        self._hour = datetime.now().hour
        self._timer = self.after(self.CHECK_MS, self._follow_the_clock)
        self.bind("<Destroy>", lambda _: self.after_cancel(self._timer))

    def show(self, counts: dict[int, int]) -> None:
        """`counts` holds the number of good cables of an hour, from 0 to 23."""
        self._counts, self._hour = dict(counts), datetime.now().hour
        self.redraw()

    def _follow_the_clock(self) -> None:
        if datetime.now().hour != self._hour:
            self.show(self._counts)
        self._timer = self.after(self.CHECK_MS, self._follow_the_clock)

    def _scale(self) -> tuple[float, float]:
        most = max(self._counts.values(), default=0)
        step = max(math.ceil(_nice_step(most / BANDS)), 2) if most else 2
        return 0, step * BANDS

    def _draw(self) -> None:
        slot = (self._right - LEFT) / 24
        for hour in range(24):
            x, count = LEFT + hour * slot, self._counts.get(hour, 0)
            if slot >= 22 or hour % 2 == 0:
                self._number_below(x + slot / 2, f"{hour:02d}")
            if count:
                y = self._y(count)
                self.create_rectangle(
                    x + slot * 0.15, y, x + slot * 0.85, self._base,
                    fill=BAR, outline=INK if hour == self._hour else BAR,
                )  # fmt: skip
                if slot >= 18:
                    self.create_text(x + slot / 2, y - 7, text=count, fill=INK, font=FONT)
        x, y = self._box(2)
        for name, count in (("NOW", self._counts.get(self._hour, 0)), ("DAY", sum(self._counts.values()))):
            self.create_text(x, y, text=f"{name}  {count}", anchor="w", fill=BOX_INK, font=FONT)
            y += 14


def _nice_step(rough: float) -> float:
    power = 10 ** math.floor(math.log10(rough))
    return next(m * power for m in (1, 2, 2.5, 3, 4, 5, 10) if m * power >= rough * 0.999)


def _curve(points: list[tuple[float, float]]) -> list[float]:
    """A smooth line through all points, as Tk wants it: two control points between each pair.

    They stay between the heights of the pair, so the line never shows more or less than was measured.
    """
    line = [*points[0]]
    ends = [points[0], *points, points[-1]]
    for (x0, y0), (x1, y1), (x2, y2), (x3, y3) in zip(ends, ends[1:], ends[2:], ends[3:]):
        low, high = min(y1, y2), max(y1, y2)
        line += [x1 + (x2 - x0) / 6, min(max(y1 + (y2 - y0) / 6, low), high)]
        line += [x2 - (x3 - x1) / 6, min(max(y2 - (y3 - y1) / 6, low), high)]
        line += [x2, y2]
    return line
