"""CSV files: the Work Data export, and the two ways old records are archived."""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path

from .config import Config
from .data.tests import TestRecords
from .db import Row

ARCHIVE_NOTICE_DAYS = 120
ARCHIVE_COPY_DAYS = 90

# Database column -> heading.
REPORT_COLUMNS = {
    "TD_MACHINE_ID": "MACHINE ID",
    "TD_EMPLOYEE_CODE": "EMPLOYEE CODE",
    "TD_PART_NUMBER": "PART NUMBER",
    "MM_ALC_CODE": "ALC",
    "TD_LOT_NUMBER": "LOT NUMBER",
    "TD_TRACEABILITY_CODE": "TRACEABILITY CODE",
    "TD_DATETIME": "CREATED DATE",
    "L1": "L1",
    "L2": "L2",
    "L3": "L3",
    "L4": "L4",
    "P1": "P1",
    "P2": "P2",
    "P3": "P3",
    "P4": "P4",
    "CAM1": "CAM1",
    "CAM2": "CAM2",
    "TD_OVERALL_STATUS": "RESULT",
    "TD_BARCODE_SCAN_RESULT": "SCAN RESULT",
}
# Excel would drop leading zeros from these, so they are written as ="0000042".
_TEXT_COLUMNS = {"TD_PART_NUMBER", "TD_LOT_NUMBER"}


def write_csv(path: Path, rows: list[Row]) -> None:
    """Write the report. The file only appears under its name once it is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    try:
        with partial.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["NO", *REPORT_COLUMNS.values()])
            for number, row in enumerate(rows, start=1):
                writer.writerow([number, *(_cell(key, row[key]) for key in REPORT_COLUMNS)])
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def _cell(key: str, value: object) -> object:
    if value is None:
        return ""
    return f'="{value}"' if key in _TEXT_COLUMNS else value


def archive_and_delete(records: TestRecords, days: int, today: date, folder: Path) -> tuple[Path, int]:
    """Move records at least `days` old into a CSV file. Nothing is deleted unless it was written."""
    rows = records.older_than(days, today)
    if not rows:
        raise ValueError("There are no records to archive")
    first, last = (min(r["TD_RECORD_DATE"] for r in rows), max(r["TD_RECORD_DATE"] for r in rows))
    path = folder / f"Archived_Data_{first:%Y%m%d}_{last:%Y%m%d}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    write_csv(path, rows)
    return path, records.delete([row["ID"] for row in rows])


def copy_old_records(records: TestRecords, config: Config, today: date) -> Path | None:
    """At start-up, copy ageing records to both archive folders, at most once a day.

    Runs when something is older than 120 days and then copies everything older
    than 90. The records stay in the database.
    """
    folders = [Path(config.archive_folder_1), Path(config.archive_folder_2)]
    name = f"{config.machine_id}_Archive_{today:%Y%m%d}.csv"
    if all((folder / name).exists() for folder in folders):
        return None
    if not records.count_older_than(ARCHIVE_NOTICE_DAYS + 1, today):
        return None
    rows = records.older_than(ARCHIVE_COPY_DAYS + 1, today)
    for folder in folders:
        write_csv(folder / name, rows)
    return folders[0] / name
