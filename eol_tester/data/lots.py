from __future__ import annotations

from datetime import date

from ..db import Database, Row
from ..domain import LotLabel


def _lot(row: Row) -> LotLabel:
    return LotLabel(
        part_number=row["PART_NUMBER"],
        model_name=row["MODEL_NAME"],
        work_date=row["WORK_DATE"],
        number=row["LOT_LABEL_NUMBER"],
        size=row["LOT_SIZE"],
        first_trace_code=row["STARTING_TRACEABILITY_CODE"],
        last_trace_code=row["ENDING_TRACEABILITY_CODE"],
        employee_code=row["EMPLOYEE_CODE"],
        print_time=row["LABEL_PRINT_TIME"],
        is_printed=bool(row["IS_PRINTED"]),
        serial=row["LOT_LABEL_SERIAL"],
    )


class Lots:
    def __init__(self, db: Database):
        self._db = db

    def add(self, lot: LotLabel) -> None:
        self._db.execute(
            "INSERT INTO TBL_PRODUCTION_LOT_LABELS (PART_NUMBER, MODEL_NAME, WORK_DATE,"
            " LOT_LABEL_SERIAL, LOT_LABEL_NUMBER, LOT_SIZE, STARTING_TRACEABILITY_CODE,"
            " ENDING_TRACEABILITY_CODE, EMPLOYEE_CODE, IS_PRINTED, LABEL_PRINT_TIME)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                lot.part_number,
                lot.model_name,
                lot.work_date,
                lot.serial,
                lot.number,
                lot.size,
                lot.first_trace_code,
                lot.last_trace_code,
                lot.employee_code,
                lot.is_printed,
                lot.print_time,
            ),
        )

    def mark_printed(self, lot: LotLabel) -> None:
        self._db.execute(
            "UPDATE TBL_PRODUCTION_LOT_LABELS SET IS_PRINTED = TRUE"
            " WHERE PART_NUMBER = %s AND WORK_DATE = %s AND LOT_LABEL_NUMBER = %s",
            (lot.part_number, lot.work_date, lot.number),
        )

    def for_part(self, part_number: str, day: date) -> list[LotLabel]:
        rows = self._db.query(
            "SELECT * FROM TBL_PRODUCTION_LOT_LABELS WHERE PART_NUMBER = %s AND WORK_DATE = %s"
            " ORDER BY LOT_LABEL_NUMBER",
            (part_number, day),
        )
        return [_lot(row) for row in rows]

    def parts_on(self, day: date) -> list[str]:
        rows = self._db.query(
            "SELECT DISTINCT PART_NUMBER FROM TBL_PRODUCTION_LOT_LABELS WHERE WORK_DATE = %s"
            " ORDER BY PART_NUMBER",
            (day,),
        )
        return [row["PART_NUMBER"] for row in rows]

    def last_number(self, part_number: str, day: date) -> int:
        return (
            self._db.value(
                "SELECT MAX(LOT_LABEL_NUMBER) FROM TBL_PRODUCTION_LOT_LABELS"
                " WHERE PART_NUMBER = %s AND WORK_DATE = %s",
                (part_number, day),
            )
            or 0
        )

    def cables_in_lots(self, part_number: str, day: date) -> int:
        return int(
            self._db.value(
                "SELECT SUM(LOT_SIZE) FROM TBL_PRODUCTION_LOT_LABELS"
                " WHERE PART_NUMBER = %s AND WORK_DATE = %s",
                (part_number, day),
            )
            or 0
        )

    def good_trace_codes(self, part_number: str, day: date) -> list[str]:
        """Trace codes of the day's good cables in the order they were tested."""
        rows = self._db.query(
            "SELECT TD_TRACEABILITY_CODE FROM TBL_TEST_DATA WHERE TD_PART_NUMBER = %s"
            " AND TD_RECORD_DATE = %s AND TD_OVERALL_STATUS = 'OK' ORDER BY ID",
            (part_number, day),
        )
        return [row["TD_TRACEABILITY_CODE"] for row in rows]
