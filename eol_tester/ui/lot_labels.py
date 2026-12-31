from __future__ import annotations

from datetime import date
from tkinter import messagebox, ttk

from .. import labels
from ..domain import LotLabel, LotSettings
from ..printing import PrintError
from ..station_files import StationFileError
from .app import App, PageBar, Screen
from .login import ask_login
from .widgets import Card, Column, DateField, Table, confirm, labelled, set_enabled


class LotLabelsScreen(Screen):
    title = "Lot labels"
    about = "Set how many cables make a lot, and print a lot label again."

    def __init__(self, app: App):
        super().__init__(app)
        self._lots: list[LotLabel] = []

    def on_show(self) -> None:
        self._user = ask_login(self, self.context.employees, "to open Lot labels")
        if self._user is None:
            self.app.after_idle(self.app.show_home)
            return
        PageBar(self)
        self._build_settings()
        self._build_reprint()
        self._load_parts()

    def _record(self, action: str, description: str, part: str) -> None:
        self.context.actions.add(action, description, employee=self._user, part=part)

    # ----- settings per part -----

    def _build_settings(self) -> None:
        card = Card(self, "Lot size and label", "Choose a part to see its settings.")
        card.pack(fill="x", pady=(0, 12))
        box = card.body
        labelled(box, "Part number", 0, 0)
        self._part = ttk.Combobox(
            box, state="readonly", width=24,
            values=[model.part_number for model in self.context.models.active()],
        )  # fmt: skip
        self._part.grid(row=0, column=1)
        self._part.bind("<<ComboboxSelected>>", lambda _: self._load_settings())
        labelled(box, "Label template", 0, 2)
        self._template = ttk.Combobox(box, state="readonly", width=30)
        self._template.grid(row=0, column=3)
        labelled(box, "Lot size", 0, 4)
        self._size = ttk.Entry(box, width=8)
        self._size.grid(row=0, column=5)
        ttk.Button(box, text="Save", style="Primary.TButton", command=self._save_settings).grid(
            row=0, column=6, padx=14
        )
        try:
            self._template.configure(values=self.context.files.lot_label_templates())
        except StationFileError as error:
            ttk.Label(box, text=f"{error}.", style="Card.Muted.TLabel").grid(
                row=1, column=0, columnspan=7, sticky="w", padx=8
            )

    def _load_settings(self) -> None:
        settings = self.context.models.lot_settings(self._part.get())
        self._template.set(settings.template if settings else "")
        self._size.delete(0, "end")
        self._size.insert(0, str(settings.lot_size) if settings else "")

    def _save_settings(self) -> None:
        part, template, size = self._part.get(), self._template.get(), self._size.get().strip()
        if not part or not template:
            messagebox.showwarning("Lot label settings", "Select a part and a template.", parent=self)
            return
        if not size.isdecimal() or int(size) == 0:
            messagebox.showwarning("Lot label settings", "The lot size must be a whole number above 0.", parent=self)
            return
        try:
            self.context.files.template(template)
        except StationFileError as error:
            messagebox.showwarning("Lot label settings", f"{error}.", parent=self)
            return
        old, new = self.context.models.lot_settings(part), LotSettings(template, int(size))
        if old and old != new and not confirm(
            "Lot label settings",
            f"Do you want to change the lots of part {part}?\n\n"
            f"Lot size: {old.lot_size} → {new.lot_size}\nTemplate: {old.template} → {new.template}",
            parent=self,
        ):
            return
        self.context.models.save_lot_settings(part, new)
        if old != new:
            before = f"{old.lot_size} with {old.template} → " if old else ""
            self._record("LOT_SIZE_CHANGED", f"{before}{new.lot_size} with {new.template}", part)
        messagebox.showinfo("Lot label settings", f"Settings for {part} are saved.", parent=self)

    # ----- finding and reprinting -----

    def _build_reprint(self) -> None:
        card = Card(self, "Closed lots", "Click a lot to print its label again. Lots in red have not been printed.")
        card.pack(fill="both", expand=True)
        box = card.body
        search = ttk.Frame(box, style="Body.TFrame")
        search.pack(fill="x", pady=(0, 10))
        labelled(search, "Date", 0, 0)
        self._day = DateField(search, date.today(), latest=date.today(), on_change=self._load_parts)
        self._day.grid(row=0, column=1)
        labelled(search, "Part number", 0, 2)
        self._lot_part = ttk.Combobox(search, state="readonly", width=24)
        self._lot_part.grid(row=0, column=3)
        self._lot_part.bind("<<ComboboxSelected>>", lambda _: self._load_lots())
        self._print = ttk.Button(search, text="Print again", style="Primary.TButton", command=self._reprint)
        self._print.grid(row=0, column=4, padx=14)
        self._table = Table(
            box,
            [
                Column("number", "LABEL NUMBER", 100),
                Column("serial", "LOT LABEL SERIAL", 140),
                Column("size", "LOT SIZE", 80),
                Column("first_trace_code", "STARTING TRACEABILITY CODE", 200),
                Column("last_trace_code", "ENDING TRACEABILITY CODE", 200),
                Column("printed", "PRINTED", 80),
                Column("print_time", "LABEL PRINT TIME", 130),
                Column("employee_code", "EMPLOYEE CODE", 110),
            ],
            on_select=lambda _: set_enabled([self._print], True),
            empty="No lots were closed on this day.",
        )
        self._table.pack(fill="both", expand=True)

    def _load_parts(self) -> None:
        parts = self.context.lots.parts_on(self._day.value)
        self._lot_part.configure(values=parts)
        self._lot_part.set(parts[0] if parts else "")
        self._load_lots()

    def _load_lots(self) -> None:
        part = self._lot_part.get()
        self._lots = self.context.lots.for_part(part, self._day.value) if part else []
        rows = [{**vars(lot), "printed": "YES" if lot.is_printed else "NO"} for lot in self._lots]
        self._table.show(rows, tags=lambda _, row: () if row["is_printed"] else ("bad",))
        set_enabled([self._print], False)

    def _reprint(self) -> None:
        lot = self._lots[self._table.selected_index]
        settings = self.context.models.lot_settings(lot.part_number)
        if settings is None:
            messagebox.showwarning("Print", "No label template is set for this part.", parent=self)
            return
        if lot.is_printed and not confirm(
            "Print again",
            f"The label of lot {lot.number} is already printed.\n\nDo you want a second one? Destroy the first"
            " label, so that the same serial is never used twice.",
            parent=self,
        ):
            return
        try:
            data = labels.lot_label(self.context.files.template(settings.template), lot)
            self.context.printer.send(self.context.config.lot_printer, data)
        except (StationFileError, PrintError) as error:
            messagebox.showerror("Print", f"The label did not print: {error}", parent=self)
            return
        self.context.lots.mark_printed(lot)
        self._record("LOT_LABEL_PRINTED", f"Lot {lot.number} of {self._day.value}", lot.part_number)
        self._load_lots()
