"""App Settings, and what the other pages put in the login history."""

import re
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, font

import pytest
from PIL import Image

from eol_tester.data.actions import LOGIN, REFUSED
from eol_tester.data.employees import Employee
from eol_tester.ui import admin, app_settings, home, home_picture, lot_labels, model_settings, port_settings
from eol_tester.ui.login import LoginPage
from eol_tester.ui.test_console import TestScreen

from .test_ui import app, dialogs, start_session, wait_until  # noqa: F401 - the fixtures

# ruff: noqa: F811

TODAY = date.today()


def history(app):
    """The oldest first: who, what, the part and the details."""
    keys = "OL_EMPLOYEE_CODE", "OL_ACTION", "OL_PART_NUMBER", "OL_DESCRIPTION"
    return [tuple(row[key] for key in keys) for row in reversed(app.context.actions.between(TODAY, TODAY))]


@pytest.fixture
def settings(app, monkeypatch):
    monkeypatch.setattr(app_settings, "ask_login", lambda *_: "demo")

    def show():
        app.show(app_settings.AppSettingsScreen)
        app.update()
        return app._screen

    return show


def test_the_password_page_records_who_tried_but_never_the_password(app, monkeypatch):
    def work(page):
        page._employee.set("demo - Demo user")
        for password in ("Secret-typo", "demo"):
            page._password.insert(0, password)
            page._check()

    monkeypatch.setattr(LoginPage, "wait_window", work)
    app.show_home()
    app._screen._tiles["App settings"].invoke()
    assert isinstance(app._screen, app_settings.AppSettingsScreen)
    assert history(app) == [
        ("demo", REFUSED, "", "Open App settings: wrong password"),
        ("demo", LOGIN, "", "Open App settings"),
    ]
    assert app._screen._totals.text == "Logins 1   Refused 1   Other actions 0"


def test_without_a_login_the_page_stays_closed(app, monkeypatch):
    app.context.actions.add(LOGIN, "Open Admin", employee="demo")
    monkeypatch.setattr(LoginPage, "wait_window", lambda page: page.destroy())
    app.show(app_settings.AppSettingsScreen)
    app.update()
    assert isinstance(app._screen, home.HomeScreen)


def test_testing_is_recorded(app):
    screen = start_session(app)
    wait_until(app, lambda: screen.ready_count >= 0 and screen._engine is not None)
    app.show_home()
    app.show(TestScreen)
    app._screen._check_employee("99999")
    part = "CBL-1001", "Shift cable, ALC A1"
    assert history(app) == [
        ("1234", LOGIN, "", "Test cables"),
        ("1234", "TEST_STARTED", *part),
        ("1234", "TEST_ENDED", *part),
        ("99999", REFUSED, "", "Test cables: not authorized"),
    ]


def test_changes_are_recorded(app, dialogs, monkeypatch):
    for page in (admin, lot_labels, model_settings, port_settings):
        monkeypatch.setattr(page, "ask_login", lambda *_: "demo")
    app.show(admin.AdminScreen)
    screen = app._screen
    for key, entry in screen._fields.items():
        entry.insert(0, {"number": "E100", "password": "Secret-1"}.get(key, "Asha"))
    screen._save()
    screen._edit(screen._people[0])
    screen._fields["password"].insert(0, "Secret-2")
    screen._save()
    screen._edit(next(person for person in screen._people if person.number == "E100"))
    screen._delete()
    screen._machine_id.delete(0, "end")
    screen._machine_id.insert(0, "PB2")
    screen._save_machine_id()

    app.show(model_settings.ModelSettingsScreen)
    screen = app._screen
    screen._edit(app.context.models.by_part_number("CBL-1001"))
    screen._save()  # as it was, so there is nothing to record
    screen._edit(app.context.models.by_part_number("CBL-1001"))
    screen._entries["vendor_code"].delete(0, "end")
    screen._entries["vendor_code"].insert(0, "V9")
    screen._save()
    screen._edit(app.context.models.by_part_number("CBL-2002"))
    screen._delete()

    app.show(port_settings.PortSettingsScreen)
    app._screen._fields[port_settings.PLC][0].set("COM7")
    app._screen._save()
    app.show(lot_labels.LotLabelsScreen)
    screen = app._screen
    screen._part.set("CBL-1001")
    screen._load_settings()
    screen._size.delete(0, "end")
    screen._size.insert(0, "12")
    screen._save_settings()

    recorded = history(app)
    assert "Secret" not in str(recorded)
    assert ("demo", "EMPLOYEE_ADDED", "", "E100 - Asha") in recorded
    assert ("demo", "EMPLOYEE_DELETED", "", "E100 - Asha") in recorded
    assert ("demo", "MACHINE_ID_CHANGED", "", "PB1 → PB2") in recorded
    assert ("demo", "PART_CHANGED", "CBL-1001", "Vendor code: V123 → V9") in recorded
    assert ("demo", "PART_DELETED", "CBL-2002", "Shift and select cable") in recorded
    assert ("demo", "PORTS_CHANGED", "", "PLC: none → COM7 at 9600") in recorded
    assert ("demo", "LOT_SIZE_CHANGED", "CBL-1001", "3 with lot_label.prn → 12 with lot_label.prn") in recorded
    assert [entry[1] for entry in recorded].count("PART_CHANGED") == 1


