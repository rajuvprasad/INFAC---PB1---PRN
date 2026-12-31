from __future__ import annotations

import threading
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from .. import db, reports
from . import theme
from .app import App, Screen, load_image


class HomeScreen(Screen):
    has_way_back = False  # this is the main menu
    has_borders = True
    _start_checks_done = False
    _copy_problem = ""  # why the old records were not copied to the archive folders

    def __init__(self, app: App):
        super().__init__(app)
        ready = self.context.config.is_station_ready
        tiles = ttk.Frame(self)
        tiles.pack(pady=(6, 14))
        for column, (text, command, needs_setup) in enumerate(
            (
                ("Test", self._open_test, True),
                ("Work data", self._open_work_data, True),
                ("Lot labels", self._open_lot_labels, False),
                ("Model settings", self._open_model_settings, True),
                ("Vision settings", self._open_vision_settings, True),
                ("Port settings", self._open_ports, True),
                ("Admin", self._open_admin, False),
                ("User manual", self._open_manual, False),
                ("Support", self._show_support, False),
                ("Exit", self.app.close, False),
            )
        ):
            style = "Primary.TButton" if text == "Test" else "TButton"
            tile = ttk.Button(tiles, text=text, command=command, style=style, padding=(14, 16))
            tile.grid(row=0, column=column, padx=4)
            if needs_setup and not ready:
                tile.state(["disabled"])
        if not ready:
            ttk.Label(
                self,
                text="Set the machine ID and both archive folders in Admin to unlock testing.",
                style="Bold.TLabel",
            ).pack(pady=(0, 10))
        self._picture = load_image(self, "welcome.jpg", 1000, 470)
        self._notice = ttk.Label(self, style="Bold.TLabel", foreground=theme.BAD, wraplength=1000, justify="center")
        self._welcome = ttk.Label(self, image=self._picture)
        self._welcome.pack(expand=True)

    def on_show(self) -> None:
        self._watch_copy()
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
        self._notice.pack(pady=(0, 10), before=self._welcome)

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
        window = tk.Toplevel(self)
        window.title("Support")
        window.transient(self.app)
        window.resizable(False, False)
        window.picture = load_image(window, "support.jpg", 574, 290)
        ttk.Label(window, image=window.picture).pack(padx=16, pady=16)
