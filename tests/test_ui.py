"""Drives the real windows with the simulated machine. Skipped where there is no display."""

import shutil
import time
import tkinter as tk
from datetime import date
from tkinter import messagebox

import pytest

from eol_tester import demo
from eol_tester.config import Config
from eol_tester.context import AppContext
from eol_tester.data.employees import Employee
from eol_tester.data.tests import SCAN_NG, SCAN_OK
from eol_tester.domain import LotSettings
from eol_tester.engine import ReadyForCable
from eol_tester.hardware.rig import RigError
from eol_tester.hardware.simulator import SimulatedRig
from eol_tester.printing import FolderPrinter
from eol_tester.station_files import StationFiles
from eol_tester.ui import admin, home, manual, model_settings, test_console, work_data
from eol_tester.ui.app import App
from eol_tester.ui.login import LoginPage
from eol_tester.ui.test_console import TestScreen
from eol_tester.ui.widgets import ScanEntry


class Dialogs(list):
    """The texts of the message boxes so far."""

    yes = True  # the answer to the questions
    options = {}  # of the last question

    def tell(self, title, text="", **_):
        self.append(f"{title}: {text}")

    def ask(self, title, text="", **options):
        self.tell(title, text)
        self.options = options
        return self.yes


@pytest.fixture
def dialogs(monkeypatch):
    """Answer every message box and remember its text."""
    shown = Dialogs()
    for name in ("showinfo", "showwarning", "showerror"):
        monkeypatch.setattr(messagebox, name, shown.tell)
    monkeypatch.setattr(messagebox, "askyesno", shown.ask)
    monkeypatch.setattr(messagebox, "askretrycancel", lambda *_, **__: False)
    return shown


