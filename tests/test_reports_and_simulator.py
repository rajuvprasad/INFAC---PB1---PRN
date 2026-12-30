import csv
import math
from datetime import date, datetime, timedelta

import pytest

from eol_tester import reports
from eol_tester.config import Config
from eol_tester.data.models import Models
from eol_tester.data.tests import ReportFilter, TestRecords
from eol_tester.domain import Model, Spec, evaluate
from eol_tester.hardware.rig import RigCallbacks
from eol_tester.hardware.simulator import SimulatedRig
from eol_tester.station_files import StatusAddresses

TODAY = date(2026, 6, 30)


@pytest.fixture
def records(db):
    Models(db).add(Model("PART-1", "Cable", "A1"), "1")
    with db.transaction() as cursor:
        for number, age in enumerate((0, 59, 60, 95, 130), start=1):
            when = datetime(2026, 6, 30, 8, 0) - timedelta(days=age)
            cursor.execute(
                "INSERT INTO TBL_TEST_DATA (TD_MACHINE_ID, TD_EMPLOYEE_CODE, TD_PART_NUMBER, TD_LOT_NUMBER,"
                " TD_TRACEABILITY_CODE, TD_DATETIME, TD_RECORD_DATE, L1, TD_OVERALL_STATUS)"
                " VALUES ('PB1', '1234', %s, %s, %s, %s, %s, 12.5, 'OK')",
                # The oldest one belongs to a part that no longer exists.
                ("PART-1" if age < 130 else "GONE", f"{number:07d}", f"T{number}", when, when.date()),
            )
    return TestRecords(db)


def station(folder):
    return Config(
        path=folder / "config.ini",
        machine_id="PB1",
        archive_folder_1=str(folder / "a"),
        archive_folder_2=str(folder / "b"),
    )


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_export_keeps_leading_zeros_for_excel(records, tmp_path):
    path = tmp_path / "new folder" / "report.csv"
    reports.write_csv(path, records.report(ReportFilter(start=TODAY, end=TODAY)))
    (row,) = read(path)
    assert row["LOT NUMBER"] == '="0000001"'
    assert row["ALC"] == "A1" and row["L1"] == "12.5" and row["L2"] == ""


def test_archive_writes_every_row_it_deletes(records, tmp_path):
    path, deleted = reports.archive_and_delete(records, 60, TODAY, tmp_path)
    assert deleted == 3
    assert {row["TRACEABILITY CODE"] for row in read(path)} == {"T3", "T4", "T5"}
    assert records.totals()[0] == 2


def test_archive_deletes_nothing_when_the_file_cannot_be_written(records, tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("in the way")
    with pytest.raises(OSError):
        reports.archive_and_delete(records, 60, TODAY, blocked)
    assert records.totals()[0] == 5


def test_start_up_copy_goes_to_both_folders_once_a_day(records, tmp_path):
    config = station(tmp_path)
    path = reports.copy_old_records(records, config, TODAY)
    assert path.name == "PB1_Archive_20260630.csv"
    assert len(read(tmp_path / "a" / path.name)) == len(read(tmp_path / "b" / path.name)) == 2
    assert records.totals()[0] == 5
    assert reports.copy_old_records(records, config, TODAY) is None


def test_start_up_copy_waits_until_something_is_old_enough(records, tmp_path):
    config = station(tmp_path)
    assert reports.copy_old_records(records, config, TODAY - timedelta(days=10)) is None
    assert not (tmp_path / "a").exists()


@pytest.mark.parametrize("good", [True, False])
def test_simulated_cable_has_the_requested_result(good):
    specs = [Spec("L1", "Load", "kgf", 0, 0, 10, 25), Spec("P1", "Length", "mm", 0, 0, -1, 1)]
    status = StatusAddresses(*range(1, 12))
    rig = SimulatedRig(status, speed=0.02)
    peaks, lengths = {}, []
    rig.open(
        RigCallbacks(
            on_load=lambda device, value: peaks.update({device: max(value, peaks.get(device, -math.inf))}),
            on_lengths=lengths.extend,
            on_error=lambda text: pytest.fail(text),
        )
    )
    rig.run_cable(specs, good)
    while rig.is_busy:
        rig.request_loads(["L1"])
    results = evaluate(specs, {"L1": peaks["L1"], "P1": lengths[0]})
    assert all(result.ok for result in results) == good
    assert rig.read_coils([status.home, status.result_ok, status.result_ng]) == [True, good, not good]
