"""The cameras on the test screen: what they see, what they found, and the pop-up for a cable that
fails. It needs OpenCV, so it is only loaded on a station with cameras."""

from __future__ import annotations

import time
import tkinter as tk
from typing import Any, Callable

from ..domain import CameraResult
from . import theme
from .vision.widgets import to_photo

COLOURS = {"PASS": theme.GOOD, "NG": theme.BAD, "ERROR": theme.WARNING}


class CameraView(tk.Frame):
    """A camera's live picture, its verdict, and a line for each of its checks.

    A picture that was judged stays on screen until the next cable, so the operator can see
    what was found.
    """

    REFRESH_MS = 80
    REST = 4  # times as long as drawing took, so that a slow computer keeps time for the test

    def __init__(self, parent: tk.Misc, name: str, checks: list[str], stream: Callable[[], Any]):
        super().__init__(parent, background="black")
        self._name, self._checks, self._stream = name, checks, stream
        self._held: Any = None
        self._drawn: tuple[int, int, int] | None = None  # the frame on screen and its size
        self._photo: tk.PhotoImage | None = None

        self._lines = [
            tk.Label(self, background=theme.SURFACE, font="EolSmall", anchor="w", padx=6, width=1)
            for _ in checks
        ]
        for line in reversed(self._lines):  # from the bottom, so the picture gives way on a small screen
            line.pack(side="bottom", fill="x")
        self._strip = tk.Label(self, foreground="#ffffff", font="EolBold", pady=3, width=1)
        self._strip.pack(side="bottom", fill="x")
        box = tk.Frame(self, background="black", width=200, height=110)
        box.pack(fill="both", expand=True)
        box.pack_propagate(False)
        self._picture = tk.Label(box, background="black", foreground="#a0a0a0", font="EolBold")
        self._picture.pack(fill="both", expand=True)

        self._set_strip("" if checks else "NOTHING TAUGHT", theme.IDLE if checks else theme.OFF)
        self._set_lines([""] * len(checks), theme.MUTED)
        self._timer = self.after(self.REFRESH_MS, self._refresh)
        self.bind("<Destroy>", lambda _: self.after_cancel(self._timer))

    def _set_strip(self, text: str, colour: str) -> None:
        self._strip.configure(text=f"{self._name}  {text}".strip(), background=colour)

    def _set_lines(self, texts: list[str], colour: str) -> None:
        for line, check, text in zip(self._lines, self._checks, texts):
            line.configure(text=f"{check}  {text}".strip(), foreground=colour)

    # ----- one cable -----

    def show_checking(self) -> None:
        """The camera looks at a new cable."""
        self._go_live()
        if self._checks:
            self._set_strip("CHECKING…", theme.INK)
            self._set_lines([""] * len(self._checks), theme.MUTED)

    def show_result(self, result: CameraResult) -> None:
        if not result.verdict:
            return
        self._set_strip("NO CABLE" if result.no_cable else result.verdict, COLOURS[result.verdict])
        for line, reading in zip(self._lines, result.readings):
            text = reading.text or reading.problem
            line.configure(text=f"{reading.check}  {text}", foreground=COLOURS[reading.verdict])
        if result.picture is not None:
            self._held, self._drawn = result.picture, None
            self._draw(result.picture)

    def show_waiting(self) -> None:
        """Live again. What was found stays readable, but grey: it is about the last cable."""
        self._go_live()
        if self._checks:
            self._strip.configure(background=theme.IDLE)
            for line in self._lines:
                line.configure(foreground=theme.MUTED)

    def _go_live(self) -> None:
        self._held = self._drawn = None

    # ----- the picture -----

    def _refresh(self) -> None:
        begun = time.perf_counter()
        try:
            self._show_newest()
        finally:
            took = round((time.perf_counter() - begun) * 1000)
            self._timer = self.after(max(self.REFRESH_MS, self.REST * took), self._refresh)

    def _show_newest(self) -> None:
        stream = self._stream()
        width, height = self._picture.winfo_width(), self._picture.winfo_height()
        if self._held is not None:
            if self._drawn != (0, width, height):  # the window was resized
                self._draw(self._held)
            return
        # The camera's own small copy: shrinking a full frame takes longer than there is time for.
        frame = stream.preview() if stream is not None else None
        if stream is None or not stream.is_alive():
            self._photo = None
            self._picture.configure(image="", text="Camera not responding" if stream else "No camera")
        elif frame is not None and self._drawn != (stream.frames_read(), width, height):
            self._draw(frame, stream.frames_read())

    def _draw(self, picture: Any, number: int = 0) -> None:
        width, height = self._picture.winfo_width(), self._picture.winfo_height()
        if min(width, height) < 10:  # not laid out yet
            return
        self._photo = to_photo(picture, width, height)
        self._picture.configure(image=self._photo, text="")
        self._drawn = (number, width, height)


class CameraPopup(tk.Toplevel):
    """Shows for a few seconds what a camera found wrong. It takes neither the keyboard nor the
    machine's time, so the test and a label scan carry on behind it. A click closes it."""

    SHOWN_MS = 4000
    PICTURE = (480, 300)

    def __init__(self, parent: tk.Misc, results: list[CameraResult]):
        failed = [result for result in results if not result.ok]
        verdict = "NG" if any(result.verdict == "NG" for result in failed) else "ERROR"
        colour = COLOURS[verdict]
        super().__init__(parent, background=colour)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        body = tk.Frame(self, background=theme.SURFACE)
        body.pack(fill="both", expand=True, padx=4, pady=4)
        names = " and ".join(result.camera for result in failed)
        title = "NO CABLE" if any(result.no_cable for result in failed) else f"CAMERA CHECK {verdict}"
        tk.Label(
            body, text=f"{title}  -  {names}", background=colour, foreground="#ffffff",
            font="EolTitle", padx=40, pady=10,
        ).pack(fill="x")  # fmt: skip
        pictures = tk.Frame(body, background=theme.SURFACE)
        pictures.pack(padx=16, pady=16)
        self._photos = []  # Tk shows an image only while something refers to it
        for column, result in enumerate(failed):
            if result.picture is not None:
                photo = to_photo(result.picture, *self.PICTURE)
                self._photos.append(photo)
                tk.Label(pictures, image=photo, background="black").grid(row=0, column=column, padx=8)
            tk.Label(
                pictures, text=f"{result.camera}  {result.problems}", background=theme.SURFACE,
                foreground=colour, font="EolBold", wraplength=self.PICTURE[0], justify="left",
            ).grid(row=1, column=column, padx=8, pady=(8, 0), sticky="nw")  # fmt: skip

        self.update_idletasks()
        top = parent.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.deiconify()
        self.bind("<Button-1>", lambda _: self.destroy())
        timer = self.after(self.SHOWN_MS, self.destroy)
        self.bind("<Destroy>", lambda _: self.after_cancel(timer))