@pytest.fixture
def app(db, dialogs, tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_DIR", tmp_path)
    monkeypatch.setattr(home.HomeScreen, "_start_checks_done", True)
    monkeypatch.setattr(home.HomeScreen, "_copy_problem", "")
    monkeypatch.setattr(tk.Misc, "bell", lambda *_, **__: None)
    config = Config(path=tmp_path / "config.ini", machine_id="PB1")
    for number in (1, 2):
        folder = tmp_path / f"archive_{number}"
        folder.mkdir()
        setattr(config, f"archive_folder_{number}", str(folder))
    files = StationFiles(demo.PROJECT_DIR / "demo" / "station_files")
    context = AppContext(
        config, files, db, FolderPrinter(tmp_path / "prints"),
        create_rig=lambda: SimulatedRig(files.process_status(), speed=0.3), simulated=True,
    )  # fmt: skip
    demo._seed(context)
    for attempt in range(5):
        try:
            window = App(context)
            break
        except tk.TclError as error:  # on Windows Tk now and then cannot read its own files
            problem = error
            time.sleep(0.2)
    else:
        pytest.skip(f"no display: {problem}")
    monkeypatch.setattr(window, "report_callback_exception", _fail)
    yield window
    window.destroy()


def _fail(kind, error, trace):
    raise error


def wait_until(app, condition, seconds=8):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "the screen did not react in time"
        app.update()
        time.sleep(0.005)


def start_session(app, alc_code="A1"):
    app.show(TestScreen)
    screen = app._screen
    screen.ready_count = 0
    handle = screen._handle

    def count(event):
        handle(event)
        screen.ready_count += isinstance(event, ReadyForCable)

    screen._handle = count
    screen._check_employee("1234")
    screen._employee.text.set("1234")
    screen._start_session(alc_code)
    return screen


def begin_testing(app, alc_code="A1"):
    """Up to the first cable. From here on, ready_count is the number of cables that are finished."""
    screen = start_session(app, alc_code)
    wait_until(app, lambda: screen.ready_count == 1)
    assert screen._message.cget("text") == "Ready for the next cable"
    screen.ready_count = 0
    return screen


def scan_results(screen):
    """What the list of today's good cables says about their labels."""
    tree = screen._cables.tree
    return [tree.set(row, "TD_BARCODE_SCAN_RESULT") for row in tree.get_children()]


def test_a_whole_session(app, dialogs, tmp_path):
    screen = begin_testing(app)
    cables = (  # good, what is scanned
        (False, None),
        (True, SCAN_OK),
        (False, None),
        (True, SCAN_NG),
        (True, SCAN_OK),
        (True, SCAN_OK),
    )
    for number, (good, scan) in enumerate(cables, start=1):
        screen._simulate(good)
        if good:
            wait_until(app, lambda: not screen._scan.instate(["disabled"]))
            screen._simulate_scan(screen._last_trace_code if scan == SCAN_OK else "WRONG")
        wait_until(app, lambda n=number: screen.ready_count >= n)

    wait_until(app, lambda: screen._lamps["CAMERA"].cget("text") == "CAMERA\nPASS")  # the PLC's own camera
    assert scan_results(screen) == [SCAN_OK, SCAN_OK, SCAN_NG, SCAN_OK]  # the newest on top
    assert screen._lot_count.cget("text") == "1 / 3"
    app.show_home()
    assert isinstance(app._screen, home.HomeScreen)
    rows = app.context.database.query("SELECT TD_OVERALL_STATUS, CAM1 FROM TBL_TEST_DATA ORDER BY ID")
    assert [(r["TD_OVERALL_STATUS"], r["CAM1"]) for r in rows] == [
        ("NG", "NG"), ("OK", "PASS"), ("NG", "NG"), ("OK", "PASS"), ("OK", "PASS"), ("OK", "PASS"),
    ]  # fmt: skip
    lots = app.context.lots.for_part("CBL-1001", date.today())
    assert [(lot.size, lot.is_printed) for lot in lots] == [(3, True), (1, True)]
    # log book start and end, four cable labels, two lot labels
    assert len(list((tmp_path / "prints").iterdir())) == 8
    assert any("starting label" in text for text in dialogs)
    assert any("ending label" in text for text in dialogs)


def test_the_label_scan_is_switched_after_a_login(app, dialogs, monkeypatch):
    purposes, user = [], None
    monkeypatch.setattr(test_console, "ask_login", lambda _, __, purpose: purposes.append(purpose) or user)
    screen, config = begin_testing(app), app.context.config
    switch = screen._scan_switch
    assert switch.instate(["selected"]) and not int(str(switch.cget("takefocus")))  # not for a scanner's keys

    switch.invoke()  # nobody logs in
    assert switch.instate(["selected"]) and config.label_scan and screen._engine.scans_label

    user = "demo"
    switch.invoke()
    assert switch.instate(["!selected"]) and "OFF" in switch.cget("text")
    assert not Config.load(config.path).label_scan  # also after a restart
    screen._simulate(good=True)
    wait_until(app, lambda: switch.instate(["disabled"]))  # not in the middle of a cable
    wait_until(app, lambda: screen.ready_count == 1)
    assert scan_results(screen) == ["OFF"] and screen._scan.instate(["disabled"]) and not screen._alerts.texts

    switch.invoke()
    assert switch.instate(["selected"]) and Config.load(config.path).label_scan
    screen._simulate(good=True)
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 2)
    assert scan_results(screen) == [SCAN_OK, "OFF"]
    assert purposes == [f"to switch the label scan {word}" for word in ("off", "off", "on")]
    done = app.context.actions.between(date.today(), date.today(), employee="demo")
    assert [row["OL_ACTION"] for row in done] == ["LABEL_SCAN_ON", "LABEL_SCAN_OFF"]
    app.show_home()


def test_a_label_that_has_to_be_scanned_ends_the_login(app, dialogs, monkeypatch):
    """Else the label could not be scanned in time."""
    screen = begin_testing(app)

    def wait_window(page):
        app.update()
        assert not screen.winfo_ismapped()
        screen._simulate(good=True)
        wait_until(app, lambda: not page.winfo_exists())

    monkeypatch.setattr(LoginPage, "wait_window", wait_window)
    screen._scan_switch.invoke()
    app.update()
    assert screen.winfo_ismapped() and app.context.config.label_scan
    assert not screen._scan.instate(["disabled"])
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 1)
    assert scan_results(screen) == [SCAN_OK]
    app.show_home()


def test_starting_the_machine_on_the_screen(app, dialogs):
    app.show(TestScreen)
    assert app._screen._start.instate(["disabled"])  # no part yet
    screen = begin_testing(app)
    for number in (1, 2):  # the simulated machine gets good cables, also as the first
        wait_until(app, lambda: screen._start.instate(["!disabled"]))
        screen._start.invoke()
        assert screen._start.instate(["disabled"])
        wait_until(app, lambda: not screen._scan.instate(["disabled"]))
        assert screen._start.instate(["disabled"])
        screen._simulate_scan(screen._last_trace_code)
        wait_until(app, lambda n=number: screen.ready_count >= n)
    assert scan_results(screen) == [SCAN_OK] * 2
    assert not int(screen._start.cget("takefocus"))  # the Enter of a scanner cannot start the machine
    app.show_home()


