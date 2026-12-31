"""The login page, the window's borders, and getting back to the main menu when a screen cannot open."""

import tkinter as tk
from types import SimpleNamespace

import pytest

from eol_tester import db as database_module
from eol_tester.data.employees import Employee
from eol_tester.data.models import Models
from eol_tester.ui.admin import AdminScreen
from eol_tester.ui.home import HomeScreen
from eol_tester.ui.login import LoginPage
from eol_tester.ui.work_data import WorkDataScreen

from .test_ui import app, dialogs  # noqa: F401 - the fixtures

# ruff: noqa: F811


@pytest.fixture
def at_login(app, monkeypatch):
    """Work the page with a function, in place of waiting for a person."""
    monkeypatch.setattr(LoginPage, "_last_number", "")

    def use(work):
        def wait_window(page):
            app.update()
            assert not app._screen.winfo_ismapped()  # nothing behind it can be reached
            work(page)

        monkeypatch.setattr(LoginPage, "wait_window", wait_window)

    return use


def test_logging_in(app, dialogs, at_login):
    app.context.employees.add(Employee("1042", "Second person"), "right")

    def work(page):
        said = lambda: page._message.cget("text")  # noqa: E731
        page._check()
        assert "Choose your name" in said()
        page._employee.set("1042 - Second person")
        page._check()
        assert "Type your password" in said()
        page._password.insert(0, "wrong")
        page._check()
        assert "incorrect" in said() and page._password.get() == "" and page.employee_number is None
        assert page._password.cget("show") == "•"
        page._toggle_password()
        assert page._password.cget("show") == ""
        page._password.insert(0, "right")
        page._enter.invoke()

    at_login(work)
    app.show(AdminScreen)
    app.update()
    assert app._screen.winfo_ismapped() and len(app._screen._people) == 2 and app.login is None
    assert dialogs == []  # everything is said on the page

    offered = []
    at_login(lambda page: (offered.append(page._employee.get()), page.destroy()))
    app.show(AdminScreen)
    assert offered == ["1042 - Second person"]
    app.update()
    assert isinstance(app._screen, HomeScreen)  # cancelled


def test_caps_lock_is_pointed_out(app, at_login):
    def work(page):
        for key, state, warns in (("A", 2, True), ("Caps_Lock", 2, False), ("Caps_Lock", 0, True), ("a", 0, False)):
            page._typing(SimpleNamespace(keysym=key, state=state))
            assert bool(page._message.cget("text")) == warns
        page.destroy()

    at_login(work)
    app.show(AdminScreen)


def test_without_employees_the_page_says_what_to_do(app, at_login):
    app.context.employees.deactivate("demo")

    def work(page):
        texts, widgets = [], [page]
        while widgets:
            widget = widgets.pop()
            widgets += widget.winfo_children()
            if isinstance(widget, tk.Label):
                texts.append(widget.cget("text"))
        assert "python main.py create-admin" in texts
        page.destroy()

    at_login(work)
    app.show(AdminScreen)
    app.update()
    assert isinstance(app._screen, HomeScreen)


def test_cancelling_the_archive_goes_back_to_the_results(app, at_login):
    app.show(WorkDataScreen)
    screen = app._screen
    at_login(lambda page: page.destroy())
    screen._archive_records()
    app.update()
    assert app._screen is screen and screen.winfo_ismapped()


def test_the_application_can_be_closed_at_the_login(app, monkeypatch):
    app.after(100, app.close)
    app.after(8000, app.quit)
    app.show(AdminScreen)
    app.mainloop()
    with pytest.raises(tk.TclError):
        app.winfo_exists()
    monkeypatch.setattr(app, "destroy", lambda: None)  # the fixture need not close it again


def test_a_screen_that_cannot_open_leads_back_to_the_main_menu(app, monkeypatch):
    """In full screen there is no other way out."""

    def fail(*_):
        raise database_module.Error("server has gone away")

    app.show_home()
    monkeypatch.setattr(Models, "part_numbers", fail)
    with pytest.raises(database_module.Error):
        app.show(WorkDataScreen)
    app.update()
    assert isinstance(app._screen, HomeScreen) and app._screen.winfo_ismapped()


def test_only_the_main_menu_has_borders(app):
    def fills_the_screen():
        app.update()
        size = app.winfo_width(), app.winfo_height()
        return bool(app.attributes("-fullscreen")) and size == (app.winfo_screenwidth(), app.winfo_screenheight())

    app.fill_screen()
    app.show_home()
    assert not fills_the_screen() and app.state() == "zoomed"
    app.show(WorkDataScreen)
    assert fills_the_screen()
    app.show_home()
    assert not fills_the_screen() and app.state() == "zoomed"

    app.show(WorkDataScreen)
    app._switch_borders()  # F11
    assert not fills_the_screen()
    app.show_home()
    app.show(WorkDataScreen)
    assert not fills_the_screen()  # as it was left
    app._switch_borders()
    assert fills_the_screen()
    app.show_home()
    app.focus_force()
    app.event_generate("<F11>")
    assert fills_the_screen()  # the main menu too, but only this time
    app.show_home()
    assert not fills_the_screen()


def test_the_size_of_the_main_menu_is_kept(app):
    app.fill_screen()
    app.show_home()
    app.state("normal")
    app.geometry("1200x720+40+40")
    app.update()
    app.show(WorkDataScreen)
    app.update()
    app.show_home()
    app.update()
    assert app.state() == "normal" and (app.winfo_width(), app.winfo_height()) == (1200, 720)
