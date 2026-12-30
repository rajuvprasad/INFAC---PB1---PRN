"""MySQL access: one small pool, short transactions."""

from __future__ import annotations

import re
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import mysql.connector
from mysql.connector import pooling

from .config import DatabaseConfig

Error = mysql.connector.Error
Row = dict[str, Any]

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


class Database:
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._pool: pooling.MySQLConnectionPool | None = None
        self._pool_lock = threading.Lock()

    def _options(self) -> dict[str, Any]:
        return {
            "host": self.config.host,
            "port": self.config.port,
            "user": self.config.user,
            "password": self.config.password,
            "connection_timeout": 5,
        }

    def _connection(self):
        with self._pool_lock:
            if self._pool is None:
                self._pool = pooling.MySQLConnectionPool(
                    pool_name=f"eol_{id(self)}",
                    pool_size=5,
                    database=self.config.name,
                    autocommit=False,
                    **self._options(),
                )
        return self._pool.get_connection()

    @contextmanager
    def transaction(self) -> Iterator[Any]:
        """Yield a cursor; commit if the block succeeds, roll back if it raises."""
        connection = self._connection()
        try:
            cursor = connection.cursor(dictionary=True)
            try:
                yield cursor
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
            finally:
                cursor.close()
        finally:
            connection.close()

    def query(self, sql: str, params: tuple = ()) -> list[Row]:
        with self.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()

    def query_one(self, sql: str, params: tuple = ()) -> Row | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def value(self, sql: str, params: tuple = ()) -> Any:
        """Return the first column of the first row, or None."""
        row = self.query_one(sql, params)
        return next(iter(row.values())) if row else None

    def execute(self, sql: str, params: tuple = ()) -> int:
        with self.transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    def create_schema(self) -> None:
        """Create the database and any missing tables. Existing tables are left alone."""
        if not re.fullmatch(r"\w+", self.config.name):
            raise ValueError("The database name may only contain letters, digits and underscores")
        connection = mysql.connector.connect(**self._options())
        try:
            cursor = connection.cursor()
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self.config.name}` CHARACTER SET utf8mb4"
            )
            cursor.execute(f"USE `{self.config.name}`")
            script = re.sub(r"^--.*$", "", SCHEMA_FILE.read_text(encoding="utf-8"), flags=re.M)
            for statement in script.split(";"):
                if statement.strip():
                    cursor.execute(statement)
            connection.commit()
        finally:
            connection.close()
