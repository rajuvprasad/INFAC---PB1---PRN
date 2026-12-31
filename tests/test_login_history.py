"""What the login history stores and finds. The page that shows it is in test_ui_app_settings.py."""

from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from eol_tester.config import Config, DatabaseConfig
from eol_tester.data.actions import LOGIN, REFUSED, ActionLog
from eol_tester.data.employees import Employee, Employees
from eol_tester.db import Database

TODAY = date.today()


@pytest.fixture
def log(db):
    Employees(db).add(Employee("E100", "Asha"), "x")
    return ActionLog(db, Config(path=Path("config.ini"), machine_id="PB1"))


def actions(rows):
    return [row["OL_ACTION"] for row in rows]


def test_the_newest_is_first_and_has_the_name(log):
    log.add(LOGIN, "Open Admin", employee="E100")
    log.add("PART_CHANGED", "Picture", employee="gone", part="CBL-1")
    log.add("PORTS_CHANGED", "PLC")
    newest, middle, oldest = log.between(TODAY, TODAY)
    assert (oldest["OL_EMPLOYEE_CODE"], oldest["NAME"], oldest["OL_MACHINE_ID"]) == ("E100", "Asha", "PB1")
    assert (middle["OL_EMPLOYEE_CODE"], middle["NAME"], middle["OL_PART_NUMBER"]) == ("gone", "", "CBL-1")
    assert newest["OL_DESCRIPTION"] == "PLC" and newest["OL_EMPLOYEE_CODE"] == ""
    assert abs(newest["OL_DATETIME"] - datetime.now()) < timedelta(minutes=1)
    assert log.employees() == ["E100", "gone"]


def test_only_the_days_the_person_and_the_kind_asked_for(log, db):
    log.add(LOGIN, employee="E100")
    log.add(REFUSED, employee="demo")
    log.add("PART_ADDED", employee="E100")
    assert actions(log.between(TODAY, TODAY, logins=True)) == [REFUSED, LOGIN]
    assert actions(log.between(TODAY, TODAY, logins=False)) == ["PART_ADDED"]
    assert actions(log.between(TODAY, TODAY, employee="E100")) == ["PART_ADDED", LOGIN]
    assert log.between(TODAY - timedelta(days=9), TODAY - timedelta(days=1)) == []

    db.execute("UPDATE TBL_OPERATOR_LOG SET OL_DATETIME = %s", (datetime(2026, 3, 5, 23, 59, 59),))
    assert len(log.between(date(2026, 3, 1), date(2026, 3, 5))) == 3, "the last day counts until midnight"


def test_a_long_description_is_cut_and_not_refused(log):
    log.add("PART_CHANGED", "ä" * 900, employee="9" * 80, part="P" * 200)
    row = log.between(TODAY, TODAY)[0]
    assert len(row["OL_DESCRIPTION"]) == 500 and row["OL_DESCRIPTION"].endswith("ä…")


def test_a_database_from_before_the_history_gets_its_table(log, db):
    db.execute("DROP TABLE TBL_OPERATOR_LOG")
    assert log.between(TODAY, TODAY) == [] and log.employees() == []
    log.add(LOGIN, employee="E100")
    assert actions(log.between(TODAY, TODAY)) == [LOGIN]


def test_work_goes_on_when_nothing_can_be_recorded(capsys):
    nowhere = Database(DatabaseConfig("127.0.0.1", 1, "nobody", "", "nothing"))
    ActionLog(nowhere, Config(path=Path("config.ini"))).add(LOGIN, "Open Admin", employee="E100")
    assert "Not in the login history: E100 LOGIN" in capsys.readouterr().out
