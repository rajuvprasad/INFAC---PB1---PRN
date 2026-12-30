from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from ..data.employees import Employees
from .widgets import labelled


class LoginDialog(tk.Toplevel):
    """Asks for an employee and password. `employee_number` is None if cancelled."""

    def __init__(self, parent: tk.Misc, employees: Employees):
        super().__init__(parent)
        self.title("Login")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.employee_number: str | None = None
        self._employees = employees
        self._numbers = {f"{e.number} - {e.full_name}": e.number for e in employees.active()}

        body = ttk.Frame(self, padding=24)
        body.pack()
        ttk.Label(body, text="Login details", style="Heading.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 14)
        )
        labelled(body, "Employee", 1)
        self._employee = ttk.Combobox(body, values=list(self._numbers), state="readonly", width=32)
        self._employee.grid(row=1, column=1)
        labelled(body, "Password", 2)
        self._password = ttk.Entry(body, show="•", width=34)
        self._password.grid(row=2, column=1)
        buttons = ttk.Frame(body)
        buttons.grid(row=3, column=0, columnspan=2, pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=5)
        ttk.Button(buttons, text="Enter", style="Primary.TButton", command=self._check).pack(
            side="left", padx=5
        )
        self._employee.bind("<<ComboboxSelected>>", lambda _: self._password.focus_set())
        self.bind("<Return>", lambda _: self._check())
        self.bind("<Escape>", lambda _: self.destroy())

        self.update_idletasks()
        top = parent.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{x}+{y}")
        self._employee.focus_set()

    def _check(self) -> None:
        number = self._numbers.get(self._employee.get())
        if number is None:
            messagebox.showwarning("Login", "Select an employee first.", parent=self)
        elif self._employees.check_password(number, self._password.get()):
            self.employee_number = number
            self.destroy()
        else:
            messagebox.showerror("Login", "The password is incorrect.", parent=self)
            self._password.delete(0, "end")
            self._password.focus_set()


def ask_login(parent: tk.Misc, employees: Employees) -> str | None:
    """Return the number of the employee who logged in, or None."""
    if not employees.active():
        messagebox.showinfo(
            "Login",
            "There are no employees yet. Create the first one with:\n\n"
            "python -m eol_tester create-admin",
            parent=parent,
        )
        return None
    dialog = LoginDialog(parent, employees)
    dialog.grab_set()
    parent.wait_window(dialog)
    return dialog.employee_number
