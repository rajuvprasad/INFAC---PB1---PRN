"""The login history: who logged in, and what they did."""

from __future__ import annotations

from datetime import date, timedelta
from tkinter import messagebox, ttk

from ..data.actions import LOGIN, REFUSED
from ..db import Row
from . import theme
from .app import App, PageBar, Screen
from .login import ask_login
from .widgets import Card, Column, DateField, Table, Totals, labelled

ALL = "ALL"
SHOWN = {ALL: None, "LOGINS": True, "CHANGES AND TESTS": False}
DAYS = 7  # shown at first


class AppSettingsScreen(Screen):
    title = "App settings"
    about = "See who logged in, and what they did."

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
        self._build_history()
        self._search()

    # ----- the login history -----

    def _build_search(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Login history", "Who logged in, and what they changed or tested.")
        card.pack(side="left", fill="both", expand=True)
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
                Column("NAME", "NAME", 150, "w"),
                Column("ACTION", "ACTION", 170, "w"),
                Column("OL_PART_NUMBER", "PART NUMBER", 120),
                Column("OL_DESCRIPTION", "DETAILS", 430, "w"),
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
