"""Small building blocks used by several screens."""

from __future__ import annotations

import calendar
import io
import time
import tkinter as tk
from dataclasses import dataclass
from datetime import date, timedelta
from tkinter import font, ttk
from typing import Any, Callable, Iterable

from PIL import Image

from . import theme


@dataclass(frozen=True)
class Column:
    key: str
    title: str
    width: int = 90
    anchor: str = "center"


class Table(ttk.Frame):
    """A read-only grid. Rows are identified by their position in the list last shown."""

    def __init__(
        self,
        parent: tk.Misc,
        columns: list[Column],
        *,
        height: int = 10,
        style: str = "Treeview",
        on_select: Callable[[int], None] | None = None,
        horizontal: bool = False,
    ):
        super().__init__(parent)
        self.columns = columns
        self.tree = ttk.Treeview(
            self,
            columns=[c.key for c in columns],
            show="headings",
            height=height,
            style=style,
            selectmode="browse",
        )
        heading_font = font.nametofont("EolBold", self)
        self._widths = {c.key: max(c.width, heading_font.measure(c.title) + 16) for c in columns}
        for column in columns:
            self.tree.heading(column.key, text=column.title)
            self.tree.column(
                column.key,
                width=self._widths[column.key],
                minwidth=40,
                anchor=column.anchor,
                stretch=not horizontal,
            )
        bar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        bar.grid(row=0, column=1, sticky="ns")
        if horizontal:
            across = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
            self.tree.configure(xscrollcommand=across.set)
            across.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree.tag_configure("stripe", background=theme.STRIPE)
        self.tree.tag_configure("band", background=theme.BAND)
        self.tree.tag_configure("good", foreground=theme.GOOD)
        self.tree.tag_configure("bad", foreground=theme.BAD)
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda _: self._selected(on_select))

    def _selected(self, on_select: Callable[[int], None]) -> None:
        index = self.selected_index
        if index is not None:
            on_select(index)

    @property
    def selected_index(self) -> int | None:
        selection = self.tree.selection()
        return self.tree.index(selection[0]) if selection else None

    def show(
        self,
        rows: Iterable[dict[str, Any]],
        tags: Callable[[int, dict[str, Any]], tuple[str, ...]] | None = None,
    ) -> None:
        """Replace the contents."""
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(rows):
            values = ["" if row.get(c.key) is None else row[c.key] for c in self.columns]
            row_tags = tags(index, row) if tags else (("stripe",) if index % 2 else ())
            self.tree.insert("", "end", values=values, tags=row_tags)

    def show_columns(self, keys: Iterable[str]) -> None:
        wanted = set(keys)
        shown = [c.key for c in self.columns if c.key in wanted]
        self.tree.configure(displaycolumns=shown)
        # Tk does not share out the freed space by itself.
        needed = sum(self._widths[key] for key in shown)
        room = max(self.tree.winfo_width() - 4, needed)
        for key in shown:
            self.tree.column(key, width=room * self._widths[key] // needed)

    def clear_selection(self) -> None:
        self.tree.selection_remove(*self.tree.selection())


class Lamp(tk.Label):
    """A machine state indicator: always a text plus a colour."""

    def __init__(self, parent: tk.Misc, text: str, **options: Any):
        super().__init__(
            parent, text=text, background=theme.IDLE, foreground="#ffffff", font="EolBold",
            padx=8, pady=8, **options,
        )  # fmt: skip

    def set(self, colour: str, text: str | None = None) -> None:
        self.configure(background=colour)
        if text is not None:
            self.configure(text=text)


class ScanEntry(ttk.Entry):
    """An entry for a barcode scanner that types like a keyboard.

    Scanners may or may not send Enter at the end. A burst of characters that is
    too fast to be typed by hand is submitted when it stops; anything else is
    submitted with Enter.
    """

    IDLE_MS = 150
    MAX_KEY_INTERVAL = 0.05

    def __init__(
        self,
        parent: tk.Misc,
        on_submit: Callable[[str], None],
        on_first_key: Callable[[], None] | None = None,
        submit_after_ms: int | None = None,
        **options: Any,
    ):
        self.text = tk.StringVar(parent)
        super().__init__(parent, textvariable=self.text, style="Scan.TEntry", **options)
        self._on_submit = on_submit
        self._on_first_key = on_first_key
        self._submit_after_ms = submit_after_ms
        self._idle_timer: str | None = None
        self._limit_timer: str | None = None
        self._receiving = False
        self._first = self._last = 0.0
        self.text.trace_add("write", lambda *_: self._changed())
        self.bind("<Return>", lambda _: self.submit())
        self.bind("<Destroy>", lambda _: self._cancel_timers())

    def open(self) -> None:
        self.state(["!disabled"])
        self.clear()
        self.focus_set()

    def close(self) -> None:
        self.clear()
        self.state(["disabled"])

    def lock(self) -> None:
        """Keep the text visible but do not accept more."""
        self._cancel_timers()
        self.state(["disabled"])

    def clear(self) -> None:
        self._cancel_timers()
        self.text.set("")

    def _changed(self) -> None:
        if not self.text.get():
            self._receiving = False
            self._cancel_timers()
        if not self.text.get() or self.instate(["disabled"]):
            return
        self._last = time.monotonic()
        if not self._receiving:
            self._receiving = True
            self._first = self._last
            if self._on_first_key:
                self._on_first_key()
            if self._submit_after_ms:
                self._limit_timer = self.after(self._submit_after_ms, self.submit)
        if self._idle_timer:
            self.after_cancel(self._idle_timer)
        self._idle_timer = self.after(self.IDLE_MS, self._idle)

    def _idle(self) -> None:
        self._idle_timer = None
        typed = len(self.text.get())
        if typed > 1 and self._last - self._first < self.MAX_KEY_INTERVAL * typed:
            self.submit()

    def submit(self) -> None:
        text = self.text.get().strip()
        self._cancel_timers()
        if text and not self.instate(["disabled"]):
            self._on_submit(text)

    def _cancel_timers(self) -> None:
        for timer in (self._idle_timer, self._limit_timer):
            if timer:
                self.after_cancel(timer)
        self._idle_timer = self._limit_timer = None


class DateField(ttk.Frame):
    """A date shown as YYYY-MM-DD, picked from a small calendar."""

    def __init__(
        self,
        parent: tk.Misc,
        value: date,
        *,
        latest: date | None = None,
        on_change: Callable[[], None] | None = None,
    ):
        super().__init__(parent)
        self.value = value
        self._latest = latest
        self._on_change = on_change
        self._button = ttk.Button(self, text=value.isoformat(), command=self._pick, width=12)
        self._button.pack()

    def set(self, value: date) -> None:
        self.value = value
        self._button.configure(text=value.isoformat())
        if self._on_change:
            self._on_change()

    def _pick(self) -> None:
        popup = tk.Toplevel(self, background=theme.SURFACE, borderwidth=1, relief="solid")
        popup.title("Pick a date")
        popup.transient(self.winfo_toplevel())
        popup.geometry(
            f"+{self._button.winfo_rootx()}"
            f"+{self._button.winfo_rooty() + self._button.winfo_height()}"
        )
        popup.bind("<Escape>", lambda _: popup.destroy())
        self._draw_month(popup, self.value.replace(day=1))
        popup.grab_set()

    def _draw_month(self, popup: tk.Toplevel, month: date) -> None:
        for child in popup.winfo_children():
            child.destroy()
        previous = (month - timedelta(days=1)).replace(day=1)
        following = (month + timedelta(days=31)).replace(day=1)
        ttk.Button(popup, text="‹", width=2, command=lambda: self._draw_month(popup, previous)).grid(
            row=0, column=0
        )
        ttk.Label(popup, text=f"{month:%B %Y}", style="Bold.TLabel", background=theme.SURFACE).grid(
            row=0, column=1, columnspan=5
        )
        ttk.Button(popup, text="›", width=2, command=lambda: self._draw_month(popup, following)).grid(
            row=0, column=6
        )
        for column, name in enumerate(calendar.day_abbr):
            ttk.Label(popup, text=name, style="Muted.TLabel", background=theme.SURFACE).grid(
                row=1, column=column
            )

        def choose(day: date) -> None:
            popup.destroy()
            self.set(day)

        for row, week in enumerate(calendar.Calendar().monthdatescalendar(month.year, month.month)):
            for column, day in enumerate(week):
                if day.month != month.month:
                    continue
                button = ttk.Button(popup, text=day.day, width=3, command=lambda d=day: choose(d))
                if day == self.value:
                    button.configure(style="Primary.TButton")
                if self._latest and day > self._latest:
                    button.state(["disabled"])
                button.grid(row=row + 2, column=column, padx=1, pady=1)


def photo(master: tk.Misc, image: Image.Image) -> tk.PhotoImage:
    """Hand a Pillow image to Tk as PNG data. Unlike ImageTk, this works with every Python build."""
    data = io.BytesIO()
    image.save(data, "PNG", compress_level=1)
    return tk.PhotoImage(master=master, data=data.getvalue())


def frame_photo(master: tk.Misc | None, picture: Any) -> tk.PhotoImage:
    """Hand a picture to Tk as it is, several times faster than photo(): for live views.

    `picture` is a Pillow image, or a camera frame (an array of blue, green and red).
    """
    if not isinstance(picture, Image.Image):
        if picture.ndim == 2:
            picture = Image.fromarray(picture)
        else:
            picture = Image.fromarray(picture[..., ::-1])
    picture = picture.convert("RGB")
    header = b"P6 %d %d 255\n" % picture.size
    return tk.PhotoImage(master=master, data=header + picture.tobytes(), format="ppm")


def labelled(parent: tk.Misc, text: str, row: int, column: int = 0) -> None:
    """A right-aligned caption for the widget in the next grid column."""
    ttk.Label(parent, text=text, style="Muted.TLabel").grid(
        row=row, column=column, sticky="e", padx=(8, 8), pady=5
    )


def set_enabled(widgets: Iterable[ttk.Widget], enabled: bool) -> None:
    for widget in widgets:
        widget.state(["!disabled" if enabled else "disabled"])
