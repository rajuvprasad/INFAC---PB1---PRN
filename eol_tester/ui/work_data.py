from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..data.tests import ReportFilter
from ..db import Error, Row
from ..reports import REPORT_COLUMNS, archive_and_delete, write_csv
from . import theme
from .app import App, PageBar, Screen
from .login import ask_login
from .pictures import PicturePanel
from .widgets import Card, Column, DateField, Table, Totals, confirm, labelled

ALL = "ALL"
RETENTION_DAYS = ("60", "90", "120")
WIDE = {"TD_TRACEABILITY_CODE": 160, "TD_DATETIME": 165, "TD_PART_NUMBER": 120}


class WorkDataScreen(Screen):
    title = "Work data"
    about = "Search the test results, export them, and archive old ones."

    def __init__(self, app: App):
        super().__init__(app)
        self._rows: list[Row] = []
        bar = PageBar(self)
        self._totals = Totals(bar)
        self._totals.pack(side="right")

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 12))
        self._build_search(top)
        self._build_archive(top)
        results = ttk.Frame(self)
        results.pack(fill="both", expand=True)
        results.rowconfigure(0, weight=1)
        results.columnconfigure(0, weight=1)
        self._table = Table(
            results,
            [Column("NO", "NO", 50)]
            + [Column(key, title, WIDE.get(key, 75)) for key, title in REPORT_COLUMNS.items()],
            on_select=self._show_pictures,
            horizontal=True,
            empty="No cables were tested in this period.\nChoose other dates or another part, and click Search.",
        )
        self._table.grid(row=0, column=0, sticky="nsew")
        self._pictures = PicturePanel(results)
        self._pictures.grid(row=0, column=1, sticky="ns")

    def on_show(self) -> None:
        self._search()
        self._show_archive_summary()

    # ----- search and export -----

    def _build_search(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Search")
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))
        box = card.body
        today = date.today()
        labelled(box, "Start date", 0, 0)
        self._start = DateField(box, today, latest=today)
        self._start.grid(row=0, column=1)
        labelled(box, "End date", 1, 0)
        self._end = DateField(box, today, latest=today)
        self._end.grid(row=1, column=1)
        labelled(box, "Part number", 0, 2)
        self._part = ttk.Combobox(
            box, state="readonly", width=17, values=[ALL, *self.context.models.part_numbers()]
        )
        self._part.grid(row=0, column=3)
        self._part.bind("<<ComboboxSelected>>", lambda _: self._show_part_status())
        labelled(box, "Test result", 1, 2)
        self._result = ttk.Combobox(box, state="readonly", width=17, values=[ALL, "OK", "NG"])
        self._result.grid(row=1, column=3)
        labelled(box, "Part status", 0, 4)
        self._status = ttk.Combobox(box, state="readonly", width=11, values=[ALL, "ACTIVE", "INACTIVE"])
        self._status.grid(row=0, column=5)
        for choice in (self._part, self._result, self._status):
            choice.set(ALL)
        buttons = ttk.Frame(box, style="Body.TFrame")
        buttons.grid(row=1, column=4, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Export CSV", command=self._export).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Search", style="Primary.TButton", command=self._search).pack(side="right")

    def _show_part_status(self) -> None:
        """A single part has one status, so there is nothing to choose then."""
        part = self._part.get()
        self._status.state(["!disabled"])
        if part == ALL:
            self._status.set(ALL)
        else:
            self._status.set("ACTIVE" if self.context.models.is_active(part) else "INACTIVE")
            self._status.state(["disabled"])

    def _search(self) -> None:
        if self._end.value < self._start.value:
            messagebox.showwarning("Search", "The end date is before the start date.", parent=self)
            return
        part, result, status = self._part.get(), self._result.get(), self._status.get()
        self._rows = self.context.records.report(
            ReportFilter(
                start=self._start.value,
                end=self._end.value,
                part_number=None if part == ALL else part,
                result=None if result == ALL else result,
                part_active=None if status == ALL else status == "ACTIVE",
            )
        )
        self._show_rows()

    def _show_rows(self) -> None:
        self._table.show(
            ({"NO": n, **row} for n, row in enumerate(self._rows, start=1)),
            tags=lambda index, row: ("bad",) if row["TD_OVERALL_STATUS"] == "NG" else ("stripe",) if index % 2 else (),
        )
        bad = sum(row["TD_OVERALL_STATUS"] == "NG" for row in self._rows)
        good = len(self._rows) - bad
        share = f"{good / len(self._rows):.1%}" if self._rows else 0
        self._totals.show(
            ("Tested", f"{len(self._rows):,}" if self._rows else 0, theme.INK),
            ("OK", good, theme.GOOD),
            ("NG", bad, theme.BAD),
            ("Share OK", share, theme.INK),
        )
        self._pictures.clear()

    def _show_pictures(self, index: int) -> None:
        """What the cameras saw of this cable, and their verdicts."""
        row = self._rows[index]
        self._pictures.show(
            f"No {index + 1}   {row['TD_TRACEABILITY_CODE'] or row['TD_OVERALL_STATUS']}",
            {camera: row[camera] for camera in PicturePanel.CAMERAS},
            self.context.records.pictures(row["ID"]),
        )

    def _export(self) -> None:
        if not self._rows:
            messagebox.showinfo("Export", "There is no data to export.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV file", "*.csv")],
            initialfile=f"Report_{datetime.now():%Y%m%d_%H%M%S}.csv",
        )
        if not path:
            return
        try:
            write_csv(Path(path), self._rows)
        except OSError as error:
            messagebox.showerror("Export", f"The file could not be written: {error}", parent=self)
        else:
            messagebox.showinfo("Export", f"{len(self._rows):,} records exported.", parent=self)

    # ----- archive -----

    def _build_archive(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Archive", "Asks for a login.")
        card.pack(side="left", fill="y")
        box = card.body
        labelled(box, "Keep the last (days)", 0)
        self._days = ttk.Combobox(box, state="readonly", width=6, values=RETENTION_DAYS)
        self._days.set(RETENTION_DAYS[0])
        self._days.grid(row=0, column=1, sticky="w")
        self._days.bind("<<ComboboxSelected>>", lambda _: self._show_archive_summary())
        self._archive = ttk.Button(box, text="Archive…", command=self._archive_records)
        self._archive.grid(row=0, column=2, padx=(12, 0))
        self._summary = ttk.Label(box, style="Card.Muted.TLabel", justify="left")
        self._summary.grid(row=1, column=0, columnspan=3, sticky="w", padx=8)

    def _show_archive_summary(self) -> None:
        days, today = int(self._days.get()), date.today()
        total, oldest = self.context.records.totals()
        count = self.context.records.count_older_than(days, today)
        self._summary.configure(
            text=f"{count:,} of {total:,} records are dated {today - timedelta(days=days)} or earlier."
            f"\nOldest record: {oldest or 'none'}"
        )
        self._archive.state(["!disabled" if count else "disabled"])

    def _archive_records(self) -> None:
        user = ask_login(self, self.context.employees, "to archive old records")
        if user is None:
            return
        days, today = int(self._days.get()), date.today()
        count = self.context.records.count_older_than(days, today)
        folder = Path.home() / "Desktop" / "Archive Data"
        if not confirm(
            "Confirm archive",
            f"{count:,} records will be written to a CSV file in\n{folder}\n"
            "and then permanently removed from the database. The camera pictures of these cables"
            " are deleted too, and are not in the file.\n\nDo you want to continue?",
            parent=self,
        ):
            return
        try:
            path, deleted = archive_and_delete(self.context.records, days, today, folder)
        except OSError as error:
            messagebox.showerror(
                "Archive", f"The file could not be written, so nothing was deleted.\n\n{error}", parent=self
            )
            return
        except Error as error:
            messagebox.showerror(
                "Archive",
                f"The records could not be removed from the database.\n\n{error}\n\n"
                f"They are all still there. A new file in {folder} is only a copy.",
                parent=self,
            )
            return
        self.context.actions.add("RECORDS_ARCHIVED", f"{deleted:,} records to {path}", employee=user)
        messagebox.showinfo("Archive", f"{deleted:,} records were archived to\n{path}", parent=self)
        self._search()
        self._show_archive_summary()
