"""What the Vision Settings dialogs are built from."""

from __future__ import annotations

import re
import threading
import tkinter as tk
from tkinter import font, ttk

import cv2
import numpy as np

from ... import db
from ...data.models import Models
from ...vision.config import load_camera_config, save_camera_config
from ..widgets import AutoScrollbar, frame_photo
from . import style as ui



BG          = ui.APP_BG
PANEL       = ui.SURFACE
LINE        = ui.BORDER
FIELD       = ui.SURFACE
VIEW_BG     = ui.SUBTLE          # behind a picture that does not fill its view
TXT         = ui.TEXT
TXT_DIM     = ui.TEXT_MUTED
TXT_FAINT   = ui.TEXT_MUTED
ACCENT      = ui.ACCENT
OK_GREEN    = ui.SUCCESS
NG_RED      = ui.DANGER
WARN        = ui.WARNING

FONT = ui.FONT_FAMILY
MONO = "Consolas"

BTN_PRIMARY = "primary"
BTN_SUCCESS = "success"
BTN_DANGER  = "danger"
BTN_NEUTRAL = "neutral"


_models: Models | None = None


def use_models(models: Models) -> None:
    """Where the part numbers to choose from come from."""
    global _models
    _models = models


def fetch_master_parts():
    """[(part number, model name), ...] from Model Settings, or None if the database can't
    be reached: a part number can then be typed instead."""
    try:
        return [(model.part_number, model.model_name) for model in _models.active()]
    except db.Error:
        return None


def make_button(parent, text, kind=BTN_NEUTRAL, command=None, pady=6, width=None):
    """A button in one of the meaningful colours."""
    button = ttk.Button(parent, text=text, style=ui.BUTTON_STYLES[kind], padding=(10, max(pady - 2, 2)))
    if command:
        button.configure(command=command)
    if width:
        button.configure(width=width)
    return button


def enable_button(button, enabled: bool):
    button.state(["!disabled" if enabled else "disabled"])


def make_card(parent, title, subtitle=None):
    """A white panel with a title. Fill its `body`."""
    card = ttk.Frame(parent, style="Card.TFrame", padding=(16, 10, 16, 14))
    head = tk.Frame(card, bg=PANEL)
    head.pack(fill="x", pady=(0, 8))
    tk.Label(head, text=title, bg=PANEL, fg=TXT, font="EolCard", padx=0).pack(side="left")
    if subtitle:
        tk.Label(head, text=subtitle, bg=PANEL, fg=TXT_DIM, font="EolSmall", padx=12).pack(side="left")
    card.body = tk.Frame(card, bg=PANEL)
    card.body.pack(fill="both", expand=True)
    return card


def make_table(parent, columns, stretch):
    """A table that fills `parent`. `columns` maps a column to its heading, width and anchor;
    those in `stretch` take the width that is left over."""
    area = tk.Frame(parent, bg=PANEL)
    area.pack(fill="both", expand=True)
    area.rowconfigure(0, weight=1)
    area.columnconfigure(0, weight=1)
    tree = ttk.Treeview(area, columns=list(columns), show="headings", selectmode="browse")
    tree.grid(row=0, column=0, sticky="nsew")
    bar = AutoScrollbar(area, orient="vertical", command=tree.yview)
    bar.grid(row=0, column=1, sticky="ns")
    tree.configure(yscrollcommand=bar.set)
    heading_font = font.nametofont("EolHead", parent)
    for column, (text, width, anchor) in columns.items():
        needed = heading_font.measure(text) + 16
        tree.heading(column, text=text, anchor=anchor)
        tree.column(column, width=max(width, needed), minwidth=needed, anchor=anchor, stretch=column in stretch)
    tree.tag_configure("ready", foreground=TXT)
    tree.tag_configure("problem", foreground=WARN)
    tree.tag_configure("empty", foreground=TXT_FAINT)
    return tree


