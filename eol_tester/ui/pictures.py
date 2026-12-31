"""The camera pictures that are stored with a cable."""

from __future__ import annotations

import io
import tkinter as tk
from tkinter import ttk

from PIL import Image

from . import theme
from .widgets import photo


class PicturePanel(ttk.Frame):
    """The pictures of one cable, small. A click opens a picture in its own window."""

    WIDTH, HEIGHT = 340, 210

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, width=self.WIDTH, padding=(10, 0, 0, 0))
        self._photos: list[tk.PhotoImage] = []

    def show(self, title: str, pictures: dict[str, bytes]) -> None:
        for child in self.winfo_children():
            child.destroy()
        self._photos = []
        ttk.Label(self, text=title, style="Bold.TLabel").pack(anchor="w", pady=(0, 6))
        if not pictures:
            ttk.Label(self, text="No pictures are stored for this cable.", style="Muted.TLabel").pack(anchor="w")
        for camera, data in pictures.items():
            with Image.open(io.BytesIO(data)) as image:
                image = image.convert("RGB")
            image.thumbnail((self.WIDTH, self.HEIGHT))
            small = photo(self, image)
            self._photos.append(small)
            ttk.Label(self, text=camera, style="Muted.TLabel").pack(anchor="w")
            label = tk.Label(self, image=small, background=theme.LINE, cursor="hand2", padx=1, pady=1)
            label.pack(anchor="w", pady=(0, 10))
            label.bind(
                "<Button-1>", lambda _, name=f"{title}  -  {camera}", data=data: open_picture(self, name, data)
            )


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
    ttk.Label(window, text="Zoom with the mouse wheel. Move the picture with the right mouse button.", style="Muted.TLabel", padding=8).pack(
        side="bottom"
    )
    view = RoiView(window, editable=False, zoomable=True)
    view.pack(fill="both", expand=True)
    view.set_image(decode(data))
    window.bind("<Escape>", lambda _: window.destroy())
    window.focus_set()
    return window
