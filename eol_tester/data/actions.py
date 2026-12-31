"""The login history: who logged in, and what they did. The table is the one of EOL_TESTER."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from mysql.connector import errorcode

from ..config import Config
from ..db import Database, Error, Row

LOGIN, REFUSED = LOGINS = "LOGIN", "LOGIN_REFUSED"
LONGEST = 500  # what the table can hold of a description


class ActionLog:
    def __init__(self, db: Database, config: Config):
        self._db = db
        self._config = config

    def add(self, action: str, description: str = "", *, employee: str = "", part: str = "") -> None:
        """Record what somebody did. Nobody is kept from working because this fails."""
        if len(description) > LONGEST:
            description = description[: LONGEST - 1] + "…"
        now = datetime.now().replace(microsecond=0)
        entry = now, self._config.machine_id, employee[:50], action, description, part[:100]
        try:
            try:
                self._insert(entry)
            except Error as error:
                if error.errno != errorcode.ER_NO_SUCH_TABLE:  # a database from before the history
                    raise
                self._db.create_schema()
                self._insert(entry)
        except Error as error:
            print(f"Not in the login history: {employee} {action} {part} {description} ({error})")

    def _insert(self, entry: tuple) -> None:
        self._db.execute(
            "INSERT INTO TBL_OPERATOR_LOG (OL_DATETIME, OL_MACHINE_ID, OL_EMPLOYEE_CODE, OL_ACTION,"
            " OL_DESCRIPTION, OL_PART_NUMBER) VALUES (%s, %s, %s, %s, %s, %s)",
            entry,
        )

    def between(
        self, start: date, end: date, *, employee: str | None = None, logins: bool | None = None
    ) -> list[Row]:
        """The entries of these days, newest first, with the NAME of the employee.

        `logins` True leaves only the logins, False everything but them.
        """
        where, params = ["OL_DATETIME >= %s", "OL_DATETIME < %s"], [start, end + timedelta(days=1)]
        if employee:
            where.append("OL_EMPLOYEE_CODE = %s")
            params.append(employee)
        if logins is not None:
            where.append(f"OL_ACTION {'IN' if logins else 'NOT IN'} (%s, %s)")
            params.extend(LOGINS)
        rows = self._query(
            f"SELECT * FROM TBL_OPERATOR_LOG WHERE {' AND '.join(where)} ORDER BY OL_DATETIME DESC, ID DESC",
            tuple(params),
        )
        # Not joined in MySQL: a table made by EOL_TESTER may compare its texts differently.
        people = self._db.query("SELECT EMPLOYEE_NUMBER, EMPLOYEE_FULL_NAME FROM EMPLOYEE_INFO")
        names = {person["EMPLOYEE_NUMBER"]: person["EMPLOYEE_FULL_NAME"] for person in people}
        return [{**row, "NAME": names.get(row["OL_EMPLOYEE_CODE"], "")} for row in rows]

    def employees(self) -> list[str]:
        """Every code that is in the history, also of people who were deleted, or refused."""
        rows = self._query(
            "SELECT DISTINCT OL_EMPLOYEE_CODE AS code FROM TBL_OPERATOR_LOG WHERE OL_EMPLOYEE_CODE <> '' ORDER BY code"
        )
        return [row["code"] for row in rows]

    def _query(self, sql: str, params: tuple = ()) -> list[Row]:
        try:
            return self._db.query(sql, params)
        except Error as error:
            if error.errno == errorcode.ER_NO_SUCH_TABLE:  # nothing was recorded yet
                return []
            raise
