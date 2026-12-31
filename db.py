"""The MySQL settings of this station. Running this file creates the database with all its tables:

    python db.py

Running it again is safe: tables that exist are left alone, together with their data. The tables
are defined in eol_tester/schema.sql.
"""

import sys

HOST = "127.0.0.1"
PORT = 3306
USER = "eol_tester"
# This file is in Git: never commit a real password. The environment variable EOL_DB_PASSWORD,
# if it is set, is used instead.
PASSWORD = ""
DATABASE = "eol_tester"


def main() -> None:
    # Imported here, because the application reads the settings above.
    from eol_tester import db
    from eol_tester.config import Config

    config = Config.load()
    database = db.Database(config.database)
    try:
        database.create_schema()
        tables = database.query(
            "SELECT TABLE_NAME AS name, COUNT(*) AS columns_ FROM information_schema.COLUMNS"
            " WHERE TABLE_SCHEMA = DATABASE() GROUP BY TABLE_NAME ORDER BY TABLE_NAME"
        )
    except db.Error as error:
        sys.exit(f"MySQL: {error}\n{config.database_hint}")
    print(f"Database '{config.database.name}' on {config.database.host} has these tables:")
    for table in tables:
        print(f"  {table['name']:<28}{table['columns_']:>3} columns")


if __name__ == "__main__":
    main()
