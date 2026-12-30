"""Creates the MySQL database with all its tables.

    python db.py

It connects with the [database] section of config.ini. Running it again is safe: tables that
exist are left alone, together with their data. The tables are defined in eol_tester/schema.sql.
"""

import sys

from eol_tester import db
from eol_tester.config import Config


def main() -> None:
    config = Config.load()
    if not config.path.exists():
        sys.exit(f"{config.path} is missing. Copy config.example.ini to config.ini and fill in [database].")
    database = db.Database(config.database)
    try:
        database.create_schema()
        tables = database.query(
            "SELECT TABLE_NAME AS name, COUNT(*) AS columns_ FROM information_schema.COLUMNS"
            " WHERE TABLE_SCHEMA = DATABASE() GROUP BY TABLE_NAME ORDER BY TABLE_NAME"
        )
    except db.Error as error:
        sys.exit(f"MySQL: {error}\nCheck the [database] section of {config.path}.")
    print(f"Database '{config.database.name}' on {config.database.host} has these tables:")
    for table in tables:
        print(f"  {table['name']:<28}{table['columns_']:>3} columns")


if __name__ == "__main__":
    main()
