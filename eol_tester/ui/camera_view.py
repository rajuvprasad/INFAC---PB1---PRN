"""The cameras on the test screen: what they see, what they found, and the pop-up for a cable that
fails. OpenCV is only loaded once there is a picture: a station without cameras does not need it."""

from __future__ import annotations

import time
import tkinter as tk
from typing import Any, Callable

from ..domain import CameraResult
from . import theme

COLOURS = {"PASS": theme.GOOD, "NG": theme.BAD, "ERROR": theme.WARNING}


class CameraFrame(tk.LabelFrame):
    """The frame of a camera, on every page the same: a picture, the verdict under it, and `lines`
    for what was found."""

    def __init__(self, parent: tk.Misc, name: str, lines: int = 0):
        super().__init__(
            parent, text=name, background=theme.BACKGROUND, foreground=theme.INK, font="EolHead",
            borderwidth=1, relief="groove", padx=5, pady=4,
        )  # fmt: skip
        self._photo: tk.PhotoImage | None = None  # Tk shows an image only while something refers to it
        self._lines = [
            tk.Label(self, background=theme.SURFACE, font="EolTiny", anchor="w", padx=4, pady=0, bd=0, width=1)
            for _ in range(lines)
        ]
        for line in reversed(self._lines):  # from the bottom, so the picture gives way on a small screen
            line.pack(side="bottom", fill="x")
        self._strip = tk.Label(self, foreground="#ffffff", font="EolBold", pady=2, width=1)
        self._strip.pack(side="bottom", fill="x")
        self._box = tk.Frame(self, background="black", width=100, height=60)
        self._box.pack(fill="both", expand=True)
        self._box.pack_propagate(False)
        self._picture = tk.Label(self._box, background="black", foreground="#a0a0a0", font="EolHead")
        self._picture.pack(fill="both", expand=True)

    def _set_strip(self, text: str, colour: str) -> None:
        self._strip.configure(text=text, background=colour)


class CameraView(CameraFrame):
    """A frame that is always there: a camera's live picture, its verdict, and what each check found.

    A picture that was judged stays on screen until the next cable, so the operator can see
    what was found.
    """

    REFRESH_MS = 80
    REST = 4  # times as long as drawing took, so that a slow computer keeps time for the test
    LINES = 3  # as many as a camera has checks; always there, so that nothing moves

    def __init__(self, parent: tk.Misc, name: str, stream: Callable[[], Any]):
        super().__init__(parent, name, self.LINES)
        self._checks: list[str] = []
        self._stream = stream
        self._note = "Camera off"  # instead of a picture
        self._held: Any = None
        self._drawn: tuple[int, int, int] | None = None  # the frame on screen and its size

        self.show_idle(is_on=False, is_set_up=False)
        self._timer = self.after(self.REFRESH_MS, self._refresh)
        self.bind("<Destroy>", lambda _: self.after_cancel(self._timer))

    def set_picture_height(self, height: int) -> None:
        """The least it takes. It gets more if there is more beside it."""
        self._box.configure(height=height)

    def _set_lines(self, *texts: str, colour: str = theme.MUTED) -> None:
        for line, text in zip(self._lines, [*texts, "", "", ""]):
            line.configure(text=text, foreground=colour)

    # ----- between the sessions -----

    def show_idle(self, is_on: bool, is_set_up: bool) -> None:
        """No part is loaded. `is_on` says whether the camera is going to check the cables."""
        self._checks = []
        self._note = "Starting…" if is_set_up else "Not set up\n(see Vision settings)" if is_on else "Camera off"
        self._set_strip("ON" if is_on else "OFF", theme.IDLE if is_on else theme.OFF)
        self._set_lines()
        self._go_live()

    def show_part(self, checks: list[str]) -> None:
        """A part is loaded for which these checks were taught."""
        self._checks = checks
        self._set_strip("ON", theme.IDLE)
        self._set_lines(*([f"{check}  ready" for check in checks] or ["Nothing taught"]))

    # ----- one cable -----

    def show_checking(self) -> None:
        """The camera looks at a new cable."""
        self._go_live()
        if self._checks:
            self._set_strip("CHECKING…", theme.INK)
            self._set_lines(*self._checks)

    def show_result(self, result: CameraResult) -> None:
        if not result.verdict:
            return
        self._set_strip("NO CABLE" if result.no_cable else result.verdict, COLOURS[result.verdict])
        for line, reading in zip(self._lines, result.readings):
            text = reading.text or reading.problem
            line.configure(text=f"{reading.check} {reading.verdict}  {text}", foreground=COLOURS[reading.verdict])
        if result.picture is not None:
            self._held, self._drawn = result.picture, None
            self._draw(result.picture)

    def show_waiting(self) -> None:
        """Live again. What was found stays readable, but grey: it is about the last cable."""
        self._go_live()
        if self._checks:
            self._set_strip("ON", theme.IDLE)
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
            self._picture.configure(image="", text="Camera not\nresponding" if stream else self._note)
        elif frame is not None and self._drawn != (stream.frames_read(), width, height):
            self._draw(frame, stream.frames_read())

    def _draw(self, picture: Any, number: int = 0) -> None:
        width, height = self._picture.winfo_width(), self._picture.winfo_height()
        if min(width, height) < 10:  # not laid out yet
            return
        from .vision.widgets import to_photo

        self._photo = to_photo(picture, width, height)
        self._picture.configure(image=self._photo, text="")
        self._drawn = (number, width, height)


class CameraPopup(tk.Toplevel):
    """Shows for a few seconds what a camera found wrong. It takes neither the keyboard nor the
    machine's time, so the test and a label scan carry on behind it. A click closes it."""

    SHOWN_MS = 4000
    PICTURE = (480, 300)

    def __init__(self, parent: tk.Misc, results: list[CameraResult]):
        from .vision.widgets import to_photo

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
