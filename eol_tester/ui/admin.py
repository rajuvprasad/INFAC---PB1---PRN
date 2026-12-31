from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..data.employees import Employee
from .app import App, PageBar, Screen
from .login import ask_login
from .widgets import Card, Column, Table, confirm, labelled, set_enabled


class AdminScreen(Screen):
    title = "Admin"
    about = "Set up this station, and the people who can log in."

    def __init__(self, app: App):
        super().__init__(app)
        self._selected: Employee | None = None
        self._people: list[Employee] = []

    def on_show(self) -> None:
        self._user = ask_login(self, self.context.employees, "to open Admin")
        if self._user is None:
            self.app.after_idle(self.app.show_home)
            return
        self._build_station()
        self._build_employees()
        self._refresh()
        self._edit(None)

    def _record(self, action: str, description: str) -> None:
        self.context.actions.add(action, description, employee=self._user)

    # ----- station -----

    def _build_station(self) -> None:
        PageBar(self)
        card = Card(self, "Station", "Testing is locked until the machine ID and both folders are set.")
        card.pack(fill="x", pady=(0, 10))
        box = card.body
        box.columnconfigure(1, weight=1)
        config = self.context.config

        labelled(box, "Machine ID", 0)
        machine = ttk.Frame(box, style="Body.TFrame")
        machine.grid(row=0, column=1, sticky="w")
        self._machine_id = ttk.Entry(machine, width=8)
        self._machine_id.insert(0, config.machine_id)
        self._machine_id.pack(side="left")
        ttk.Button(machine, text="Set", command=self._save_machine_id).pack(side="left", padx=6)

        self._folders = []
        for number in (1, 2):
            labelled(box, f"Archive folder {number}", number)
            entry = ttk.Entry(box)
            entry.insert(0, getattr(config, f"archive_folder_{number}"))
            entry.state(["readonly"])
            entry.grid(row=number, column=1, sticky="ew", pady=3)
            ttk.Button(box, text="Browse…", command=lambda n=number: self._pick_folder(n)).grid(
                row=number, column=2, padx=(6, 0), sticky="ew"
            )
            self._folders.append(entry)

    def _save_machine_id(self) -> None:
        machine_id = self._machine_id.get().strip().upper()
        if len(machine_id) != 3:
            messagebox.showwarning("Machine ID", "The machine ID must be three characters long.", parent=self)
            return
        current = self.context.config.machine_id
        if current and machine_id != current and not confirm(
            "Machine ID",
            f"Do you really want to change the machine ID from {current} to {machine_id}?\n\n"
            "It is stored with every result, and is part of every new traceability code.",
            parent=self,
        ):
            return
        self.context.config.machine_id = machine_id
        self.context.config.save()
        self._record("MACHINE_ID_CHANGED", f"{current or 'none'} → {machine_id}")
        messagebox.showinfo("Machine ID", f"The machine ID is now {machine_id}.", parent=self)

    def _pick_folder(self, number: int) -> None:
        config = self.context.config
        current = getattr(config, f"archive_folder_{number}")
        chosen = filedialog.askdirectory(parent=self, initialdir=current or str(Path.home()))
        if not chosen:
            return
        if chosen == getattr(config, f"archive_folder_{3 - number}"):
            messagebox.showwarning(
                "Archive folder", "The two archive folders must be different.", parent=self
            )
            return
        setattr(config, f"archive_folder_{number}", chosen)
        config.save()
        self._record("ARCHIVE_FOLDER_CHANGED", f"Folder {number}: {current or 'none'} → {chosen}")
        entry = self._folders[number - 1]
        entry.state(["!readonly"])
        entry.delete(0, "end")
        entry.insert(0, chosen)
        entry.state(["readonly"])

    # ----- employees -----

    def _build_employees(self) -> None:
        card = Card(self, "Employees", "Click a person to change their details.")
        card.pack(fill="both", expand=True)
        box = card.body
        box.columnconfigure(1, weight=1)
        box.rowconfigure(0, weight=1)

        form = ttk.Frame(box, style="Body.TFrame")
        form.grid(row=0, column=0, sticky="n", padx=(0, 20))
        self._fields: dict[str, ttk.Entry] = {}
        for row, (key, caption) in enumerate(
            (
                ("full_name", "Full name"),
                ("number", "Employee number"),
                ("designation", "Designation"),
                ("department", "Department"),
                ("mobile_number", "Mobile number"),
                ("password", "Password"),
            )
        ):
            labelled(form, caption, row)
            entry = ttk.Entry(form, width=28, show="•" if key == "password" else "")
            entry.grid(row=row, column=1)
            self._fields[key] = entry
        self._password_note = ttk.Label(form, style="Card.Muted.TLabel", font="EolSmall")
        self._password_note.grid(row=6, column=1, sticky="w")
        buttons = ttk.Frame(form, style="Body.TFrame")
        buttons.grid(row=7, column=1, sticky="ew", pady=(5, 0))
        ttk.Button(buttons, text="Save", style="Primary.TButton", command=self._save).pack(side="left")
        ttk.Button(buttons, text="New", command=lambda: self._edit(None)).pack(side="left", padx=6)
        self._delete_button = ttk.Button(buttons, text="Delete", command=self._delete)
        self._delete_button.pack(side="right")

        self._table = Table(
            box,
            [
                Column("number", "EMPLOYEE NUMBER", 130),
                Column("full_name", "FULL NAME", 170, "w"),
                Column("designation", "DESIGNATION", 130, "w"),
                Column("department", "DEPARTMENT", 120, "w"),
                Column("mobile_number", "MOBILE NUMBER", 130),
            ],
            on_select=lambda index: self._edit(self._people[index]),
        )
        self._table.grid(row=0, column=1, sticky="nsew")

    def _refresh(self) -> None:
        self._people = self.context.employees.active()
        self._table.show([vars(person) for person in self._people])

    def _edit(self, person: Employee | None) -> None:
        self._selected = person
        self._fields["number"].state(["!disabled"])
        for key, entry in self._fields.items():
            entry.delete(0, "end")
            if person and key != "password":
                entry.insert(0, getattr(person, key))
        self._fields["number"].state(["disabled" if person else "!disabled"])
        self._password_note.configure(text="Leave empty to keep the password" if person else "")
        set_enabled([self._delete_button], person is not None)
        if person is None:
            self._table.clear_selection()
            self._fields["full_name"].focus_set()

    def _save(self) -> None:
        values = {key: entry.get().strip() for key, entry in self._fields.items()}
        password = self._fields["password"].get()
        del values["password"]
        if not all(values.values()) or not (password or self._selected):
            messagebox.showwarning("Employee", "Please fill in all the details.", parent=self)
            return
        person = Employee(**values)
        if self._selected:
            if password and not confirm(
                "Employee", f"Do you want to change the password of {person.number} - {person.full_name}?", parent=self
            ):
                return
            self.context.employees.update(person, password)
            what = " with a new password" if password else ""
            self._record("EMPLOYEE_CHANGED", f"{person.number} - {person.full_name}{what}")
        elif self.context.employees.exists(person.number):
            messagebox.showwarning("Employee", "This employee number is already in use.", parent=self)
            return
        else:
            self.context.employees.add(person, password)
            self._record("EMPLOYEE_ADDED", f"{person.number} - {person.full_name}")
        self._refresh()
        self._edit(None)

    def _delete(self) -> None:
        if len(self._people) == 1:
            messagebox.showwarning(
                "Employee", "The last employee cannot be deleted: nobody could log in.", parent=self
            )
            return
        if confirm(
            "Delete employee",
            f"Do you really want to delete {self._selected.number} - {self._selected.full_name}?\n\n"
            "This person can then no longer log in.",
            parent=self,
        ):
            self.context.employees.deactivate(self._selected.number)
            self._record("EMPLOYEE_DELETED", f"{self._selected.number} - {self._selected.full_name}")
            self._refresh()
            self._edit(None)
