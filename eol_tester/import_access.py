"""Copies the data of the C# application (Microsoft Access) into MySQL."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Iterator, Protocol

from . import db

TABLES = (
    "EMPLOYEE_INFO",
    "TBL_MODEL_MASTER",
    "TBL_MODEL_SPECIFICATION",
    "TBL_MODEL_LABEL_DETAILS",
    "TBL_LOT_LABEL_SETTINGS",
    "TBL_PART_RUNNING_SERIAL",
    "TBL_PRODUCTION_LOT_LABELS",
    "TBL_TEST_DATA",
)
BATCH = 500


class ImportFailed(Exception):
    """Nothing was imported; the text says why."""


class Source(Protocol):
    def columns(self, table: str) -> list[str]:
        """Column names, or an empty list if there is no such table."""

    def rows(self, table: str, columns: list[str]) -> Iterable[tuple]: ...


class AccessFile:
    """Reads an .accdb file. Needs Windows with the Access Database Engine and pyodbc."""

    def __init__(self, path: Path, password: str):
        try:
            import pyodbc
        except ImportError:
            raise ImportFailed("The import needs pyodbc: pip install pyodbc") from None
        if not path.is_file():
            raise ImportFailed(f"{path} does not exist")
        drivers = [name for name in pyodbc.drivers() if "*.accdb" in name]
        if not drivers:
            raise ImportFailed(
                "The Microsoft Access Database Engine is not installed, or it is not"
                " the same kind (32 or 64 bit) as this Python"
            )
        try:
            self._connection = pyodbc.connect(
                f"DRIVER={{{drivers[0]}}};DBQ={path.resolve()};PWD={{{password.replace('}', '}}')}}};ReadOnly=1"
            )
        except pyodbc.Error as error:
            raise ImportFailed(f"Access did not open the file: {error.args[-1]}") from None

    def columns(self, table: str) -> list[str]:
        if not self._connection.cursor().tables(table=table, tableType="TABLE").fetchone():
            return []
        cursor = self._connection.cursor().execute(f"SELECT * FROM [{table}] WHERE 1 = 0")
        return [column[0] for column in cursor.description]

    def rows(self, table: str, columns: list[str]) -> Iterator[tuple]:
        names = ", ".join(f"[{name}]" for name in columns)
        yield from self._connection.cursor().execute(f"SELECT {names} FROM [{table}]")


@dataclass
class Report:
    copied: dict[str, int] = field(default_factory=dict)
    ignored_columns: dict[str, list[str]] = field(default_factory=dict)
    rejected: list[str] = field(default_factory=list)


def import_all(source: Source, database: db.Database, *, skip_rejected: bool = False) -> Report:
    """Copy every table in one transaction: either everything arrives or nothing does."""
    report = Report()
    with database.transaction() as cursor:
        for table in TABLES:
            cursor.execute(f"SELECT 1 FROM {table} LIMIT 1")
            if cursor.fetchall():
                raise ImportFailed(f"{table} already contains data. Import into an empty database.")
        for table in TABLES:
            _copy(source, cursor, table, report)
        if report.rejected and not skip_rejected:
            raise ImportFailed(
                "Nothing was imported, because MySQL cannot take these rows:\n  "
                + "\n  ".join(report.rejected)
            )
    return report


def _copy(source: Source, cursor: Any, table: str, report: Report) -> None:
    available = source.columns(table)
    if not available:
        raise ImportFailed(f"The Access file has no table {table}")
    cursor.execute(f"SHOW COLUMNS FROM {table}")
    wanted = {column["Field"].upper(): column for column in cursor.fetchall()}
    shared = [name for name in available if name.upper() in wanted]
    ignored = [name for name in available if name.upper() not in wanted]
    if ignored:
        report.ignored_columns[table] = ignored
    targets = [wanted[name.upper()] for name in shared]
    names = ", ".join(column["Field"] for column in targets)
    sql = f"INSERT INTO {table} ({names}) VALUES ({', '.join(['%s'] * len(targets))})"

    report.copied[table] = 0
    batch: list[tuple] = []

    def flush() -> None:
        # MySQL undoes a failed statement as a whole, so the rows can be retried one by one.
        try:
            cursor.executemany(sql, batch)
            report.copied[table] += len(batch)
        except db.Error:
            for row in batch:
                try:
                    cursor.execute(sql, row)
                    report.copied[table] += 1
                except db.Error as error:
                    # The first columns identify the row; a password must not end up on screen.
                    shown = [str(v) for v, c in zip(row, targets) if c["Field"] != "PASSWORD"][:4]
                    report.rejected.append(f"{table} ({', '.join(shown)}): {error.msg}")
        batch.clear()

    for row in source.rows(table, shared):
        batch.append(tuple(_convert(value, column) for value, column in zip(row, targets)))
        if len(batch) == BATCH:
            flush()
    if batch:
        flush()


def _convert(value: Any, column: dict[str, Any]) -> Any:
    kind = column["Type"].decode() if isinstance(column["Type"], bytes) else column["Type"]
    if value is None:
        # Access allowed empty cells where the new tables have a default.
        if column["Null"] == "NO" and column["Default"] is not None:
            return column["Default"]
        return None
    if kind == "date" and isinstance(value, datetime):
        return value.date()
    if kind == "datetime" and isinstance(value, date) and not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day)
    if kind == "tinyint(1)":
        return bool(value)  # Access stores yes as -1
    if kind.startswith("varchar"):
        return str(value).strip()
    return value
