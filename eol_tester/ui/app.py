"""The main window: a header, one screen at a time, and a footer."""

from __future__ import annotations

import tkinter as tk
import traceback
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image

from .. import db
from ..context import AppContext
from . import theme
from .widgets import photo

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FOOTER = "Powered by: IRACRAT TECHNOLOGIES. Contact: INFO@IRACRAT.COM, (+91) 99623 44614."


def load_image(master: tk.Misc, name: str, width: int, height: int) -> tk.PhotoImage:
    with Image.open(ASSETS / name) as image:
        image = image.convert("RGBA")
        image.thumbnail((width, height))
        return photo(master, image)


class Screen(ttk.Frame):
    """Base class for everything shown between the header and the footer."""

    title = ""
    has_way_back = True  # to the main menu

    def __init__(self, app: App):
        super().__init__(app.content, padding=12)
        self.app = app
        self.context = app.context

    def on_show(self) -> None:
        """Called once the screen is visible."""

    def can_leave(self) -> bool:
        """Return False to stay on this screen."""
        return True


class App(tk.Tk):
    def __init__(self, context: AppContext):
        super().__init__()
        self.context = context
        self.title("EOL Tester")
        self.minsize(1180, 700)
        width, height = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(width, 1900)}x{min(height - 80, 1000)}+0+0")
        theme.setup(self)
        self._screen: Screen | None = None
        self.login: tk.Misc | None = None  # the login page, while a screen waits for it
        self.bind("<F11>", lambda _: self.show_full_screen(not self.attributes("-fullscreen")))

        header = ttk.Frame(self, style="Header.TFrame", padding=(14, 6))
        header.pack(fill="x")
        header.columnconfigure(1, weight=1)
        self._logo = load_image(self, "logo.png", 120, 44)
        ttk.Label(header, image=self._logo, style="Header.TLabel").grid(row=0, column=0)
        self._title = ttk.Label(header, style="Header.TLabel", anchor="center")
        self._title.grid(row=0, column=1, sticky="ew")
        self._machine = ttk.Label(header, style="Machine.TLabel")
        self._machine.grid(row=0, column=2)
        tk.Frame(self, background=theme.BRAND, height=3).pack(fill="x")

        ttk.Label(self, text=FOOTER, style="Footer.TLabel", anchor="center", padding=5).pack(
            side="bottom", fill="x"
        )
        self.content = ttk.Frame(self)
        self.content.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def show_full_screen(self, on: bool = True) -> None:
        self.attributes("-fullscreen", on)

    def show(self, screen_class: type[Screen]) -> None:
        if self._screen:
            if not self._screen.can_leave():
                return
            self._screen.destroy()
            self._screen = None
        suffix = "   ·   SIMULATION" if self.context.simulated else ""
        self._title.configure(text=(screen_class.title or "EOL (END OF LINE) TESTER") + suffix)
        self._machine.configure(text=self.context.config.machine_id)
        try:
            self._screen = screen_class(self)
            self._screen.pack(fill="both", expand=True)
            self.update_idletasks()
            self._screen.on_show()
        except Exception:
            # Without the database, for example. A half-built screen may have no way back.
            if screen_class.has_way_back:
                self.after_idle(self.show_home)
            raise

    def show_home(self) -> None:
        from .home import HomeScreen

        self.show(HomeScreen)

    def close(self) -> None:
        if self.login is not None:  # let the screen behind it finish first
            self.login.destroy()
            self.after(100, self.close)
            return
        if self._screen is None or self._screen.can_leave():
            self.destroy()

    def report_callback_exception(self, kind, error, trace) -> None:
        """Tell the operator about unexpected errors instead of failing silently."""
        traceback.print_exception(kind, error, trace)
        title = "Database error" if isinstance(error, db.Error) else "Unexpected error"
        messagebox.showerror(title, str(error) or kind.__name__, parent=self)


def add_back_button(screen: Screen, parent: tk.Misc) -> ttk.Button:
    return ttk.Button(parent, text="‹ Main menu", command=screen.app.show_home)
