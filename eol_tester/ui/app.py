"""The main window: a header, one screen at a time, and a footer."""

from __future__ import annotations

import tkinter as tk
import traceback
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image

from .. import db
from ..context import AppContext
from . import theme
from .curtain import Borders, Curtain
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
    about = ""  # one line on what the page is for
    has_way_back = True  # to the main menu
    has_borders = False  # those of the window, with its title and X; the others fill the screen

    def __init__(self, app: App):
        super().__init__(app.content, padding=12)
        self.app = app
        self.context = app.context

    def on_show(self) -> None:
        """Called every time the screen is shown, once it has its size."""

    def can_return(self) -> bool:
        """Return True to be hidden instead of destroyed, and shown again as it is."""
        return False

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
        self._hidden: dict[type[Screen], Screen] = {}
        self.login: tk.Misc | None = None  # the login page, while a screen waits for it
        self._fills_screen = False
        self.bind("<F11>", lambda _: self._switch_borders())

        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 7))
        header.pack(fill="x")
        self._logo = load_image(self, "logo.png", 120, 44)
        ttk.Label(header, image=self._logo, style="Header.TLabel").pack(side="left")
        tk.Frame(header, background=theme.LINE, width=1, height=30).pack(side="left", padx=18)
        self._title = ttk.Label(header, style="Header.TLabel")
        self._title.pack(side="left")
        self._machine = ttk.Label(header, style="Machine.TLabel")
        self._machine.pack(side="right")
        self._machine_caption = ttk.Label(header, text="Machine", style="Caption.TLabel")
        self._machine_caption.pack(side="right", padx=(0, 8))
        self._clock = ttk.Label(header, style="Caption.TLabel")
        self._clock.pack(side="right", padx=(0, 26))
        self._show_time()
        if context.simulated:
            tk.Label(
                header, text="SIMULATION", background=theme.WARNING, foreground="#ffffff", font="EolHead", padx=10, pady=3
            ).pack(side="right", padx=(0, 22))
        tk.Frame(self, background=theme.BRAND, height=3).pack(fill="x")

        ttk.Label(self, text=FOOTER, style="Footer.TLabel", anchor="center", padding=5).pack(
            side="bottom", fill="x"
        )
        self.content = ttk.Frame(self)
        self.content.pack(fill="both", expand=True)
        self.curtain = Curtain(self, self.content)
        self._borders = Borders(self)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def _show_time(self) -> None:
        """Full screen hides the clock of the system, and every label depends on the date."""
        now = f"{datetime.now():%a %d %b %Y   %H:%M}"
        if self._clock.cget("text") != now:
            self._clock.configure(text=now)
        self.after(1000, self._show_time)

    def fill_screen(self) -> None:
        """From now on use the whole screen. Only screens that has_borders keep the window's."""
        if self._windowingsystem == "x11":
            self.attributes("-zoomed", True)
        else:
            self.state("zoomed")
        self._fills_screen = True

    def _switch_borders(self) -> None:
        self.curtain.close()
        has_borders = not self._borders.are_shown
        self._borders.show(has_borders)
        if self._screen and not self._screen.has_borders:
            self._fills_screen = not has_borders  # the next screens do the same

    def show(self, screen_class: type[Screen]) -> None:
        if self._screen:
            if not self._screen.can_leave():
                return
            self.curtain.close()
            if self._screen.can_return():
                self._screen.pack_forget()
                self._hidden[type(self._screen)] = self._screen
            else:
                self._screen.destroy()
            self._screen = None
        self._title.configure(text=screen_class.title or "End of line tester")
        self._machine.configure(text=self.context.config.machine_id or "not set")
        self._borders.show(screen_class.has_borders or not self._fills_screen)
        hidden = self._hidden.pop(screen_class, None)
        if hidden and not hidden.can_return():
            hidden.destroy()
            hidden = None
        try:
            self._screen = hidden or screen_class(self)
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

    def destroy(self) -> None:
        if self.curtain:
            self.curtain.remove()
            self.curtain = None
        super().destroy()

    def report_callback_exception(self, kind, error, trace) -> None:
        """Tell the operator about unexpected errors instead of failing silently."""
        traceback.print_exception(kind, error, trace)
        title = "Database error" if isinstance(error, db.Error) else "Unexpected error"
        messagebox.showerror(title, str(error) or kind.__name__, parent=self)


class PageBar(ttk.Frame):
    """The top of a page: the way back, what the page is for, and room for its buttons on the right."""

    def __init__(self, screen: Screen):
        super().__init__(screen)
        self.pack(fill="x", pady=(0, 10))
        add_back_button(screen, self).pack(side="left")
        if screen.about:
            ttk.Label(self, text=screen.about, style="Muted.TLabel").pack(side="left", padx=14)


def add_back_button(screen: Screen, parent: tk.Misc) -> ttk.Button:
    return ttk.Button(parent, text="‹ Main menu", command=screen.app.show_home)