@pytest.fixture
def scans(app):
    received = []
    entry = ScanEntry(app.content, received.append, lambda: received.append("started"))
    entry.pack()
    entry.open()
    return entry, received


def test_scanner_without_enter_is_submitted_when_it_stops(app, scans):
    entry, received = scans
    for character in "T123":
        entry.insert("end", character)
    wait_until(app, lambda: len(received) == 2, seconds=2)
    assert received == ["started", "T123"]


def test_text_arriving_in_one_piece_is_submitted(app, scans):
    entry, received = scans
    entry.insert("end", "T123")
    wait_until(app, lambda: len(received) == 2, seconds=2)
    assert received == ["started", "T123"]


def test_typing_by_hand_waits_for_enter(app, scans):
    entry, received = scans
    for character in "123":
        entry.insert("end", character)
        end = time.monotonic() + 0.2
        while time.monotonic() < end:
            app.update()
    assert received == ["started"]
    entry.submit()
    assert received == ["started", "123"]


def test_moving_on_to_the_next_model(app, dialogs, tmp_path):
    screen = begin_testing(app)
    screen._simulate(good=False)
    wait_until(app, lambda: screen.ready_count == 1)
    screen._simulate(good=True)
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    assert screen._next.instate(["disabled"])  # not in the middle of a cable
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 2)

    screen._next.invoke()
    assert screen._message.cget("text") == "Please validate the NG cable"
    screen._simulate(good=True)
    wait_until(app, lambda: screen.ready_count == 3)
    assert app._screen is screen
    screen._simulate(good=False)
    wait_until(app, lambda: app._screen is not screen)

    # The old part is closed properly, and the new screen starts with the employee code.
    assert [lot.size for lot in app.context.lots.for_part("CBL-1001", date.today())] == [1]
    assert any("ending label" in text for text in dialogs)
    following = app._screen
    assert isinstance(following, TestScreen) and not following._employee.instate(["disabled"])
    following._check_employee("1234")
    following._employee.text.set("1234")
    following._start_session("B2")
    assert "CBL-2002" in following._part_name.cget("text")
    app.show_home()


def test_a_wrong_alc_code_can_be_changed_before_production(app, dialogs):
    screen = begin_testing(app)
    screen._next.invoke()
    assert isinstance(app._screen, TestScreen) and app._screen is not screen
    assert not any("ending label" in text for text in dialogs)


def test_registered_employees_can_test(app, tmp_path):
    employees = app.context.employees
    employees.add(Employee("E100", "New person"), "secret")
    app.show(TestScreen)
    screen = app._screen
    screen._employee.text.set("e100")
    screen._employee.submit()
    assert screen._employee.get() == "E100" and not screen._alerts.texts
    screen._start_session("A1")
    assert screen._setup.employee_code == "E100"
    app.show_home()

    employees.deactivate("E100")
    app.show(TestScreen)
    app._screen._check_employee("E100")
    assert "NOT AUTHORIZED" in app._screen._alerts.texts[0]
    app.show_home()

    app.context.files = StationFiles(tmp_path)  # without a list, those who are registered can still test
    app.show(TestScreen)
    app._screen._check_employee("1234")
    assert "EmployeeCodes.txt" in app._screen._alerts.texts[0] and app._screen._alc.instate(["disabled"])
    app._screen._check_employee("demo")
    assert app._screen._alc.instate(["!disabled"])


def test_unknown_employee_and_alc_code_are_refused(app):
    app.show(TestScreen)
    screen = app._screen
    screen._check_employee("0000")
    assert "NOT AUTHORIZED" in screen._alerts.texts[0]
    screen._check_employee("1234")
    screen._start_session("NOPE")
    assert screen._engine is None
    assert "Cannot start" in screen._alerts.texts[0]
    assert not screen._alc.instate(["disabled"])  # ready for another try


def test_unreachable_machine_is_reported(app):
    def broken():
        raise RigError("PLC: cannot open COM1")

    app.context.create_rig = broken
    screen = start_session(app)
    assert "cannot open COM1" in screen._alerts.texts[0]
    app.show_home()


def test_editing_a_part_keeps_its_labels_and_limits(app, monkeypatch):
    monkeypatch.setattr(model_settings, "ask_login", lambda *_: "demo")
    app.show(model_settings.ModelSettingsScreen)
    screen = app._screen
    before = app.context.models.by_part_number("CBL-1001")
    screen._edit(before)
    assert screen._entries["part_number"].instate(["disabled"])
    screen._entries["model_name"].delete(0, "end")
    screen._entries["model_name"].insert(0, "Renamed")
    screen._save()
    after = app.context.models.by_part_number("CBL-1001")
    assert after.model_name == "Renamed"
    assert after.specs == before.specs
    assert [s for s in after.sensors if s.is_used] == [s for s in before.sensors if s.is_used]


