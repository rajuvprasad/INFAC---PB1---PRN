from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..data.tests import ReportFilter
from ..db import Error, Row
from ..reports import REPORT_COLUMNS, archive_and_delete, write_csv
from .app import App, Screen, add_back_button
from .login import ask_login
from .pictures import PicturePanel
from .widgets import Column, DateField, Table, confirm, labelled

ALL = "ALL"
RETENTION_DAYS = ("60", "90", "120")
WIDE = {"TD_TRACEABILITY_CODE": 160, "TD_DATETIME": 165, "TD_PART_NUMBER": 120}


class WorkDataScreen(Screen):
    title = "Work data"

    def __init__(self, app: App):
        super().__init__(app)
        self._rows: list[Row] = []
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        add_back_button(self, bar).pack(side="left")
        self._count = ttk.Label(bar, style="Bold.TLabel")
        self._count.pack(side="right")

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 10))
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
        )
        self._table.grid(row=0, column=0, sticky="nsew")
        self._pictures = PicturePanel(results)

    def on_show(self) -> None:
        self._search()
        self._show_archive_summary()

    # ----- search and export -----

    def _build_search(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="SEARCH", padding=12)
        box.pack(side="left", fill="both", expand=True, padx=(0, 10))
        today = date.today()
        labelled(box, "Start date", 0, 0)
        self._start = DateField(box, today, latest=today)
        self._start.grid(row=0, column=1)
        labelled(box, "End date", 1, 0)
        self._end = DateField(box, today, latest=today)
        self._end.grid(row=1, column=1)
        labelled(box, "Part number", 0, 2)
        self._part = ttk.Combobox(
            box, state="readonly", width=20, values=[ALL, *self.context.models.part_numbers()]
        )
        self._part.grid(row=0, column=3)
        self._part.bind("<<ComboboxSelected>>", lambda _: self._show_part_status())
        labelled(box, "Test result", 1, 2)
        self._result = ttk.Combobox(box, state="readonly", width=20, values=[ALL, "OK", "NG"])
        self._result.grid(row=1, column=3)
        labelled(box, "Part status", 0, 4)
        self._status = ttk.Combobox(box, state="readonly", width=12, values=[ALL, "ACTIVE", "INACTIVE"])
        self._status.grid(row=0, column=5)
        for choice in (self._part, self._result, self._status):
            choice.set(ALL)
        buttons = ttk.Frame(box)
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
        self._table.show({"NO": n, **row} for n, row in enumerate(self._rows, start=1))
        self._count.configure(text=f"{len(self._rows):,} records")
        self._pictures.grid_remove()

    def _show_pictures(self, index: int) -> None:
        """What the cameras saw. The panel only takes its space once there is something to show."""
        row = self._rows[index]
        pictures = self.context.records.pictures(row["ID"])
        if pictures or self._pictures.winfo_ismapped():
            self._pictures.show(row["TD_TRACEABILITY_CODE"] or f"Cable {index + 1}", pictures)
            self._pictures.grid(row=0, column=1, sticky="ns")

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
        box = ttk.LabelFrame(parent, text="ARCHIVE (ADMIN ONLY)", padding=12)
        box.pack(side="left", fill="y")
        labelled(box, "Keep the last (days)", 0)
        self._days = ttk.Combobox(box, state="readonly", width=6, values=RETENTION_DAYS)
        self._days.set(RETENTION_DAYS[0])
        self._days.grid(row=0, column=1, sticky="w")
        self._days.bind("<<ComboboxSelected>>", lambda _: self._show_archive_summary())
        self._archive = ttk.Button(box, text="Archive…", command=self._archive_records)
        self._archive.grid(row=0, column=2, padx=(12, 0))
        self._summary = ttk.Label(box, style="Muted.TLabel", justify="left")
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
        if ask_login(self, self.context.employees, "to archive old records") is None:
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
        messagebox.showinfo("Archive", f"{deleted:,} records were archived to\n{path}", parent=self)
        self._search()
        self._show_archive_summary()
