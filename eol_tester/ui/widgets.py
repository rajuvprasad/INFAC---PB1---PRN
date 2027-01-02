"""Small building blocks used by several screens."""

from __future__ import annotations

import calendar
import io
import math
import time
import tkinter as tk
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import partial
from tkinter import font, messagebox, ttk
from typing import Any, Callable, Iterable

from PIL import Image

from . import shapes, theme
from .icons import icon


def confirm(title: str, question: str, parent: tk.Misc) -> bool:
    """Ask before something that cannot simply be undone.

    "No" is preselected: a barcode scanner types Enter, and that must never be a yes.
    """
    return messagebox.askyesno(title, question, icon="warning", default="no", parent=parent)


@dataclass(frozen=True)
class Column:
    key: str
    title: str
    width: int = 90
    anchor: str = "center"


class Card(ttk.Frame):
    """A white panel with a heading. Fill its `body`: a white frame, for the styles that begin with "Card."."""

    def __init__(self, parent: tk.Misc, title: str, note: str = ""):
        super().__init__(parent, style="Card.TFrame", padding=(16, 10, 16, 12))
        self.head = ttk.Frame(self, style="Body.TFrame")
        self.head.pack(fill="x", pady=(0, 6))
        ttk.Label(self.head, text=title, style="Card.Title.TLabel").pack(side="left")
        if note:
            ttk.Label(self.head, text=note, style="Card.Muted.TLabel").pack(side="left", padx=(12, 0))
        self.body = ttk.Frame(self, style="Body.TFrame")
        self.body.pack(fill="both", expand=True)


class Tile(ttk.Frame):
    """A large button: a picture, a name and what it is for. `is_main` makes it wide and red."""

    TEXT_WIDTH = 164

    def __init__(self, parent: tk.Misc, name: str, about: str, command: Callable[[], None], is_main: bool = False):
        super().__init__(parent, style="Main.Tile.TFrame" if is_main else "Tile.TFrame", padding=(16, 11), takefocus=True)
        self._command, self._title, self._is_main = command, name, is_main
        self._icon = tk.Label(self, borderwidth=0)
        self._caption = tk.Label(self, text=name, font="EolTitle" if is_main else "EolCard", borderwidth=0, pady=0)
        self._about = tk.Label(self, text=about, font="TkDefaultFont" if is_main else "EolSmall", justify="left",
                               anchor="nw", borderwidth=0, pady=0)  # fmt: skip
        self.columnconfigure(1 if is_main else 0, weight=1)
        if is_main:
            self.rowconfigure((0, 1), weight=1)
            self._icon.grid(row=0, column=0, rowspan=2, padx=(6, 18))
            self._caption.grid(row=0, column=1, sticky="sw")
            self._about.grid(row=1, column=1, sticky="nw")
        else:
            self._icon.grid(row=0, column=0, sticky="w")
            self._caption.grid(row=1, column=0, sticky="w", pady=(9, 1))
            self._about.grid(row=2, column=0, sticky="nw")
            self._about.configure(wraplength=self.TEXT_WIDTH)  # fixed: the tile gets its width from the text
        for widget in (self, self._icon, self._caption, self._about):
            widget.bind("<Enter>", lambda _: self.state(["active"]))
            widget.bind("<Leave>", lambda _: self.state(["!active"]))
            widget.bind("<Button-1>", lambda _: self.invoke())
        for key in ("<Return>", "<space>"):
            self.bind(key, lambda _: self.invoke())
        self.set_enabled(True)

    def set_enabled(self, enabled: bool) -> None:
        self.state(["!disabled" if enabled else "disabled"])
        behind = "#e9edf1" if not enabled else theme.BRAND if self._is_main else theme.SURFACE
        ink = theme.OFF if not enabled else "#ffffff" if self._is_main else theme.INK
        muted = theme.OFF if not enabled else "#ffe3e4" if self._is_main else theme.MUTED
        drawn = theme.OFF if not enabled else "#ffffff" if self._is_main else theme.BRAND
        self.configure(takefocus=enabled, cursor="hand2" if enabled else "")
        self._icon.configure(image=icon(self, self._title.lower(), drawn, behind), background=behind)
        self._caption.configure(background=behind, foreground=ink)
        self._about.configure(background=behind, foreground=muted)

    def invoke(self) -> None:
        if not self.instate(["disabled"]):
            self._command()


