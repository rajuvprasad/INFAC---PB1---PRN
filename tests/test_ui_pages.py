"""Going from one page to the next, which has to look like one step."""

import sys
import time
import tkinter as tk

import pytest

from eol_tester.ui import admin, curtain
from eol_tester.ui.app import Screen
from eol_tester.ui.home import HomeScreen
from eol_tester.ui.lot_labels import LotLabelsScreen
from eol_tester.ui.manual import ManualScreen

from .test_ui import app, dialogs, wait_until  # noqa: F401 - the fixtures

# ruff: noqa: F811

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="only Windows has the curtain")


@pytest.fixture
def pages(app):
    app.fill_screen()
    app.show_home()
    app.update()
    return app


def is_closed(app):
    return app.curtain._window is not None


def is_in_view(app):
    """Whether Windows draws what is in the page."""
    return bool(curtain._user32.IsWindowVisible(app.content.winfo_id()))


@windows_only
def test_the_old_page_stays_in_view_until_the_next_is_finished(pages):
    assert not is_closed(pages) and is_in_view(pages)
    window = pages.wm_frame()
    pages.show(LotLabelsScreen)
    assert is_closed(pages) and not is_in_view(pages)
    wait_until(pages, lambda: not is_closed(pages))
    assert is_in_view(pages) and pages._screen.winfo_viewable()
    pages.show_home()
    wait_until(pages, lambda: not is_closed(pages))
    assert pages.wm_frame() == window, "a new window would flash"


@windows_only
def test_a_page_that_waits_for_an_answer_is_in_view(pages):
    seen = []

    class Asking(Screen):
        def on_show(self):
            answer = tk.BooleanVar(self)
            self.after(300, lambda: (seen.append((is_closed(self.app), is_in_view(self.app))), answer.set(True)))
            self.wait_variable(answer)

    pages.show(Asking)
    assert seen == [(False, True)]


@windows_only
def test_a_message_that_comes_while_a_page_opens_is_not_covered(pages):
    seen = []

    def wait_for_an_answer():  # as a message box does, after a click that was too early
        seen.append(is_closed(pages))
        answer = tk.BooleanVar(pages)
        pages.after(1500, lambda: (seen.append(is_closed(pages)), answer.set(True)))
        pages.wait_variable(answer)

    pages.show(LotLabelsScreen)
    pages.after(1, wait_for_an_answer)
    wait_until(pages, lambda: len(seen) == 2)
    assert seen == [True, False]
    pages.update()
    assert not is_closed(pages) and is_in_view(pages)


@windows_only
def test_the_login_is_in_view_and_covers_the_way_to_its_page(pages):
    seen = []

    def cancel():
        if is_closed(pages) and time.monotonic() < end:
            pages.after(20, cancel)
            return
        seen.append((is_closed(pages), is_in_view(pages)))
        pages.login.destroy()
        seen.append(is_closed(pages))

    end = time.monotonic() + 8
    pages.after(20, cancel)
    pages.show(admin.AdminScreen)
    assert seen == [(False, True), True]
    wait_until(pages, lambda: isinstance(pages._screen, HomeScreen) and not is_closed(pages))
    assert is_in_view(pages)


@windows_only
def test_a_page_that_fails_leaves_the_main_menu_in_view(pages):
    class Failing(Screen):
        def __init__(self, app):
            super().__init__(app)
            raise ValueError("on purpose")

    with pytest.raises(ValueError):
        pages.show(Failing)
    wait_until(pages, lambda: isinstance(pages._screen, HomeScreen) and not is_closed(pages))
    assert is_in_view(pages) and pages._screen.winfo_viewable()


def test_the_main_menu_is_only_made_again_when_it_has_changed(pages):
    home = pages._screen
    pages.show(ManualScreen)
    pages.update()
    assert home.winfo_exists() and not home.winfo_ismapped()
    pages.show_home()
    pages.update()
    assert pages._screen is home and home.winfo_viewable()

    pages.show(ManualScreen)
    pages.context.config.machine_id = ""
    pages.show_home()
    assert pages._screen is not home and not home.winfo_exists()
    assert pages._screen._tiles["Test"].instate(["disabled"])
