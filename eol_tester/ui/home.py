from __future__ import annotations

import threading
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from PIL import ImageOps

from .. import db, reports
from . import home_picture, theme
from .app import App, Screen
from .widgets import Tile, frame_photo

GAP = 5  # around every button, and above and below the picture
BESIDE = 20  # between the buttons and the picture
LINE = 1  # around the picture


class HomeScreen(Screen):
    has_way_back = False  # this is the main menu
    has_borders = True
    _start_checks_done = False
    _copy_problem = ""  # why the old records were not copied to the archive folders

    def __init__(self, app: App):
        super().__init__(app)
        ready = self.context.config.is_station_ready
        self._made_for = self._state()
        self._notice = ttk.Label(self, style="Bold.TLabel", foreground=theme.BAD, wraplength=1000, justify="center")
        if not ready:
            tk.Label(
                self,
                text="Set the machine ID and both archive folders in Admin to unlock testing.",
                background=theme.BAND, foreground=theme.INK, font="EolBold", pady=9,
            ).pack(fill="x", pady=(0, 10))  # fmt: skip
        self._body = ttk.Frame(self)
        self._body.pack(expand=True, fill="both")
        self._body.rowconfigure((0, 2), weight=1)  # the menu stays in the middle of a high window
        self._body.columnconfigure(1, weight=1)

        self._menu = tiles = ttk.Frame(self._body)
        tiles.grid(row=1, column=0, sticky="nsew")
        tiles.columnconfigure((0, 1, 2), weight=1, uniform="tile", minsize=196)
        tiles.rowconfigure((0, 1, 2, 3), weight=1, uniform="tile", minsize=130)
        self._tiles: dict[str, Tile] = {}
        for position, (name, about, command, needs_setup) in enumerate(
            (
                ("Test", "Test cables, and print their labels", self._open_test, True),
                ("Work data", "Search and export the results", self._open_work_data, True),
                ("Lot labels", "Lot size, and printing a label again", self._open_lot_labels, False),
                ("User manual", "How to work with this machine", self._open_manual, False),
                ("Support", "Whom to call for help", self._open_support, False),
                ("Model settings", "Parts, limits and pictures", self._open_model_settings, True),
                ("Vision settings", "Cameras, and teaching the parts", self._open_vision_settings, True),
                ("Port settings", "Machine and printer connections", self._open_ports, True),
                ("Admin", "This station and its employees", self._open_admin, False),
                ("App settings", "Login history, and the picture here", self._open_app_settings, False),
                ("Exit", "Close the application", self.app.close, False),
            )
        ):
            tile = Tile(tiles, name, about, command, is_main=position == 0)
            if position == 0:
                tile.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=GAP, pady=GAP)
            else:
                row, column = divmod(position + 1, 3)
                tile.grid(row=row, column=column, sticky="nsew", padx=GAP, pady=GAP)
            tile.set_enabled(ready or not needs_setup)
            self._tiles[name] = tile

        self._image = home_picture.load(self.context.config)
        self._frame = tk.Frame(
            self._body, background=theme.SURFACE, highlightthickness=LINE, highlightbackground=theme.LINE
        )
        self._frame.grid(row=1, column=1, sticky="nsew", padx=(BESIDE, 0), pady=GAP)
        self._frame.pack_propagate(False)
        self._welcome = tk.Label(self._frame, background=theme.SURFACE, borderwidth=0, padx=0, pady=0)
        self._welcome.pack(fill="both", expand=True)
        self._body.bind("<Configure>", self._fit_height)
        self._welcome.bind("<Configure>", self._fit_picture)
        self._watch_copy()

    def _state(self) -> tuple:
        """What the menu has to be made again for."""
        return self.context.config.is_station_ready, home_picture.version(self.context.config)

    def can_return(self) -> bool:
        return self._made_for == self._state()

    def _fit_height(self, event: tk.Event) -> None:
        """The buttons and the frame of the picture are equally high: what the picture needs in the full
        width beside the buttons, but never less than the buttons need."""
        width = event.width - self._menu.winfo_reqwidth() - BESIDE - 2 * LINE
        height = round(width * self._image.height / self._image.width) + 2 * LINE + 2 * GAP
        self._body.rowconfigure(1, minsize=max(min(height, event.height), 0))

    def _fit_picture(self, event: tk.Event) -> None:
        """All of the picture is shown, in the middle of its frame."""
        if min(event.width, event.height) > 10:
            self._picture = frame_photo(self, ImageOps.contain(self._image, (event.width, event.height)))
            self._welcome.configure(image=self._picture)

    def on_show(self) -> None:
        if HomeScreen._start_checks_done:
            return
        try:
            self._check_clock()
            HomeScreen._start_checks_done = True
        except db.Error as error:
            messagebox.showerror(
                "Database",
                f"Cannot reach the MySQL database.\n\n{error}\n\n"
                f"{self.context.config.database_hint}\n"
                "On a new installation, run: python db.py",
                parent=self,
            )
            return
        if self.context.config.is_station_ready:
            threading.Thread(target=self._copy_old_records, daemon=True).start()

    def _check_clock(self) -> None:
        days = self.context.records.days_since_last_test(date.today())
        if days is None:
            return
        if days < 0:
            messagebox.showerror(
                "System date",
                "The system date is earlier than the last test. Please consult the Line Supervisor"
                " and Line Quality Incharge. The application will close now.",
                parent=self,
            )
            self.app.after_idle(self.app.destroy)
        elif days > 2:
            messagebox.showwarning(
                "Last test",
                f"The last test was {days} days ago. Please consult the Line Supervisor and Line"
                " Quality Incharge before you proceed with testing.",
                parent=self,
            )

    def _copy_old_records(self) -> None:
        # Runs beside the screen; a failed copy is retried at the next start.
        try:
            reports.copy_old_records(self.context.records, self.context.config, date.today())
        except (db.Error, OSError) as error:
            HomeScreen._copy_problem = str(error)

    def _watch_copy(self) -> None:
        if not self.winfo_exists():
            return
        if not HomeScreen._copy_problem:
            self.app.after(1000, self._watch_copy)
            return
        self._notice.configure(
            text="The old records were not copied to the archive folders. They are still in the database, and the"
            f" copy is tried again at the next start. Check the folders in Admin.\n{HomeScreen._copy_problem}"
        )
        self._notice.pack(pady=(0, 10), before=self._body)

    # ----- navigation -----

    def _open_test(self) -> None:
        from .test_console import TestScreen

        self.app.show(TestScreen)

    def _open_work_data(self) -> None:
        from .work_data import WorkDataScreen

        self.app.show(WorkDataScreen)

    def _open_lot_labels(self) -> None:
        from .lot_labels import LotLabelsScreen

        self.app.show(LotLabelsScreen)

    def _open_model_settings(self) -> None:
        from .model_settings import ModelSettingsScreen

        self.app.show(ModelSettingsScreen)

    def _open_vision_settings(self) -> None:
        try:
            from .vision.page import VisionSettingsScreen
        except ImportError as error:
            messagebox.showerror(
                "Vision settings",
                f"The cameras need packages that are not installed ({error}).\n\n"
                "Install them with: pip install -r requirements.txt",
                parent=self,
            )
            return
        self.app.show(VisionSettingsScreen)

    def _open_ports(self) -> None:
        from .port_settings import PortSettingsScreen

        self.app.show(PortSettingsScreen)

    def _open_admin(self) -> None:
        from .admin import AdminScreen

        self.app.show(AdminScreen)

    def _open_app_settings(self) -> None:
        from .app_settings import AppSettingsScreen

        self.app.show(AppSettingsScreen)

    def _open_manual(self) -> None:
        from .manual import ManualScreen

        self.app.show(ManualScreen)

    def _open_support(self) -> None:
        from .support import SupportScreen

        self.app.show(SupportScreen)