def to_photo(img_bgr, box_w, box_h):
    """A picture scaled to fit (box_w, box_h), for the screen."""
    ih, iw = img_bgr.shape[:2]
    scale = min(box_w / iw, box_h / ih)
    size = max(1, int(iw * scale)), max(1, int(ih * scale))
    small = cv2.resize(img_bgr, size, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    return frame_photo(None, small)


VERDICT_INK = {"OK": OK_GREEN, "NG": NG_RED, "ERROR": WARN}
VERDICT_FILL = {"OK": ui.SUCCESS_SOFT, "NG": ui.DANGER_SOFT, "ERROR": ui.WARNING_SOFT}


def load_camera(source) -> dict:
    """The device saved for a camera, "cam1" or "cam2"."""
    index, width, height = load_camera_config(source)
    return {"index": index, "width": width, "height": height, "enabled": index >= 0}


def save_camera(index: int, width: int, height: int, enabled: bool, source):
    """Store a camera; a disabled camera is saved as index -1."""
    save_camera_config(source, index if enabled else -1, width, height)


def read_image(path):
    """cv2.imread that also opens paths with non-ASCII characters on Windows."""
    try:
        data = np.fromfile(path, dtype=np.uint8)
    except OSError:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def _part_choice_label(pno, pname):
    return "%s — %s" % (pno, pname) if pname else pno


class PartNumberField:
    """Part-number input: a locked-to-the-master combobox when the part list
    is reachable, a free-text Entry when it isn't. Exposes the same get / set /
    lock / focus_set / bind / pack surface either way so call sites don't need
    to know which one is live underneath.
    """

    def __init__(self, parent, master_parts, font_size=15, loading=False):
        """`loading`: the master is still being fetched (see load_in_background);
        until then the field is a greyed, empty entry, and get() gives what
        set() was given."""
        self._parent, self._font_size = parent, font_size
        self._binds, self._pack_kw = [], None
        self._locked, self._pending = False, None
        self._loading = loading
        self._build(master_parts)

    def _build(self, master_parts):
        self._by_label = {}
        self.is_master_backed = bool(master_parts)
        if master_parts:
            labels = []
            for pno, pname in master_parts:
                label = _part_choice_label(pno, pname)
                self._by_label[label] = pno
                labels.append(label)
            self.widget = ttk.Combobox(self._parent, state="readonly", values=labels,
                                       font=(MONO, self._font_size))
        else:
            self.widget = tk.Entry(self._parent, bg=FIELD, fg=TXT,
                                   font=(MONO, self._font_size),
                                   insertbackground=TXT, relief="flat",
                                   highlightthickness=1, highlightbackground=LINE,
                                   highlightcolor=ACCENT, disabledbackground=FIELD,
                                   disabledforeground=TXT_DIM)
            if self._loading:
                self.widget.config(state="disabled")

    def load_in_background(self, win, on_done=None):
        """Fetch the part list off the UI thread (it can take as long as the
        database's connect timeout), then become the field it calls for.
        `on_done(master_parts)` runs on the UI thread afterwards."""
        result = {}
        worker = threading.Thread(
            target=lambda: result.update(parts=fetch_master_parts()), daemon=True)
        worker.start()

        def _wait():
            try:
                if not win.winfo_exists():
                    return
                if worker.is_alive():
                    win.after(50, _wait)
                    return
            except tk.TclError:
                return      # the dialog has closed
            self._loaded(result.get("parts"))
            if on_done is not None:
                on_done(result.get("parts"))

        _wait()

    def _loaded(self, master_parts):
        old = self.widget
        try:
            had_focus = old.focus_get() is old
        except (KeyError, tk.TclError):
            had_focus = False
        self._loading = False
        self._build(master_parts)
        if self._pack_kw is not None:
            self.widget.pack(before=old, **self._pack_kw)
        old.destroy()
        for sequence, func in self._binds:
            self._bind_widget(sequence, func)
        if self._pending is not None:
            self.set(self._pending)
        if self._locked:
            self.lock()
        elif had_focus:
            self.widget.focus_set()

    def get(self) -> str:
        if self._loading:
            return self._pending or ""
        raw = self.widget.get().strip()
        if raw in self._by_label:
            return self._by_label[raw]
        return raw.upper()

    def set(self, pno):
        self._pending = pno
        if self._loading:
            self.widget.config(state="normal")
            self.widget.delete(0, "end")
            self.widget.insert(0, pno)
            self.widget.config(state="disabled")
        elif self.is_master_backed:
            label = next((l for l, p in self._by_label.items() if p == pno), pno)
            self.widget.set(label)
        else:
            self.widget.delete(0, "end")
            self.widget.insert(0, pno)

    def lock(self):
        self._locked = True
        if self._loading:
            return
        if self.is_master_backed:
            self.widget.config(state="disabled")
        else:
            self.widget.config(state="readonly", readonlybackground=FIELD, fg=TXT_DIM)

    def focus_set(self):
        self.widget.focus_set()

    def pack(self, **kw):
        self._pack_kw = kw
        self.widget.pack(**kw)

    def bind(self, sequence, func):
        self._binds.append((sequence, func))
        self._bind_widget(sequence, func)

    def _bind_widget(self, sequence, func):
        self.widget.bind(sequence, func)
        # A readonly combobox never emits KeyRelease from a pick — it emits
        # its own selection event — so route both through the same handler.
        if self.is_master_backed and sequence == "<KeyRelease>":
            self.widget.bind("<<ComboboxSelected>>", func)


def value_row(parent, label, value="—", value_fg=TXT, mono=False):
    """One label/value line. Returns the value label so callers can update it."""
    f = tk.Frame(parent, bg=parent["bg"])
    f.pack(fill="x", pady=2)
    tk.Label(f, text=label, bg=parent["bg"], fg=TXT_DIM, font=(FONT, 11),
             width=11, anchor="w").pack(side="left")
    v = tk.Label(f, text=value, bg=parent["bg"], fg=value_fg, anchor="w",
                 font=(MONO, 11) if mono else (FONT, 10, "bold"))
    v.pack(side="left", fill="x", expand=True)
    return v


def new_frame(stream, seen):
    """The stream's newest frame for a live view, uncopied and read-only, or
    None when it is the one drawn last. `seen` is a dict the view keeps for
    this. A 4K frame takes about 30 ms to copy, and redrawing the same one on
    every tick kept the window's thread busy."""
    count = stream.frames_read()
    if seen.get("count") == count:
        return None
    frame = stream.peek()
    if frame is not None:
        seen["count"] = count
    return frame


def threshold_caption(value: float) -> tuple:
    """Plain-language reading of a correlation threshold."""
    if value < 0.55:
        return "Very lenient — almost any frame will pass", NG_RED
    if value < 0.68:
        return "Lenient — tolerates lighting and position drift", WARN
    if value < 0.85:
        return "Balanced — recommended for production", OK_GREEN
    if value < 0.94:
        return "Strict — needs consistent lighting and fixturing", WARN
    return "Very strict — near-identical frames only", NG_RED


def open_dialog(parent, title, width, height):
    """Modal toplevel, centred on the app window, styled like the page.

    A teach, calibrate or test dialog (asked for at least 900 px wide) opens
    nearly as large as the screen, so the picture is as big as it can be and
    every step fits; smaller dialogs keep their size.
    """
    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=BG)
    win.transient(parent.winfo_toplevel())
    win.resizable(True, True)
    root = parent.winfo_toplevel()
    root.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    if width >= 900:
        width = max(width, int(sw * 0.94))
        height = max(height, int(sh * 0.88))
    # Never larger than the screen, or the footer buttons fall off it.
    width = min(width, sw - 40)
    height = min(height, sh - 80)
    if width >= 900:
        x, y = (sw - width) // 2, max((sh - 40 - height) // 2, 0)
    else:
        x = root.winfo_rootx() + (root.winfo_width() - width) // 2
        y = root.winfo_rooty() + (root.winfo_height() - height) // 3
    win.geometry("%dx%d+%d+%d" % (width, height, max(x, 0), max(y, 0)))
    win.grab_set()
    return win


