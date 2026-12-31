from __future__ import annotations

from dataclasses import dataclass

from ..db import Database, Row
from ..security import hash_password, verify_password


@dataclass
class Employee:
    number: str
    full_name: str
    designation: str = ""
    department: str = ""
    mobile_number: str = ""


def _employee(row: Row) -> Employee:
    return Employee(
        number=row["EMPLOYEE_NUMBER"],
        full_name=row["EMPLOYEE_FULL_NAME"],
        designation=row["DESIGNATION"],
        department=row["DEPARTMENT"],
        mobile_number=row["MOBILE_NUMBER"],
    )


class Employees:
    """People who can test cables, and sign in to the Admin and Model Settings screens."""

    def __init__(self, db: Database):
        self._db = db

    def active(self) -> list[Employee]:
        rows = self._db.query(
            "SELECT * FROM EMPLOYEE_INFO WHERE IS_ACTIVE ORDER BY EMPLOYEE_NUMBER"
        )
        return [_employee(row) for row in rows]

    def exists(self, number: str) -> bool:
        return bool(
            self._db.value("SELECT COUNT(*) FROM EMPLOYEE_INFO WHERE EMPLOYEE_NUMBER = %s", (number,))
        )

    def registered_number(self, code: str) -> str | None:
        """The number as it was registered, for a code typed in any case. None if nobody active has it."""
        return self._db.value(
            "SELECT EMPLOYEE_NUMBER FROM EMPLOYEE_INFO WHERE EMPLOYEE_NUMBER = %s AND IS_ACTIVE", (code,)
        )

    def check_password(self, number: str, password: str) -> bool:
        stored = self._db.value(
            "SELECT PASSWORD FROM EMPLOYEE_INFO WHERE EMPLOYEE_NUMBER = %s AND IS_ACTIVE", (number,)
        )
        return stored is not None and verify_password(password, stored)

    def add(self, employee: Employee, password: str) -> None:
        self._db.execute(
            "INSERT INTO EMPLOYEE_INFO (EMPLOYEE_FULL_NAME, EMPLOYEE_NUMBER, PASSWORD,"
            " DESIGNATION, DEPARTMENT, MOBILE_NUMBER, IS_ACTIVE)"
            " VALUES (%s, %s, %s, %s, %s, %s, TRUE)",
            (
                employee.full_name,
                employee.number,
                hash_password(password),
                employee.designation,
                employee.department,
                employee.mobile_number,
            ),
        )

    def update(self, employee: Employee, password: str = "") -> None:
        """Save changed details. The password is only replaced when a new one is given."""
        with self._db.transaction() as cursor:
            cursor.execute(
                "UPDATE EMPLOYEE_INFO SET EMPLOYEE_FULL_NAME = %s, DESIGNATION = %s,"
                " DEPARTMENT = %s, MOBILE_NUMBER = %s WHERE EMPLOYEE_NUMBER = %s",
                (
                    employee.full_name,
                    employee.designation,
                    employee.department,
                    employee.mobile_number,
                    employee.number,
                ),
            )
            if password:
                cursor.execute(
                    "UPDATE EMPLOYEE_INFO SET PASSWORD = %s WHERE EMPLOYEE_NUMBER = %s",
                    (hash_password(password), employee.number),
                )

    def deactivate(self, number: str) -> None:
        self._db.execute(
            "UPDATE EMPLOYEE_INFO SET IS_ACTIVE = FALSE WHERE EMPLOYEE_NUMBER = %s", (number,)
        )