def test_editing_an_employee_without_a_password_keeps_it(app, dialogs, monkeypatch):
    monkeypatch.setattr(admin, "ask_login", lambda *_: "demo")
    app.show(admin.AdminScreen)
    screen = app._screen
    screen._edit(screen._people[0])
    screen._delete()
    assert "last employee" in dialogs[-1]
    screen._fields["department"].insert(0, "Quality")
    screen._save()
    assert "all the details" in dialogs[-1]
    screen._fields["designation"].insert(0, "Lead")
    screen._fields["mobile_number"].insert(0, "123")
    screen._save()
    assert app.context.employees.active() == [Employee("demo", "Demo user", "Lead", "Quality", "123")]
    assert app.context.employees.check_password("demo", "demo")


def test_sensor_labels_can_be_reset(app, monkeypatch):
    monkeypatch.setattr(model_settings, "ask_login", lambda *_: "demo")
    app.show(model_settings.ModelSettingsScreen)
    screen = app._screen
    screen._edit(app.context.models.by_part_number("CBL-1001"))
    assert sum(sensor.is_used for sensor in screen._sensors) == 2
    screen._reset_sensors()
    assert len(screen._sensors) == 16 and not any(sensor.is_used for sensor in screen._sensors)
    assert screen._sensor_texts["on_text"].get() == ""
    screen._save()
    assert not any(sensor.is_used for sensor in app.context.models.by_part_number("CBL-1001").sensors)


def test_a_part_without_sensor_labels_can_be_saved_and_tested(app, dialogs, tmp_path, monkeypatch):
    folder = tmp_path / "station_files"
    shutil.copytree(app.context.files.folder, folder)
    for name in ("InputSensors.txt", "partlabels.txt"):  # a machine without sensors
        (folder / name).write_text("")
    app.context.files = StationFiles(folder)

    monkeypatch.setattr(model_settings, "ask_login", lambda *_: "demo")
    app.show(model_settings.ModelSettingsScreen)
    screen = app._screen
    for key, text in (("part_number", "CBL-9"), ("model_name", "No sensors"), ("alc_code", "Z9")):
        screen._entries[key].insert(0, text)
    screen._plc_address.set(screen._plc_address.cget("values")[0])
    screen._template.set("cable_label.prn")
    screen._show_image_path(app.context.models.by_part_number("CBL-1001").image_path)
    for key, text in zip(screen._spec_entries, ("L1", "Pull load", "kgf", "9", "26", "10", "25")):
        field = screen._spec_entries[key]
        field.set(text) if key == "device" else field.insert(0, text)
    screen._put_spec()
    screen._save()
    assert "Part CBL-9 is saved" in dialogs[-1]

    app.context.models.save_lot_settings("CBL-9", LotSettings("lot_label.prn", 3))
    screen = begin_testing(app, "Z9")
    assert screen._picture._labels == {}
    screen._simulate(good=True)
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 1)
    assert scan_results(screen) == [SCAN_OK]
    app.show_home()


def test_choosing_a_part_shows_and_locks_its_status(app):
    app.context.models.deactivate("CBL-2002", "demo")
    app.show(work_data.WorkDataScreen)
    screen = app._screen
    for part, status, locked in (("CBL-1001", "ACTIVE", True), ("CBL-2002", "INACTIVE", True), ("ALL", "ALL", False)):
        screen._part.set(part)
        screen._show_part_status()
        assert screen._status.get() == status
        assert screen._status.instate(["disabled"]) == locked


def test_the_manual_is_shown_without_leftover_markup(app):
    app.show(manual.ManualScreen)
    screen = app._screen
    text = screen._text.get("1.0", "end")
    assert "**" not in text.replace("***", "") and "\\" not in text and "![" not in text and "\n#" not in text
    assert len(screen._pictures) == 1
    entries = screen._contents.get_children()
    assert len(entries) == len(screen._sections) == manual.MANUAL.read_text(encoding="utf-8").count("\n## ")
    for entry, position in zip(entries, screen._sections):
        assert screen._text.get(position, f"{position} lineend") == screen._contents.item(entry, "text")
    screen._contents.selection_set(entries[5])
    app.update()
    assert screen._text.index("@0,0") == screen._sections[5]