def dialog_header(win, title, subtitle):
    bar = tk.Frame(win, bg=ui.HEADER)
    bar.pack(fill="x")
    inner = tk.Frame(bar, bg=ui.HEADER)
    inner.pack(fill="x", padx=18, pady=10)
    tk.Label(inner, text=title, bg=ui.HEADER, fg=ui.TEXT_ON_DARK,
             font=(FONT, 15, "bold")).pack(anchor="w")
    tk.Label(inner, text=subtitle, bg=ui.HEADER, fg=ui.ACCENT_SOFT,
             font=(FONT, 11)).pack(anchor="w")
    return bar


def dialog_footer(win):
    """The strip of action buttons along the foot of a dialog. Returns its body.

    Packed from the bottom before the body, so it keeps its height however much
    the body asks for.
    """
    foot = tk.Frame(win, bg=PANEL)
    foot.pack(side="bottom", fill="x")
    tk.Frame(win, bg=LINE, height=1).pack(side="bottom", fill="x")
    foot_in = tk.Frame(foot, bg=PANEL)
    foot_in.pack(fill="x", padx=18, pady=12)
    return foot_in


class Checklist(tk.Frame):
    """What a dialog still needs before it can be saved, along its footer.

    Set like the label it replaces, with config(text=...): the items are
    written "✓ name" when done and "○ name" when not. Shown as "2 of 5 done"
    and a chip for each item, green with a tick once it is done.
    """

    _ITEM = re.compile(r"([✓○])\s+(.+?)(?=\s+[✓○]\s|\s*$)")

    def __init__(self, parent):
        super().__init__(parent, bg=PANEL)
        self._text = None
        self._count = tk.Label(self, text="", bg=PANEL, fg=TXT, font=(FONT, 11, "bold"))
        self._count.pack(side="left", padx=(0, 10))
        self._chips = tk.Frame(self, bg=PANEL)
        self._chips.pack(side="left")

    def configure(self, cnf=None, **kw):
        text = kw.pop("text", None)
        if cnf or kw:
            super().configure(cnf, **kw)
        if text is not None and text != self._text:
            self._text = text
            self._paint([(mark == "✓", name.strip()) for mark, name in self._ITEM.findall(text)])

    config = configure

    def _paint(self, items):
        for w_ in self._chips.winfo_children():
            w_.destroy()
        done = sum(ok for ok, _ in items)
        self._count.config(text="%d of %d done" % (done, len(items)) if items else "",
                           fg=OK_GREEN if items and done == len(items) else TXT)
        for ok, name in items:
            tk.Label(self._chips, text=("✓ " if ok else "") + name,
                     bg=ui.SUCCESS_SOFT if ok else ui.SUBTLE,
                     fg=OK_GREEN if ok else TXT_DIM,
                     font=(FONT, 10, "bold" if ok else "normal"),
                     padx=8, pady=3).pack(side="left", padx=(0, 6))


