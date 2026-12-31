"""The login history, and the picture of the main menu."""

from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageOps

from ..data.actions import LOGIN, REFUSED
from ..db import Row
from . import home_picture, theme
from .app import App, PageBar, Screen
from .login import ask_login
from .widgets import Card, Column, DateField, Table, Totals, confirm, frame_photo, labelled, set_enabled

ALL = "ALL"
SHOWN = {ALL: None, "LOGINS": True, "CHANGES AND TESTS": False}
DAYS = 7  # shown at first
PREVIEW = 200, 112
PICTURES = "*.jpg *.jpeg *.png *.bmp *.webp *.gif"


class AppSettingsScreen(Screen):
    title = "App settings"
    about = "See who logged in and what they did, and choose the picture of the main menu."

    def __init__(self, app: App):
        super().__init__(app)
        self._rows: list[Row] = []

    def on_show(self) -> None:
        self._user = ask_login(self, self.context.employees, "to open App settings")
        if self._user is None:
            self.app.after_idle(self.app.show_home)
            return
        bar = PageBar(self)
        self._totals = Totals(bar)
        self._totals.pack(side="right")
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 12))
        self._build_search(top)
        self._build_picture(top)
        self._build_history()
        self._search()

    # ----- the picture of the main menu -----

    def _build_picture(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Home picture", "Beside the buttons of the main menu.")
        card.pack(side="left", fill="y")
        frame = tk.Frame(
            card.body, width=PREVIEW[0] + 2, height=PREVIEW[1] + 2, background=theme.SURFACE,
            highlightthickness=1, highlightbackground=theme.LINE,
        )  # fmt: skip
        frame.pack(side="left")
        frame.pack_propagate(False)
        self._preview = tk.Label(frame, background=theme.SURFACE, borderwidth=0, padx=0, pady=0)
        self._preview.pack(expand=True)
        buttons = ttk.Frame(card.body, style="Body.TFrame")
        buttons.pack(side="left", padx=(14, 0))
        ttk.Button(buttons, text="Choose picture…", command=self._choose_picture).pack(fill="x")
        self._original = ttk.Button(buttons, text="Use the original", command=self._use_original)
        self._original.pack(fill="x", pady=(8, 0))
        self._show_picture()

    def _show_picture(self) -> None:
        config = self.context.config
        self._photo = frame_photo(self, ImageOps.contain(home_picture.load(config), PREVIEW))
        self._preview.configure(image=self._photo)
        set_enabled([self._original], home_picture.version(config) != 0)

    def _choose_picture(self) -> None:
        chosen = filedialog.askopenfilename(
            parent=self, title="Picture of the main menu", filetypes=[("Pictures", PICTURES), ("All files", "*.*")]
        )
        if not chosen:
            return
        try:
            home_picture.choose(self.context.config, Path(chosen))
        except ValueError as error:
            messagebox.showwarning("Home picture", str(error), parent=self)
            return
        except OSError as error:
            messagebox.showerror("Home picture", f"The picture could not be saved.\n\n{error}", parent=self)
            return
        self._picture_changed("HOME_PICTURE_CHANGED", Path(chosen).name)

    def _use_original(self) -> None:
        if not confirm(
            "Home picture",
            "Do you want the original picture back?\n\nThis station's copy of the chosen picture is deleted.",
            parent=self,
        ):
            return
        try:
            home_picture.use_original(self.context.config)
        except OSError as error:
            messagebox.showerror("Home picture", f"The picture could not be deleted.\n\n{error}", parent=self)
            return
        self._picture_changed("HOME_PICTURE_CHANGED", "The original")

    def _picture_changed(self, action: str, description: str) -> None:
        self.context.actions.add(action, description, employee=self._user)
        self._show_picture()
        self._search()

    # ----- the login history -----

    def _build_search(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Login history", "Who logged in, and what they changed or tested.")
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))
        box = card.body
        today = date.today()
        labelled(box, "Start date", 0, 0)
        self._start = DateField(box, today - timedelta(days=DAYS - 1), latest=today)
        self._start.grid(row=0, column=1)
        labelled(box, "End date", 1, 0)
        self._end = DateField(box, today, latest=today)
        self._end.grid(row=1, column=1)
        labelled(box, "Employee", 0, 2)
        self._employee = ttk.Combobox(
            box, state="readonly", width=20, values=[ALL, *self.context.actions.employees()]
        )
        self._employee.grid(row=0, column=3)
        labelled(box, "Show", 1, 2)
        self._kind = ttk.Combobox(box, state="readonly", width=20, values=list(SHOWN))
        self._kind.grid(row=1, column=3)
        for choice in (self._employee, self._kind):
            choice.set(ALL)
        ttk.Button(box, text="Search", style="Primary.TButton", command=self._search).grid(
            row=1, column=4, padx=(14, 0)
        )

    def _build_history(self) -> None:
        self._details = ttk.Label(self, style="Muted.TLabel", anchor="w", justify="left")
        self._details.pack(side="bottom", fill="x", pady=(8, 0))
        self._details.bind("<Configure>", lambda event: self._details.configure(wraplength=event.width))
        self._table = Table(
            self,
            [
                Column("OL_DATETIME", "DATE AND TIME", 150),
                Column("OL_EMPLOYEE_CODE", "EMPLOYEE CODE", 110),
                Column("NAME", "NAME", 140, "w"),
                Column("ACTION", "ACTION", 215, "w"),
                Column("OL_PART_NUMBER", "PART NUMBER", 120),
                Column("OL_DESCRIPTION", "DETAILS", 395, "w"),
            ],
            on_select=self._show_details,
            empty="Nothing was recorded in this period.\nChoose other dates, and click Search.",
        )
        self._table.pack(fill="both", expand=True)

    def _search(self) -> None:
        if self._end.value < self._start.value:
            messagebox.showwarning("Search", "The end date is before the start date.", parent=self)
            return
        employee = self._employee.get()
        rows = self.context.actions.between(
            self._start.value,
            self._end.value,
            employee=None if employee == ALL else employee,
            logins=SHOWN[self._kind.get()],
        )
        self._rows = [{**row, "ACTION": row["OL_ACTION"].replace("_", " ")} for row in rows]
        self._table.show(
            self._rows,
            tags=lambda index, row: ("bad",) if row["OL_ACTION"] == REFUSED else ("stripe",) if index % 2 else (),
        )
        done = [row["OL_ACTION"] for row in rows]
        self._totals.show(
            ("Logins", done.count(LOGIN), theme.GOOD),
            ("Refused", done.count(REFUSED), theme.BAD),
            ("Other actions", len(done) - done.count(LOGIN) - done.count(REFUSED), theme.INK),
        )
        self._details.configure(text="Click a line to read all of its details here.")

    def _show_details(self, index: int) -> None:
        row = self._rows[index]
        who = f"{row['OL_EMPLOYEE_CODE'] or 'Without a login'}  {row['NAME']}".strip()
        parts = f"{row['OL_DATETIME']}", who, row["ACTION"], row["OL_PART_NUMBER"], row["OL_DESCRIPTION"]
        self._details.configure(text="   ".join(part for part in parts if part))
