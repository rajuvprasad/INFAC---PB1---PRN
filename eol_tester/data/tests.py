from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any

from mysql.connector import errorcode

from ..db import Database, Error, Row
from ..domain import DEVICES

SCAN_OK = "OK"
SCAN_NG = "NG"
SCAN_MISSING = "***"
SCAN_OFF = "OFF"  # scanning was switched off

GRAPH_POINTS = 1000


@dataclass(frozen=True)
class SavedCable:
    serial: str
    trace_code: str
    record_id: int = 0


def make_trace_code(when: datetime, machine_id: str, serial: int) -> str:
    """For example 261230I1G1A0000042: date, machine digit, running serial."""
    return f"{when:%y%m%d}I{machine_id[2:]}G1A{serial:07d}"


@dataclass(frozen=True)
class ReportFilter:
    start: date
    end: date
    part_number: str | None = None
    result: str | None = None
    part_active: bool | None = None


class TestRecords:
    """Every tested cable, and the running serial number per part and day."""

    __test__ = False  # not a pytest class

    def __init__(self, db: Database):
        self._db = db

    # ----- saving -----

    def save_ok(
        self,
        *,
        machine_id: str,
        part_number: str,
        readings: dict[str, float],
        camera: str,
        employee_code: str,
        when: datetime,
        camera_2: str = "",
    ) -> SavedCable:
        """Save a good cable and give it the next serial of the day.

        The serial is taken inside the same transaction as the insert, so two
        cables can never share a trace code and a failed save does not use one up.
        """
        when = when.replace(microsecond=0)
        with self._db.transaction() as cursor:
            cursor.execute(
                "SELECT RUNNING_LOT_NUMBER FROM TBL_PART_RUNNING_SERIAL"
                " WHERE PART_NUMBER = %s AND TEST_DAY_DATE = %s FOR UPDATE",
                (part_number, when.date()),
            )
            row = cursor.fetchone()
            serial = int(row["RUNNING_LOT_NUMBER"]) + 1 if row else 1
            saved = SavedCable(f"{serial:07d}", make_trace_code(when, machine_id, serial))

            record_id = self._insert(
                cursor, machine_id, part_number, readings, camera, camera_2, employee_code, when, "OK", saved
            )
            cursor.execute(
                "INSERT INTO TBL_PART_RUNNING_SERIAL (PART_NUMBER, TEST_DAY_DATE,"
                " TEST_DAY_LAST_DATE_TIME, TRACEABILITY_CODE, RUNNING_LOT_NUMBER)"
                " VALUES (%s, %s, %s, %s, %s) AS new ON DUPLICATE KEY UPDATE"
                " TEST_DAY_LAST_DATE_TIME = new.TEST_DAY_LAST_DATE_TIME,"
                " TRACEABILITY_CODE = new.TRACEABILITY_CODE,"
                " RUNNING_LOT_NUMBER = new.RUNNING_LOT_NUMBER",
                (part_number, when.date(), when, saved.trace_code, saved.serial),
            )
        return replace(saved, record_id=record_id)

    def save_ng(
        self,
        *,
        machine_id: str,
        part_number: str,
        readings: dict[str, float],
        camera: str,
        employee_code: str,
        when: datetime,
        camera_2: str = "",
    ) -> int:
        """Save a bad cable and return the ID of its record."""
        with self._db.transaction() as cursor:
            return self._insert(
                cursor,
                machine_id,
                part_number,
                readings,
                camera,
                camera_2,
                employee_code,
                when.replace(microsecond=0),
                "NG",
                None,
            )

    @staticmethod
    def _insert(
        cursor, machine_id, part_number, readings, camera, camera_2, employee_code, when, status, saved
    ) -> int:
        values = [readings.get(device) for device in DEVICES]
        values = [None if v is None or math.isnan(v) else v for v in values]
        cursor.execute(
            "INSERT INTO TBL_TEST_DATA (TD_MACHINE_ID, TD_PART_NUMBER, TD_LOT_NUMBER,"
            " TD_TRACEABILITY_CODE, TD_RECORD_DATE, TD_DATETIME, L1, L2, L3, L4, P1, P2, P3, P4,"
            " CAM1, CAM2, TD_OVERALL_STATUS, TD_EMPLOYEE_CODE)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                machine_id,
                part_number,
                saved.serial if saved else None,
                saved.trace_code if saved else None,
                when.date(),
                when,
                *values,
                camera or None,
                camera_2 or None,
                status,
                employee_code,
            ),
        )
        return cursor.lastrowid

    # ----- the cameras' pictures -----

    def save_picture(self, record_id: int, camera: str, picture: bytes) -> None:
        self._db.execute(
            "INSERT INTO TBL_TEST_IMAGES (TI_RESULT_ID, TI_CAMERA, TI_IMAGE) VALUES (%s, %s, %s)",
            (record_id, camera, picture),
        )

    def pictures(self, record_id: int) -> dict[str, bytes]:
        """Camera -> its picture of the cable. The pictures are deleted with their record."""
        try:
            rows = self._db.query(
                "SELECT TI_CAMERA, TI_IMAGE FROM TBL_TEST_IMAGES WHERE TI_RESULT_ID = %s ORDER BY TI_CAMERA",
                (record_id,),
            )
        except Error as error:
            if error.errno == errorcode.ER_NO_SUCH_TABLE:  # a database from before the cameras
                return {}
            raise
        return {row["TI_CAMERA"]: bytes(row["TI_IMAGE"]) for row in rows}

    def set_scan_result(self, part_number: str, trace_code: str, result: str) -> None:
        self._db.execute(
            "UPDATE TBL_TEST_DATA SET TD_BARCODE_SCAN_RESULT = %s WHERE TD_PART_NUMBER = %s"
            " AND TD_TRACEABILITY_CODE = %s AND TD_BARCODE_SCAN_RESULT IS NULL",
            (result, part_number, trace_code),
        )

    # ----- the test screen -----

    def good_cables(self, part_number: str, day: date) -> list[Row]:
        """Today's good cables, newest first."""
        return self._db.query(
            "SELECT * FROM TBL_TEST_DATA WHERE TD_PART_NUMBER = %s AND TD_RECORD_DATE = %s"
            " AND TD_OVERALL_STATUS = 'OK' ORDER BY ID DESC",
            (part_number, day),
        )

    def recent_readings(self, part_number: str, day: date) -> list[Row]:
        """The last readings of the day for the graphs, oldest first."""
        rows = self._db.query(
            f"SELECT L1, L2, L3, L4, P1, P2, P3, P4 FROM TBL_TEST_DATA"
            f" WHERE TD_PART_NUMBER = %s AND TD_RECORD_DATE = %s ORDER BY ID DESC LIMIT {GRAPH_POINTS}",
            (part_number, day),
        )
        return rows[::-1]

    def days_since_last_test(self, today: date) -> int | None:
        """Negative when the PC clock is behind the last recorded test."""
        last = self._db.value("SELECT MAX(TEST_DAY_DATE) FROM TBL_PART_RUNNING_SERIAL")
        return (today - last).days if last else None

    # ----- reports and archiving -----

    _REPORT = (
        "SELECT t.*, m.MM_ALC_CODE, m.MM_MODEL_NAME FROM TBL_TEST_DATA t"
        " LEFT JOIN TBL_MODEL_MASTER m ON m.MM_PART_NUMBER = t.TD_PART_NUMBER"
    )
    _REPORT_ORDER = " ORDER BY t.TD_PART_NUMBER, t.TD_RECORD_DATE, t.ID"

    def report(self, criteria: ReportFilter) -> list[Row]:
        where = ["t.TD_RECORD_DATE BETWEEN %s AND %s"]
        params: list[Any] = [criteria.start, criteria.end]
        if criteria.part_number:
            where.append("t.TD_PART_NUMBER = %s")
            params.append(criteria.part_number)
        if criteria.result:
            where.append("t.TD_OVERALL_STATUS = %s")
            params.append(criteria.result)
        if criteria.part_active is not None:
            where.append("m.MM_STATUS = %s")
            params.append(criteria.part_active)
        return self._db.query(
            f"{self._REPORT} WHERE {' AND '.join(where)}{self._REPORT_ORDER}", tuple(params)
        )

    def totals(self) -> tuple[int, date | None]:
        """Number of records and the date of the oldest one."""
        row = self._db.query_one("SELECT COUNT(*) AS n, MIN(TD_RECORD_DATE) AS oldest FROM TBL_TEST_DATA")
        return row["n"], row["oldest"]

    def count_older_than(self, days: int, today: date) -> int:
        return self._db.value(
            "SELECT COUNT(*) FROM TBL_TEST_DATA WHERE TD_RECORD_DATE <= %s",
            (today - timedelta(days=days),),
        )

    def older_than(self, days: int, today: date) -> list[Row]:
        return self._db.query(
            f"{self._REPORT} WHERE t.TD_RECORD_DATE <= %s{self._REPORT_ORDER}",
            (today - timedelta(days=days),),
        )

    def delete(self, ids: list[int]) -> int:
        """Delete exactly these records, all or none."""
        deleted = 0
        with self._db.transaction() as cursor:
            for start in range(0, len(ids), 1000):
                chunk = ids[start : start + 1000]
                marks = ", ".join(["%s"] * len(chunk))
                cursor.execute(f"DELETE FROM TBL_TEST_DATA WHERE ID IN ({marks})", tuple(chunk))
                deleted += cursor.rowcount
        return deleted