class _Badge(tk.Label):
    """A step's number. The dialogs colour it green once the step is done;
    the rail then shows a tick for it and marks the first step not yet done
    as the one to do next (see _paint_steps)."""

    def __init__(self, parent, number, rail):
        super().__init__(parent, text=str(number), bg=ui.SUBTLE, fg=TXT,
                         font=(FONT, 12, "bold"), width=3, pady=2)
        self.number = number
        self.rail = rail
        self.done = False

    def configure(self, cnf=None, **kw):
        if "bg" in kw:
            self.done = kw.pop("bg") == OK_GREEN
            kw.pop("fg", None)
            if cnf or kw:
                super().configure(cnf, **kw)
            _paint_steps(self.rail)
            return None
        return super().configure(cnf, **kw)

    config = configure


def _paint_steps(rail):
    """Done steps ticked, the first step not done highlighted, the rest dim."""
    current = next((s for s in rail._steps if not s["badge"].done), None)
    for s in rail._steps:
        badge = s["badge"]
        if badge.done:
            look = (OK_GREEN, ui.TEXT_ON_DARK, "✓", TXT, BG)
        elif s is current:
            look = (ui.ACCENT_FILL, ui.TEXT_ON_ACCENT, str(badge.number), ACCENT, ui.ACCENT_FILL)
        else:
            look = (ui.SUBTLE, TXT_DIM, str(badge.number), TXT_DIM, BG)
        fill, ink, text, title_ink, bar = look
        tk.Label.configure(badge, bg=fill, fg=ink, text=text)
        s["title"].config(fg=title_ink)
        s["bar"].config(bg=bar)


def add_step(parent, number, title):
    """Numbered step block in the wizard rail. Returns its body frame and badge.

    A bar down its left side marks the step to do next.
    """
    wrap = tk.Frame(parent, bg=BG)
    wrap.pack(fill="x", pady=(0, 14))
    bar = tk.Frame(wrap, bg=BG, width=4)
    bar.pack(side="left", fill="y", padx=(0, 8))
    inner = tk.Frame(wrap, bg=BG)
    inner.pack(side="left", fill="x", expand=True)
    head = tk.Frame(inner, bg=BG)
    head.pack(fill="x")
    badge = _Badge(head, number, parent)
    badge.pack(side="left")
    name = tk.Label(head, text=title, bg=BG, fg=TXT, font=(FONT, 13, "bold"))
    name.pack(side="left", padx=(10, 0))
    body = tk.Frame(inner, bg=BG)
    body.pack(fill="x", padx=(38, 0), pady=(6, 0))
    wrap.badge = badge
    if not hasattr(parent, "_steps"):
        parent._steps = []
    parent._steps.append({"badge": badge, "title": name, "bar": bar})
    _paint_steps(parent)
    return body, badge