class AutoScrollbar(ttk.Scrollbar):
    """Only there while there is something to scroll. Place it with grid()."""

    def set(self, first: str, last: str) -> None:
        if float(first) <= 0 and float(last) >= 1:
            self.grid_remove()
        elif not self.winfo_manager():
            self.grid()
        super().set(first, last)


EDGE = 2  # the outline of a table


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
        empty: str = "",
        has_grid: bool = False,
    ):
        """`has_grid` needs a style with shapes.add_grid(). Its columns cannot be pulled wider."""
        super().__init__(parent)
        self.columns = columns
        self.tree = ttk.Treeview(
            self,
            columns=[c.key for c in columns],
            displaycolumns=[c.key for c in columns],
            show="headings",
            height=height,
            style=style,
            selectmode="browse",
        )
        heading_font = font.nametofont("EolHead", self)
        self._widths = {c.key: max(c.width, heading_font.measure(c.title) + 16) for c in columns}
        for column in columns:
            self.tree.heading(column.key, text=column.title, anchor=column.anchor)
            self.tree.column(
                column.key,
                width=self._widths[column.key],
                minwidth=40,
                anchor=column.anchor,
                stretch=not horizontal,
            )
        bar = AutoScrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        bar.grid(row=0, column=1, sticky="ns")
        if horizontal:
            across = AutoScrollbar(self, orient="horizontal", command=self.tree.xview)
            self.tree.configure(xscrollcommand=across.set)
            across.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree.tag_configure("stripe", background=theme.STRIPE)
        self.tree.tag_configure("band", background=theme.BAND)
        self.tree.tag_configure("good", foreground=theme.GOOD, background=theme.GOOD_SOFT)
        self.tree.tag_configure("bad", foreground=theme.BAD, background=theme.BAD_SOFT)
        self._grid_heights: tuple[int, int] | None = None  # of a row and of the heading
        self._grid: Any = None  # the sizes it was drawn for
        if has_grid:
            # Tk would give the columns their new widths only after this, and the lines would be off.
            self.tree.bind("<Configure>", lambda _: self.show_columns(self.tree.cget("displaycolumns")))
            self.tree.bind("<Button-1>", self._keep_widths)
        self._empty = ttk.Label(self.tree, text=empty, style="Card.Muted.TLabel", justify="center")
        self.show([])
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
            values = [_shown(row.get(c.key)) for c in self.columns]
            row_tags = tags(index, row) if tags else (("stripe",) if index % 2 else ())
            self.tree.insert("", "end", values=values, tags=row_tags)
        if self._empty.cget("text") and not self.tree.get_children():
            self._empty.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self._empty.place_forget()
        self._draw_grid()

    def set_grid(self, row_height: int, heading_height: int) -> None:
        self._grid_heights = row_height, heading_height
        self._draw_grid()

    def _draw_grid(self) -> None:
        """The lines come and go with the rows: an empty table has none."""
        if not self._grid_heights:
            return
        keys = self.tree.cget("displaycolumns")
        widths = [self.tree.column(key, "width") for key in keys] if self.tree.get_children() else []
        if self._grid == (widths, self._grid_heights):
            return
        self._grid = widths, self._grid_heights
        line = ""
        if widths:
            line = shapes.draw_grid(self, self.tree.cget("style"), widths, *self._grid_heights, theme.GRID)
        for key in keys[:-1]:
            self.tree.heading(key, image=line)

    def set_widths(self, widths: dict[str, int]) -> None:
        """Share out the width of the table in these proportions."""
        self._widths = widths
        self.show_columns(widths)

    def show_columns(self, keys: Iterable[str]) -> None:
        wanted = set(keys)
        shown = [c.key for c in self.columns if c.key in wanted]
        self.tree.configure(displaycolumns=shown)
        # Tk does not share out the freed space by itself.
        needed = sum(self._widths[key] for key in shown)
        room = max(self.tree.winfo_width() - 2 * EDGE, needed)
        widths = {key: room * self._widths[key] // needed for key in shown}
        widths[shown[0]] += room - sum(widths.values())  # else Tk shares out what is left, but later
        for key, width in widths.items():
            self.tree.column(key, width=width)
        self._draw_grid()

    def _keep_widths(self, event: tk.Event) -> str | None:
        return "break" if self.tree.identify_region(event.x, event.y) == "separator" else None

    def clear_selection(self) -> None:
        self.tree.selection_remove(*self.tree.selection())


def _shown(value: Any) -> Any:
    """What a table shows: 0.3 for 0.30000000000000004, and nothing for None."""
    if isinstance(value, float) and math.isfinite(value):
        return f"{round(value, 3) + 0.0:.3f}".rstrip("0").rstrip(".")
    return "" if value is None else value


class Lamp(tk.Label):
    """A machine state indicator: always a text plus a colour."""

    def __init__(self, parent: tk.Misc, text: str, **options: Any):
        super().__init__(
            parent, text=text, background=theme.IDLE, foreground="#ffffff", font="EolBold",
            padx=8, pady=8, **options,
        )  # fmt: skip

    def set(self, colour: str, text: str | None = None) -> None:
        """The state arrives several times a second: draw only what has changed."""
        text = self.cget("text") if text is None else text
        if (colour, text) != (self.cget("background"), self.cget("text")):
            self.configure(background=colour, text=text)


class Totals(ttk.Frame):
    """Numbers beside each other, each in a box with its caption."""

    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self._boxes: list[tuple[tk.Label, tk.Label]] = []
        self.text = ""

    def show(self, *totals: tuple[str, Any, str]) -> None:
        """Each one is a caption, a number and its colour. It is grey while the number is 0."""
        while len(self._boxes) < len(totals):
            box = tk.Frame(self, background=theme.SURFACE, highlightthickness=1, highlightbackground=theme.LINE)
            box.pack(side="left", padx=(0, 6))
            caption = tk.Label(box, background=theme.SURFACE, foreground=theme.MUTED, font="EolSmall", padx=0, pady=3)
            caption.pack(side="left", padx=(9, 6))
            number = tk.Label(box, background=theme.SURFACE, font="EolBold", padx=0, pady=3)
            number.pack(side="left", padx=(0, 9))
            self._boxes.append((caption, number))
        for (caption, number), (name, value, colour) in zip(self._boxes, totals):
            caption.configure(text=name)
            number.configure(text=value, foreground=colour if value else theme.OFF)
        self.text = "   ".join(f"{name} {value}" for name, value, _ in totals)


class AlertBar(tk.Frame):
    """Problems for the operator to read, the newest first.

    Each one stays until it is dismissed or over, so that none can hide another. Place the
    bar with grid(); it only takes its space while there is something to show.
    """

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, background=theme.BAD)
        self._alerts: dict[Any, str] = {}  # the newest last
        label = partial(tk.Label, self, background=theme.BAD, foreground="#ffffff", font="EolBold")
        ttk.Button(self, text="Dismiss", command=self._dismiss).pack(side="right", padx=6, pady=4)
        self._more = label()
        self._more.pack(side="right")
        self._text = label(anchor="w", justify="left", padx=12, pady=6)
        self._text.pack(side="left", fill="x", expand=True)

    @property
    def texts(self) -> list[str]:
        return list(reversed(self._alerts.values()))

    def add(self, title: str, text: str, key: Any = None) -> None:
        """Show a problem. It replaces an earlier one with the same key, or else the same text."""
        key = key or (title, text)
        self._alerts.pop(key, None)
        self._alerts[key] = f"{datetime.now():%H:%M}  {title}: {text}"
        self._show()
        self.bell()

    def remove(self, key: Any) -> None:
        if self._alerts.pop(key, None) is not None:
            self._show()

    def clear(self) -> None:
        self._alerts.clear()
        self._show()

    def _dismiss(self) -> None:
        if self._alerts:
            self._alerts.popitem()
        self._show()

    def _show(self) -> None:
        if not self._alerts:
            self.grid_remove()
            return
        others = len(self._alerts) - 1
        self._more.configure(text=f"+{others} more" if others else "")
        room = self.master.winfo_width() - 210  # beside the button and the number of others
        self._text.configure(text=self.texts[0], wraplength=max(room, 300))
        self.grid()


