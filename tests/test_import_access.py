"""The import is tested with a stand-in for the Access file, not with a real one."""

import base64
import hashlib
from datetime import date, datetime

import pytest

from eol_tester.data.employees import Employees
from eol_tester.data.models import Models
from eol_tester.data.tests import ReportFilter, TestRecords
from eol_tester.import_access import TABLES, ImportFailed, import_all


def old_password(text, salt=b"12345678"):
    return base64.b64encode(hashlib.sha512(text.encode() + salt).digest() + salt).decode()


class FakeAccess:
    def __init__(self):
        self.tables = {table: [] for table in TABLES}
        day = datetime(2026, 5, 4)
        self.tables["EMPLOYEE_INFO"] = [
            {"ID": 7, "EMPLOYEE_FULL_NAME": "Asha", "EMPLOYEE_NUMBER": "E1", "PASSWORD": old_password("pw"),
             "DESIGNATION": None, "IS_ACTIVE": True},
        ]  # fmt: skip
        self.tables["TBL_MODEL_MASTER"] = [
            {"ID": 3, "MM_PART_NUMBER": "P1 ", "MM_MODEL_NAME": "Cable", "MM_ALC_CODE": "A1", "MM_STATUS": -1,
             "MM_OLD_FIELD": "x"},
        ]  # fmt: skip
        self.tables["TBL_MODEL_SPECIFICATION"] = [
            {"MS_PART_NUMBER": "P1", "MS_DEVICE": "L1", "MS_DESCRIPTION": "Load", "MS_UNIT": "kgf",
             "MS_MASTER_MIN": 1, "MS_MASTER_MAX": 9, "MS_NORMAL_MIN": 2, "MS_NORMAL_MAX": 8},
        ]  # fmt: skip
        self.tables["TBL_TEST_DATA"] = [
            {"ID": n, "TD_MACHINE_ID": "PB1", "TD_PART_NUMBER": "P1", "TD_LOT_NUMBER": f"{n:07d}",
             "TD_RECORD_DATE": day, "TD_DATETIME": day.replace(hour=9), "L1": 5.5, "TD_OVERALL_STATUS": "OK"}
            for n in range(1, 1203)
        ]  # fmt: skip

    def columns(self, table):
        rows = self.tables[table]
        return list(rows[0]) if rows else ["ID"]

    def rows(self, table, columns):
        for row in self.tables[table]:
            yield tuple(row[column] for column in columns)


def test_everything_is_copied_and_usable(db):
    report = import_all(FakeAccess(), db)
    assert report.copied["TBL_TEST_DATA"] == 1202 and not report.rejected
    assert report.ignored_columns == {"TBL_MODEL_MASTER": ["MM_OLD_FIELD"]}
    assert Employees(db).check_password("E1", "pw")
    assert not Employees(db).check_password("E1", "other")
    (model,) = Models(db).active()
    assert model.part_number == "P1"
    assert Models(db).by_part_number("P1").specs[0].normal_max == 8
    rows = TestRecords(db).report(ReportFilter(date(2026, 5, 4), date(2026, 5, 4)))
    assert len(rows) == 1202 and rows[0]["TD_LOT_NUMBER"] == "0000001"


def test_a_bad_row_stops_the_whole_import(db):
    source = FakeAccess()
    source.tables["EMPLOYEE_INFO"] *= 2  # the same employee twice
    source.tables["TBL_TEST_DATA"][700]["TD_OVERALL_STATUS"] = None
    with pytest.raises(ImportFailed) as error:
        import_all(source, db)
    assert "EMPLOYEE_INFO (7, Asha, E1" in str(error.value) and "TBL_TEST_DATA (701" in str(error.value)
    assert source.tables["EMPLOYEE_INFO"][0]["PASSWORD"] not in str(error.value)
    assert db.value("SELECT COUNT(*) FROM TBL_TEST_DATA") == 0
    assert Employees(db).active() == []

    report = import_all(source, db, skip_rejected=True)
    assert len(report.rejected) == 2 and report.copied["TBL_TEST_DATA"] == 1201


def test_existing_data_is_never_mixed_with_an_import(db):
    import_all(FakeAccess(), db)
    with pytest.raises(ImportFailed, match="already contains data"):
        import_all(FakeAccess(), db)


def test_a_missing_table_is_reported(db):
    source = FakeAccess()
    source.columns = lambda table: []
    with pytest.raises(ImportFailed, match="no table EMPLOYEE_INFO"):
        import_all(source, db)