def test_every_action_can_be_read_in_the_smallest_window(app, settings):
    source = "".join(path.read_text(encoding="utf-8") for path in Path(app_settings.__file__).parent.rglob("*.py"))
    actions = set(re.findall(r'"([A-Z]+(?:_[A-Z]+)+)"', source)) & {
        action for action in re.findall(r'(?:record|add|changed)\(\s*"([A-Z_]+)"', source)
    }
    assert {"ARCHIVE_FOLDER_CHANGED", "HOME_PICTURE_CHANGED", "TEST_STARTED", "PART_TAUGHT"} <= actions
    app.geometry("1180x700")
    table = settings()._table.tree
    app.update()
    text = font.nametofont("TkDefaultFont", app)
    for action in actions:
        assert text.measure(action.replace("_", " ")) + 10 <= table.column("ACTION", "width"), action


def test_choosing_the_picture_of_the_main_menu(app, dialogs, settings, tmp_path, monkeypatch):
    def choose(name):
        monkeypatch.setattr(filedialog, "askopenfilename", lambda **_: str(tmp_path / name) if name else "")
        app._screen._choose_picture()

    def on_the_menu():
        app.show_home()
        app.update()
        return app._screen._image

    original = on_the_menu().size
    first_menu = app._screen
    Image.new("RGB", (300, 900), "#0000ff").save(tmp_path / "high.png")
    Image.new("RGBA", (3000, 1000), (0, 0, 0, 0)).save(tmp_path / "wide.png")
    Image.new("CMYK", (400, 300)).save(tmp_path / "print.jpg")
    Image.new("RGB", (20, 20)).save(tmp_path / "tiny.png")
    (tmp_path / "text.png").write_text("not a picture")

    screen = settings()
    assert screen._original.instate(["disabled"])
    choose("")  # cancelled
    choose("text.png")
    assert "cannot be read as a picture" in dialogs[-1]
    choose("tiny.png")
    assert "too small" in dialogs[-1] and home_picture.version(app.context.config) == 0
    assert on_the_menu().size == original and app._screen is first_menu

    settings()
    choose("high.png")
    assert app._screen._table.tree.set(app._screen._table.tree.get_children()[0], "OL_DESCRIPTION") == "high.png"
    (tmp_path / "high.png").unlink()  # the station has its own copy
    picture = on_the_menu()
    assert picture.size == (300, 900) and picture.getpixel((150, 450))[2] > 250
    menu, tiles = app._screen, list(app._screen._tiles.values())
    assert abs(menu._frame.winfo_rooty() - tiles[0].winfo_rooty()) <= 1
    assert menu._picture.height() == menu._welcome.winfo_height()

    settings()
    choose("wide.png")
    picture = on_the_menu()
    assert picture.size == (1920, 640) and min(picture.getpixel((9, 9))) > 250, "white where it is transparent"
    settings()
    choose("print.jpg")
    assert on_the_menu().size == (400, 300)

    screen = settings()
    dialogs.yes = False
    screen._original.invoke()
    assert "original picture back" in dialogs[-1] and home_picture.version(app.context.config)
    dialogs.yes = True
    screen._original.invoke()
    assert screen._original.instate(["disabled"]) and on_the_menu().size == original
    assert [entry[3] for entry in history(app)] == ["high.png", "wide.png", "print.jpg", "The original"]


def test_a_damaged_home_picture_does_not_stop_the_main_menu(app):
    (app.context.config.path.parent / home_picture.FILE_NAME).write_bytes(b"\xff\xd8 damaged")
    app.show_home()
    app.update()
    assert app._screen._image.size == (1280, 718)


def test_finding_something_in_the_history(app, dialogs, settings):
    app.context.employees.add(Employee("E100", "Asha"), "x")
    add = app.context.actions.add
    add(LOGIN, "Test cables", employee="E100")
    add(REFUSED, "Test cables: not authorized", employee="99999")
    add("PART_CHANGED", "Special data: SD1 → SD2", employee="E100", part="CBL-1001")
    screen = settings()
    tree = screen._table.tree

    def shown():
        return [tree.set(line, "ACTION") for line in tree.get_children()]

    assert shown() == ["PART CHANGED", "LOGIN REFUSED", "LOGIN"]
    assert [tree.item(line, "tags") == ("bad",) for line in tree.get_children()] == [False, True, False]
    assert screen._totals.text == "Logins 1   Refused 1   Other actions 1"
    assert tuple(screen._employee.cget("values")) == ("ALL", "99999", "E100")
    tree.selection_set(tree.get_children()[0])
    app.update()
    assert screen._details.cget("text").endswith("E100  Asha   PART CHANGED   CBL-1001   Special data: SD1 → SD2")

    screen._kind.set("LOGINS")
    screen._search()
    assert shown() == ["LOGIN REFUSED", "LOGIN"] and "Click a line" in screen._details.cget("text")
    screen._employee.set("E100")
    screen._search()
    assert shown() == ["LOGIN"]
    screen._kind.set("CHANGES AND TESTS")
    screen._search()
    assert shown() == ["PART CHANGED"]
    screen._end.value = TODAY - timedelta(days=1)
    screen._search()
    assert shown() == [] and screen._totals.text == "Logins 0   Refused 0   Other actions 0"
    screen._start.value = TODAY
    screen._search()
    assert "before the start date" in dialogs[-1]
