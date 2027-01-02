"""Alerts that stay until they are read, and the questions before anything that cannot be undone."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from eol_tester import db as database_module
from eol_tester import engine as events
from eol_tester.config import PortConfig
from eol_tester.data.tests import TestRecords
from eol_tester.domain import LotSettings
from eol_tester.ui import admin, home, lot_labels, model_settings, port_settings, work_data
from eol_tester.ui.lot_labels import LotLabelsScreen
from eol_tester.ui.port_settings import PLC, PortSettingsScreen
from eol_tester.ui.test_console import TestScreen
from eol_tester.ui.widgets import confirm

from .test_ui import app, begin_testing, dialogs, start_session, wait_until  # noqa: F401 - the fixtures

# ruff: noqa: F811


def test_enter_never_means_yes(app, dialogs):
    """A barcode scanner types Enter."""
    confirm("Title", "Question?", parent=app)
    assert dialogs.options["default"] == "no"


# ----- alerts -----


def test_alerts_do_not_hide_each_other(app):
    app.show(TestScreen)
    screen = app._screen
    screen._handle(events.Alert("Cable not saved", "Test it again."))
    screen._handle(events.RigFault("PLC: no answer", "plc"))
    screen._handle(events.RigFault("L1: gone", "loads"))
    assert screen._alerts.winfo_manager() and screen._alerts._more.cget("text") == "+2 more"
    assert "L1: gone" in screen._alerts._text.cget("text")

    screen._handle(events.RigFault("", "plc"))  # over: only this one goes
    assert [text.split("  ")[1] for text in screen._alerts.texts] == [
        "Machine: L1: gone", "Cable not saved: Test it again.",
    ]  # fmt: skip
    screen._alerts._dismiss()
    assert "Cable not saved" in screen._alerts._text.cget("text")
    screen._handle(events.Alert("Cable not saved", "Test it again."))  # the same again
    assert len(screen._alerts.texts) == 1
    screen._alerts._dismiss()
    assert not screen._alerts.winfo_manager()


def test_a_failed_copy_of_old_records_is_shown_on_the_main_menu(app, monkeypatch):
    def fail(*_):
        raise OSError("disk E: is missing")

    monkeypatch.setattr(home.reports, "copy_old_records", fail)
    app.show_home()
    app._screen._copy_old_records()
    app._screen._watch_copy()
    assert app._screen._notice.winfo_manager() and "disk E: is missing" in app._screen._notice.cget("text")


# ----- the test session -----


def in_production(app):
    screen = begin_testing(app)
    screen._simulate(good=False)
    wait_until(app, lambda: screen.ready_count == 1)
    return screen


def test_a_session_is_not_ended_by_accident(app, dialogs):
    screen = in_production(app)
    dialogs.yes = False
    app.show_home()
    assert "End the session" in dialogs[-1]
    assert app._screen is screen and screen._engine is not None
    screen._simulate(good=True)  # testing just goes on
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 2)
    app.close()  # the window's X asks too
    assert app._screen is screen

    dialogs.yes = True
    app.show_home()
    assert isinstance(app._screen, home.HomeScreen)


def test_leaving_before_production_asks_nothing(app, dialogs):
    start_session(app)
    app.show_home()
    assert isinstance(app._screen, home.HomeScreen) and dialogs == []


@pytest.mark.parametrize("leaves", [True, False])
def test_the_part_may_end_while_the_question_is_open(app, dialogs, monkeypatch, leaves):
    screen = in_production(app)
    screen._next.invoke()

    def answer_late(*_, **__):
        screen._simulate(good=False)
        wait_until(app, lambda: screen._has_ended)
        return leaves

    monkeypatch.setattr("eol_tester.ui.test_console.confirm", answer_late)
    app.show_home()
    wait_until(app, lambda: app._screen is not screen)
    assert isinstance(app._screen, home.HomeScreen if leaves else TestScreen)
    assert sum("as the ending label" in text for text in dialogs) == 1


# ----- settings -----


@pytest.fixture
def parts(app, monkeypatch):
    monkeypatch.setattr(model_settings, "ask_login", lambda *_: "demo")
    app.show(model_settings.ModelSettingsScreen)
    screen = app._screen
    app.update()
    return screen


def choose(app, screen, part):
    index = [model.part_number for model in screen._models].index(part)
    tree = screen._parts_table.tree
    tree.selection_set(tree.get_children()[index])
    app.update()


def retype(field, text):
    field.delete(0, "end")
    field.insert(0, text)


def test_unsaved_changes_to_a_part_are_not_lost(app, dialogs, parts):
    choose(app, parts, "CBL-1001")
    choose(app, parts, "CBL-2002")
    choose(app, parts, "CBL-1001")
    assert dialogs == []  # nothing was changed
    retype(parts._entries["model_name"], "Renamed")

    dialogs.yes = False
    choose(app, parts, "CBL-2002")
    assert "CBL-1001 are not saved" in dialogs[-1]
    assert parts._existing.part_number == "CBL-1001" and parts._entries["model_name"].get() == "Renamed"
    assert parts._models[parts._parts_table.selected_index].part_number == "CBL-1001"
    parts._new()
    app.show_home()
    assert len(dialogs) == 3 and app._screen is parts
    assert parts._entries["model_name"].get() == "Renamed"

    dialogs.yes = True
    app.show_home()
    assert isinstance(app._screen, home.HomeScreen)
    assert app.context.models.by_part_number("CBL-1001").model_name != "Renamed"


def test_new_limits_are_shown_before_they_are_saved(app, dialogs, parts):
    choose(app, parts, "CBL-1001")
    before = app.context.models.by_part_number("CBL-1001")
    parts._spec_table.tree.selection_set(parts._spec_table.tree.get_children()[0])
    app.update()
    retype(parts._spec_entries["normal_max"], "99")

    dialogs.yes = False
    parts._save()
    assert "Add / replace" in dialogs[-1]  # typed, but not in the list
    parts._put_spec()
    parts._sensors[0].on_text = "NEW TEXT"
    parts._save()
    first = before.specs[0]
    assert f"{first.device}: {first.normal_min:g} to {first.normal_max:g} {first.unit} → " in dialogs[-1]
    assert f"to 99 {first.unit}" in dialogs[-1] and "Sensor labels" in dialogs[-1]
    assert app.context.models.by_part_number("CBL-1001").specs == before.specs

    dialogs.yes = True
    parts._save()
    assert app.context.models.by_part_number("CBL-1001").specs[0].normal_max == 99


def test_deleting_a_part_can_be_refused(app, dialogs, parts):
    choose(app, parts, "CBL-1001")
    dialogs.yes = False
    parts._delete()
    assert app.context.models.is_active("CBL-1001")


def test_changing_the_machine_id_and_a_password(app, dialogs, monkeypatch):
    monkeypatch.setattr(admin, "ask_login", lambda *_: "demo")
    app.show(admin.AdminScreen)
    screen = app._screen
    dialogs.yes = False
    retype(screen._machine_id, "PB2")
    screen._save_machine_id()
    assert "from PB1 to PB2" in dialogs[-1] and app.context.config.machine_id == "PB1"
    screen._edit(screen._people[0])
    for key in ("designation", "department", "mobile_number", "password"):
        retype(screen._fields[key], "changed")
    screen._save()
    assert "change the password" in dialogs[-1] and app.context.employees.check_password("demo", "demo")

    dialogs.yes = True
    screen._save_machine_id()
    screen._save()
    assert app.context.config.machine_id == "PB2" and app.context.employees.check_password("demo", "changed")


def test_changing_the_ports(app, dialogs, monkeypatch):
    monkeypatch.setattr(port_settings, "ask_login", lambda *_: "demo")
    app.show(PortSettingsScreen)
    screen = app._screen
    screen._fields[PLC][0].set("COM7")
    dialogs.yes = False
    app.show_home()
    assert "leave without saving" in dialogs[-1] and app._screen is screen
    screen._save()  # nothing was set before, so there is nothing to ask
    assert app.context.config.plc == PortConfig("COM7", 9600) and "are saved" in dialogs[-1]

    screen._fields[PLC][0].set("COM8")
    screen._save()
    assert "PLC: COM7 at 9600 → COM8 at 9600" in dialogs[-1] and app.context.config.plc.port == "COM7"
    dialogs.yes = True
    screen._save()
    assert app.context.config.plc.port == "COM8"
    asked = len(dialogs)
    app.show_home()
    assert isinstance(app._screen, home.HomeScreen) and len(dialogs) == asked


def test_changing_the_lot_size_and_printing_a_lot_again(app, dialogs, tmp_path, monkeypatch):
    monkeypatch.setattr(lot_labels, "ask_login", lambda *_: "demo")
    screen = in_production(app)
    screen._simulate(good=True)
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count == 2)
    app.show(LotLabelsScreen)
    labels = app._screen
    printed = len(list((tmp_path / "prints").iterdir()))
    labels._table.tree.selection_set(labels._table.tree.get_children()[0])
    dialogs.yes = False
    labels._reprint()
    assert "already printed" in dialogs[-1] and len(list((tmp_path / "prints").iterdir())) == printed
    old = app.context.models.lot_settings("CBL-1001")
    labels._part.set("CBL-1001")
    labels._load_settings()
    retype(labels._size, "50")
    labels._save_settings()
    assert f"Lot size: {old.lot_size} → 50" in dialogs[-1]
    assert app.context.models.lot_settings("CBL-1001") == old

    dialogs.yes = True
    labels._save_settings()
    labels._reprint()
    assert app.context.models.lot_settings("CBL-1001") == LotSettings(old.template, 50)
    assert len(list((tmp_path / "prints").iterdir())) == printed + 1
    newest = app.context.actions.between(date.today(), date.today())[:2]
    assert [(row["OL_EMPLOYEE_CODE"], row["OL_ACTION"]) for row in newest] == [
        ("demo", "LOT_LABEL_PRINTED"), ("demo", "LOT_SIZE_CHANGED"),
    ]  # fmt: skip


def test_archiving_can_be_refused_and_a_failure_is_explained(app, dialogs, monkeypatch, tmp_path):
    monkeypatch.setattr(work_data, "ask_login", lambda *_: "demo")
    monkeypatch.setattr(work_data, "Path", SimpleNamespace(home=lambda: tmp_path))
    old = date.today() - timedelta(days=400)
    app.context.database.execute(
        "INSERT INTO TBL_TEST_DATA (TD_MACHINE_ID, TD_PART_NUMBER, TD_LOT_NUMBER, TD_TRACEABILITY_CODE,"
        " TD_RECORD_DATE, TD_DATETIME, TD_OVERALL_STATUS, TD_EMPLOYEE_CODE)"
        " VALUES ('PB1', 'CBL-1001', '0000001', 'T1', %s, %s, 'OK', '1234')", (old, old),
    )  # fmt: skip
    app.show(work_data.WorkDataScreen)
    screen = app._screen
    dialogs.yes = False
    screen._archive_records()
    assert "camera pictures" in dialogs[-1] and app.context.records.totals()[0] == 1

    dialogs.yes = True

    def fail(*_):
        raise database_module.Error("server has gone away")

    with monkeypatch.context() as patch:
        patch.setattr(TestRecords, "delete", fail)
        screen._archive_records()
    assert "They are all still there" in dialogs[-1] and app.context.records.totals()[0] == 1
    screen._archive_records()
    assert "were archived" in dialogs[-1] and app.context.records.totals()[0] == 0
