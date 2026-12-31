"""The login page. It takes the place of a screen until somebody has logged in or cancelled."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, Callable

from PIL import Image, ImageColor, ImageDraw

from ..data.actions import LOGIN, REFUSED
from ..data.employees import Employees
from . import theme
from .widgets import photo

if TYPE_CHECKING:
    from .app import Screen

PANEL_WIDTH, FORM_WIDTH, HEIGHT = 350, 510, 550
CAPS_LOCK = 0x0002  # in the state of a key event


class LoginPage(ttk.Frame):
    """Asks for an employee and password. `employee_number` stays None if cancelled.

    `record` gets the number of whoever tried, and whether the password was right.
    """

    _last_number = ""  # who logged in last, to be offered first the next time

    def __init__(
        self,
        parent: tk.Misc,
        employees: Employees,
        purpose: str,
        machine_id: str,
        record: Callable[[str, bool], None],
    ):
        super().__init__(parent)
        self.employee_number: str | None = None
        self._employees, self._record = employees, record
        self._numbers = {f"{e.number} - {e.full_name}": e.number for e in employees.active()}

        card = tk.Frame(self, background=theme.LINE, padx=1, pady=1)
        card.place(relx=0.5, rely=0.48, anchor="center")
        self._build_panel(card, machine_id).pack(side="left")
        form = tk.Frame(card, background=theme.SURFACE, width=FORM_WIDTH, height=HEIGHT, padx=52, pady=40)
        form.pack_propagate(False)
        form.pack(side="left")
        self._label(form, "Log in", font="EolHero").pack(fill="x")
        self._label(form, purpose, foreground=theme.MUTED, font="EolField").pack(fill="x", pady=(2, 0))
        if self._numbers:
            self._build_form(form)
        else:
            self._build_explanation(form)

    def destroy(self) -> None:
        curtain = self.winfo_toplevel().curtain
        if curtain:  # None when the application is being closed
            curtain.close()  # until the page behind the login is there
        super().destroy()

    # ----- layout -----

    @staticmethod
    def _label(parent: tk.Misc, text: str = "", **options) -> tk.Label:
        look = {"background": theme.SURFACE, "foreground": theme.INK, "anchor": "w", "justify": "left"}
        return tk.Label(parent, text=text, **{**look, "borderwidth": 0, "padx": 0, **options})

    def _build_panel(self, parent: tk.Misc, machine_id: str) -> tk.Canvas:
        panel = tk.Canvas(parent, width=PANEL_WIDTH, height=HEIGHT, highlightthickness=0, background=theme.BRAND)
        self._panel_picture = photo(self, _panel_picture(PANEL_WIDTH, HEIGHT))
        panel.create_image(0, 0, image=self._panel_picture, anchor="nw")
        panel.create_text(36, 44, text="EOL Tester", anchor="nw", fill="#ffffff", font="EolHero")
        panel.create_text(38, 94, text="End of line cable testing", anchor="nw", fill="#ffdfe0", font="EolField")
        if machine_id:
            panel.create_text(38, HEIGHT - 104, text="Machine", anchor="nw", fill="#ffdfe0", font="EolField")
            panel.create_text(36, HEIGHT - 80, text=machine_id, anchor="nw", fill="#ffffff", font="EolHero")
        return panel

    def _build_form(self, form: tk.Frame) -> None:
        self._label(form, "Employee", font="EolBold").pack(fill="x", pady=(26, 4))
        self._employee = ttk.Combobox(
            form, values=list(self._numbers), state="readonly", style="Login.TCombobox", font="EolField"
        )
        self._employee.pack(fill="x")
        self._employee.bind("<<ComboboxSelected>>", self._chosen)

        self._label(form, "Password", font="EolBold").pack(fill="x", pady=(16, 4))
        row = tk.Frame(form, background=theme.SURFACE)
        row.pack(fill="x")
        self._show = ttk.Button(row, text="Show", style="Login.TButton", command=self._toggle_password)
        self._show.pack(side="right", fill="y", padx=(6, 0))
        self._password = ttk.Entry(row, show="•", style="Login.TEntry", font="EolField")
        self._password.pack(side="left", fill="x", expand=True)
        self._password.bind("<KeyPress>", self._typing)
        # Always there, so that nothing moves when it has something to say.
        self._message = self._label(form, font="EolBold")
        self._message.pack(fill="x", pady=(8, 10))

        self._enter = ttk.Button(form, text="Log in", style="Login.Primary.TButton", command=self._check)
        self._enter.pack(fill="x")
        cancel = ttk.Button(form, text="Cancel", style="Login.TButton", command=self.destroy)
        cancel.pack(fill="x", pady=(8, 0))
        self._label(
            form, "Forgot your password? Somebody who can open Admin can give you a new one.",
            foreground=theme.MUTED, font="EolSmall", wraplength=FORM_WIDTH - 110,
        ).pack(side="bottom", fill="x")  # fmt: skip
        for widget in (self._employee, self._password, self._enter):
            widget.bind("<Return>", lambda _: self._check())
        cancel.bind("<Return>", lambda _: self.destroy())
        # Not for the whole window: Escape also closes the open list of employees.
        for widget in (self._employee, self._password, self._show, self._enter, cancel):
            widget.bind("<Escape>", lambda _: self.destroy())

        known = [text for text, number in self._numbers.items() if number == LoginPage._last_number]
        if known or len(self._numbers) == 1:
            self._employee.set(known[0] if known else next(iter(self._numbers)))
            self._password.focus_set()
        else:
            self._employee.focus_set()

    def _build_explanation(self, form: tk.Frame) -> None:
        self._label(
            form, "There are no employees yet. Create the first one in a terminal, in the folder of the application:",
            wraplength=FORM_WIDTH - 110,
        ).pack(fill="x", pady=(30, 12))  # fmt: skip
        self._label(
            form, "python main.py create-admin", background=theme.BACKGROUND, font="TkFixedFont", padx=12, pady=10
        ).pack(fill="x")
        back = ttk.Button(form, text="Back", style="Login.TButton", command=self.destroy)
        back.pack(fill="x", pady=(24, 0))
        for key in ("<Return>", "<Escape>"):
            back.bind(key, lambda _: self.destroy())
        back.focus_set()

    # ----- using it -----

    def _say(self, text: str = "", colour: str = theme.BAD) -> None:
        self._message.configure(text=text, foreground=colour)

    def _chosen(self, _: tk.Event) -> None:
        self._employee.selection_clear()
        self._say()
        self._password.focus_set()

    def _typing(self, event: tk.Event) -> None:
        if event.keysym == "Return":
            return
        # The state is the one before this key.
        caps_lock = bool(event.state & CAPS_LOCK) != (event.keysym == "Caps_Lock")
        self._say("Caps Lock is on" if caps_lock else "", theme.WARNING)

    def _toggle_password(self) -> None:
        is_hidden = bool(self._password.cget("show"))
        self._password.configure(show="" if is_hidden else "•")
        self._show.configure(text="Hide" if is_hidden else "Show")
        self._password.focus_set()

    def _check(self) -> None:
        number, password = self._numbers.get(self._employee.get()), self._password.get()
        if number is None:
            self._say("Choose your name first.")
            self._employee.focus_set()
        elif not password:
            self._say("Type your password.")
            self._password.focus_set()
        else:
            self._say("Checking…", theme.MUTED)
            self.update_idletasks()
            is_right = self._employees.check_password(number, password)
            self._record(number, is_right)
            if is_right:
                self.employee_number = LoginPage._last_number = number
                self.destroy()
                return
            self._say("The password is incorrect.")
            self._password.delete(0, "end")
            self._password.focus_set()


def _panel_picture(width: int, height: int) -> Image.Image:
    """The brand's red with its hexagon, drawn large and made smaller for smooth edges."""
    scale = 3
    top, bottom = (ImageColor.getrgb(colour) for colour in (theme.BRAND, "#7d0c10"))
    shade = Image.linear_gradient("L").resize((width * scale, height * scale))
    picture = Image.composite(Image.new("RGB", shade.size, bottom), Image.new("RGB", shade.size, top), shade)
    marks = Image.new("L", shade.size, 0)
    draw = ImageDraw.Draw(marks)
    for radius, strength in ((250, 22), (190, 0), (150, 30), (96, 0)):
        draw.regular_polygon((width * scale * 0.86, height * scale * 0.62, radius * scale), 6, rotation=30, fill=strength)
    picture.paste(Image.new("RGB", shade.size, "#ffffff"), mask=marks)
    return picture.resize((width, height), Image.Resampling.LANCZOS)


def ask_login(screen: Screen, employees: Employees, purpose: str) -> str | None:
    """Show the login page instead of the screen. Return the number of the employee who logged in, or None."""
    app, actions = screen.app, screen.context.actions
    what = purpose.removeprefix("to ")
    what = what[0].upper() + what[1:]

    def record(number: str, is_right: bool) -> None:
        if is_right:
            actions.add(LOGIN, what, employee=number)
        else:
            actions.add(REFUSED, f"{what}: wrong password", employee=number)

    page = LoginPage(app.content, employees, purpose, screen.context.config.machine_id, record)
    screen.pack_forget()
    page.pack(fill="both", expand=True)
    app.login = page
    page.wait_window()
    app.login = None
    screen.pack(fill="both", expand=True)
    return page.employee_number
