"""Database tests need a MySQL server they may create and drop a database on.

Point EOL_TEST_DB at one, for example: EOL_TEST_DB=root:password@127.0.0.1:3306
Without it those tests are skipped.
"""

import os
import re

import mysql.connector
import pytest

from eol_tester.config import DatabaseConfig
from eol_tester.db import Database
from eol_tester.vision import config as vision_config

# The process id keeps test runs in parallel apart.
TEST_DATABASE = f"eol_tester_pytest_{os.getpid()}"


@pytest.fixture(autouse=True)
def vision_folder(tmp_path):
    """Keep the tests away from the cameras and taught parts of this station.

    The setting is not put back afterwards: a check may still be running in the background,
    and it must not write to the station's folder either.
    """
    vision_config.use_folder(tmp_path / "vision_data")
    return tmp_path / "vision_data"


@pytest.fixture(scope="session")
def _database():
    url = os.environ.get("EOL_TEST_DB")
    if not url:
        pytest.skip("EOL_TEST_DB is not set")
    user, password, host, port = re.fullmatch(r"([^:@]+):?([^@]*)@([^:]+):(\d+)", url).groups()
    config = DatabaseConfig(host, int(port), user, password, TEST_DATABASE)

    def drop():
        connection = mysql.connector.connect(host=host, port=int(port), user=user, password=password)
        connection.cursor().execute(f"DROP DATABASE IF EXISTS {TEST_DATABASE}")
        connection.close()

    drop()
    database = Database(config)
    database.create_schema()
    yield database
    drop()


@pytest.fixture
def db(_database):
    with _database.transaction() as cursor:
        cursor.execute("SHOW TABLES")
        for row in cursor.fetchall():
            cursor.execute(f"DELETE FROM `{next(iter(row.values()))}`")
    return _database
