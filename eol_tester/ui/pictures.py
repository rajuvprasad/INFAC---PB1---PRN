"""The camera pictures that are stored with a cable."""

from __future__ import annotations

import io
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageOps

from . import theme
from .camera_view import COLOURS, CameraFrame
from .widgets import frame_photo


class StoredPicture(CameraFrame):
    """What one camera saw of a cable that was tested earlier. A click on the picture opens it large."""

    def __init__(self, parent: tk.Misc, name: str):
        super().__init__(parent, name)
        self._window_title = name
        self._data: bytes | None = None
        self._image: Image.Image | None = None
        self._picture.bind("<Configure>", lambda _: self._draw())
        self._picture.bind("<Button-1>", lambda _: self._open())
        self.clear()

    def clear(self) -> None:
        self._show("", theme.OFF, None, "Click a result")

    def show(self, title: str, verdict: str | None, data: bytes | None) -> None:
        self._window_title = f"{title}  -  {self.cget('text')}"
        self._show(verdict or "NOT CHECKED", COLOURS.get(verdict or "", theme.OFF), data, "No picture")

    def _show(self, strip: str, colour: str, data: bytes | None, note: str) -> None:
        self._set_strip(strip, colour)
        self._data, self._image = data, None
        if data:
            try:
                with Image.open(io.BytesIO(data)) as image:
                    self._image = image.convert("RGB")
            except OSError:
                self._data, note = None, "The picture\ncannot be read"
        self._photo = None
        self._picture.configure(image="", text=note, cursor="hand2" if self._image else "")
        self._draw()

    def _draw(self) -> None:
        room = self._picture.winfo_width(), self._picture.winfo_height()
        if self._image is None or min(room) < 10:  # nothing to show, or not laid out yet
            return
        self._photo = frame_photo(self, ImageOps.contain(self._image, room))
        self._picture.configure(image=self._photo, text="")

    def _open(self) -> None:
        if self._data:
            open_picture(self, self._window_title, self._data)


class PicturePanel(ttk.Frame):
    """Both cameras' frames for one cable, always there and as high as there is room."""

    WIDTH = 340
    CAMERAS = {"CAM1": "CAMERA 1", "CAM2": "CAMERA 2"}

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, width=self.WIDTH, padding=(10, 0, 0, 0))
        self.grid_propagate(False)
        self.columnconfigure(0, weight=1)
        self._title = ttk.Label(self, style="Bold.TLabel")
        self._title.grid(row=0, column=0, sticky="w", pady=(0, 4))
        self._frames = {camera: StoredPicture(self, name) for camera, name in self.CAMERAS.items()}
        for row, frame in enumerate(self._frames.values(), start=1):
            frame.grid(row=row, column=0, sticky="nsew", pady=(0, 3) if row == 1 else (3, 0))
            self.rowconfigure(row, weight=1, uniform="cameras")
        self.clear()

    def clear(self) -> None:
        """No cable is chosen."""
        self._title.configure(text="Cameras")
        for frame in self._frames.values():
            frame.clear()

    def show(self, title: str, verdicts: dict[str, str | None], pictures: dict[str, bytes]) -> None:
        """`verdicts` and `pictures` go by CAM1 and CAM2. Either can be missing."""
        self._title.configure(text=title)
        for camera, frame in self._frames.items():
            frame.show(title, verdicts.get(camera), pictures.get(camera))


def open_picture(parent: tk.Misc, title: str, data: bytes) -> tk.Toplevel:
    """Show a stored picture large. The mouse wheel zooms in on it."""
    from ..vision.captures import decode
    from .vision.roi_view import RoiView

    window = tk.Toplevel(parent)
    window.title(title)
    window.transient(parent.winfo_toplevel())
    width = min(1100, window.winfo_screenwidth() - 80)
    height = min(720, window.winfo_screenheight() - 120)
    window.geometry(f"{width}x{height}")
    ttk.Label(
        window,
        text="Zoom with the mouse wheel. Move the picture with the right mouse button.",
        style="Muted.TLabel",
        padding=8,
    ).pack(side="bottom")
    view = RoiView(window, editable=False, zoomable=True)
    view.pack(fill="both", expand=True)
    view.set_image(decode(data))
    window.bind("<Escape>", lambda _: window.destroy())
    window.focus_set()
    return window