class ScanEntry(ttk.Entry):
    """An entry for a barcode scanner that types like a keyboard.

    Scanners may or may not send Enter at the end. A burst of characters that is
    too fast to be typed by hand is submitted when it stops; anything else is
    submitted with Enter.

    `watermark` stands in the empty box until it has the keyboard.
    """

    IDLE_MS = 150
    MAX_KEY_INTERVAL = 0.05

    def __init__(
        self,
        parent: tk.Misc,
        on_submit: Callable[[str], None],
        on_first_key: Callable[[], None] | None = None,
        submit_after_ms: int | None = None,
        watermark: str = "",
        colour: str = theme.SURFACE,
        style: str = "Scan.TEntry",
        **options: Any,
    ):
        self.text = tk.StringVar(parent)
        super().__init__(parent, textvariable=self.text, style=style, **options)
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
        # Beside the text and not in it, so it can never be taken for a code.
        self._watermark = tk.Label(
            self, text=watermark, background=colour, foreground=theme.MUTED, font="EolCard", pady=0
        )
        self._watermark.bind("<Button-1>", lambda _: self.instate(["!disabled"]) and self.focus_set())
        self._has_keyboard = False
        self.bind("<FocusIn>", lambda _: self._show_watermark(True))
        self.bind("<FocusOut>", lambda _: self._show_watermark(False))
        self._show_watermark(False)

    def _show_watermark(self, has_keyboard: bool) -> None:
        self._has_keyboard = has_keyboard
        if self._watermark.cget("text") and not self.text.get() and not (has_keyboard and self.instate(["!disabled"])):
            self._watermark.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self._watermark.place_forget()

    def open(self) -> None:
        self.state(["!disabled"])
        self.clear()
        self.focus_set()

    def close(self) -> None:
        self.state(["disabled"])
        self.clear()

    def lock(self) -> None:
        """Keep the text visible but do not accept more."""
        self._cancel_timers()
        self.state(["disabled"])

    def clear(self) -> None:
        self._cancel_timers()
        self.text.set("")

    def _changed(self) -> None:
        self._show_watermark(self._has_keyboard)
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
        popup = tk.Toplevel(self, background=theme.SURFACE, padx=12, pady=10)
        popup.title("Pick a date")
        popup.resizable(False, False)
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
        day_button = partial(ttk.Button, popup, style="Day.TButton")
        day_button(text="‹", command=lambda: self._draw_month(popup, previous)).grid(row=0, column=0)
        ttk.Label(popup, text=f"{month:%B %Y}", style="Card.Title.TLabel").grid(row=0, column=1, columnspan=5)
        later = day_button(text="›", command=lambda: self._draw_month(popup, following))
        later.grid(row=0, column=6)
        if self._latest and following > self._latest:
            later.state(["disabled"])
        for column, name in enumerate(calendar.day_abbr):
            ttk.Label(popup, text=name, style="Card.Muted.TLabel", font="EolSmall").grid(
                row=1, column=column, pady=(8, 2)
            )

        def choose(day: date) -> None:
            popup.destroy()
            self.set(day)

        for row, week in enumerate(calendar.Calendar().monthdatescalendar(month.year, month.month)):
            for column, day in enumerate(week):
                if day.month != month.month:
                    continue
                button = day_button(text=day.day, command=lambda d=day: choose(d))
                if day == self.value:
                    button.configure(style="Chosen.Day.TButton")
                if self._latest and day > self._latest:
                    button.state(["disabled"])
                button.grid(row=row + 2, column=column, padx=1, pady=1)
        ttk.Button(popup, text="Today", command=lambda: choose(date.today())).grid(
            row=8, column=0, columnspan=7, sticky="ew", pady=(10, 0)
        )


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


def labelled(parent: ttk.Frame, text: str, row: int, column: int = 0) -> None:
    """A right-aligned caption for the widget in the next grid column."""
    on_card = str(parent.cget("style")) == "Body.TFrame"
    ttk.Label(parent, text=text, style="Card.Muted.TLabel" if on_card else "Muted.TLabel").grid(
        row=row, column=column, sticky="e", padx=(8, 8), pady=7
    )


def set_enabled(widgets: Iterable[ttk.Widget], enabled: bool) -> None:
    for widget in widgets:
        widget.state(["!disabled" if enabled else "disabled"])
