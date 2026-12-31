from __future__ import annotations

import threading
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from .. import db, reports
from . import theme
from .app import App, Screen, load_image
from .widgets import Tile


class HomeScreen(Screen):
    has_way_back = False  # this is the main menu
    has_borders = True
    _start_checks_done = False
    _copy_problem = ""  # why the old records were not copied to the archive folders

    def __init__(self, app: App):
        super().__init__(app)
        self._was_ready = ready = self.context.config.is_station_ready
        self._notice = ttk.Label(self, style="Bold.TLabel", foreground=theme.BAD, wraplength=1000, justify="center")
        if not ready:
            tk.Label(
                self,
                text="Set the machine ID and both archive folders in Admin to unlock testing.",
                background=theme.BAND, foreground=theme.INK, font="EolBold", pady=9,
            ).pack(fill="x", pady=(0, 10))  # fmt: skip
        self._body = ttk.Frame(self)
        self._body.pack(expand=True, fill="both")
        self._body.rowconfigure((0, 2), weight=1)  # the tiles stay in the middle of a high window
        self._body.columnconfigure(1, weight=1)

        tiles = ttk.Frame(self._body)
        tiles.grid(row=1, column=0, sticky="nsew")
        tiles.columnconfigure((0, 1, 2), weight=1, uniform="tile", minsize=196)
        tiles.rowconfigure(0, minsize=104)
        tiles.rowconfigure((1, 2, 3), weight=1, uniform="tile", minsize=136)
        self._tiles: dict[str, Tile] = {}
        for position, (name, about, command, needs_setup) in enumerate(
            (
                ("Test", "Test cables, and print their labels", self._open_test, True),
                ("Work data", "Search and export the results", self._open_work_data, True),
                ("Lot labels", "Lot size, and printing a label again", self._open_lot_labels, False),
                ("User manual", "How to work with this machine", self._open_manual, False),
                ("Model settings", "Parts, limits and pictures", self._open_model_settings, True),
                ("Vision settings", "Cameras, and teaching the parts", self._open_vision_settings, True),
                ("Port settings", "Machine and printer connections", self._open_ports, True),
                ("Admin", "This station and its employees", self._open_admin, False),
                ("Support", "Whom to call for help", self._show_support, False),
                ("Exit", "Close the application", self.app.close, False),
            )
        ):
            tile = Tile(tiles, name, about, command, is_main=position == 0)
            if position == 0:
                tile.grid(row=0, column=0, columnspan=3, sticky="nsew", padx=5, pady=5)
            else:
                row, column = divmod(position - 1, 3)
                tile.grid(row=row + 1, column=column, sticky="nsew", padx=5, pady=5)
            tile.set_enabled(ready or not needs_setup)
            self._tiles[name] = tile

        self._welcome = tk.Label(self._body, background=theme.BACKGROUND, borderwidth=0)
        self._welcome.grid(row=0, rowspan=3, column=1, sticky="nsew", padx=(20, 0))
        self._welcome.bind("<Configure>", self._fit_picture)
        self._watch_copy()

    def can_return(self) -> bool:
        return self._was_ready == self.context.config.is_station_ready

    def _fit_picture(self, event: tk.Event) -> None:
        """The picture takes the space beside the tiles."""
        room = min(event.width, 1280) // 20 * 20, min(event.height, 718) // 20 * 20
        if room != getattr(self, "_room", None) and min(room) > 100:
            self._room = room
            self._picture = load_image(self, "welcome.jpg", *room)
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

    def _open_manual(self) -> None:
        from .manual import ManualScreen

        self.app.show(ManualScreen)

    def _show_support(self) -> None:
        window = tk.Toplevel(self, background=theme.SURFACE)
        window.withdraw()  # until it is in its place
        window.title("Support")
        window.transient(self.app)
        window.resizable(False, False)
        window.picture = load_image(window, "support.jpg", 574, 290)
        tk.Label(window, image=window.picture, borderwidth=0).pack(padx=20, pady=(20, 12))
        tk.Frame(window, background=theme.LINE, height=1).pack(fill="x")
        close = ttk.Button(window, text="Close", command=window.destroy)
        close.pack(side="right", padx=20, pady=12)
        for key in ("<Escape>", "<Return>"):
            window.bind(key, lambda _: window.destroy())
        window.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - window.winfo_reqwidth()) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - window.winfo_reqheight()) // 3
        window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        window.deiconify()
        window.grab_set()
        close.focus_set()
