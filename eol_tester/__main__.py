"""Command line: python -m eol_tester [command]"""

from __future__ import annotations

import argparse
import getpass
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from . import db
from .config import Config
from .context import AppContext
from .station_files import StationFiles


def run(context: AppContext) -> None:
    from . import single_instance
    from .ui.app import App

    lock = single_instance.acquire(context.config.path.parent)
    if lock is None:
        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning("EOL Tester", "The EOL Tester is already open on this computer.")
        sys.exit(1)
    app = App(context)
    app.show_full_screen()
    app.show_home()
    app.mainloop()


def create_admin(context: AppContext) -> None:
    from .data.employees import Employee

    context.employees.active()  # fails here, before any question, if the database is not ready
    number = input("Employee number: ").strip()
    name = input("Full name: ").strip()
    if not number or not name:
        sys.exit("Both are required.")
    if context.employees.exists(number):
        sys.exit(f"Employee {number} already exists.")
    password = getpass.getpass("Password: ")
    if not password or password != getpass.getpass("Repeat password: "):
        sys.exit("The passwords are empty or do not match.")
    context.employees.add(Employee(number, name), password)
    print(f"Employee {number} can now log in.")


def import_access(context: AppContext, path: Path, skip_rejected: bool) -> None:
    from .import_access import AccessFile, ImportFailed, import_all

    try:
        source = AccessFile(path, getpass.getpass("Password of the Access file: "))
        context.database.create_schema()
        report = import_all(source, context.database, skip_rejected=skip_rejected)
    except ImportFailed as error:
        sys.exit(str(error))
    for table, count in report.copied.items():
        print(f"{table:<28}{count:>8} rows")
    for table, columns in report.ignored_columns.items():
        print(f"Not needed any more, left out of {table}: {', '.join(columns)}")
    for row in report.rejected:
        print(f"Skipped: {row}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m eol_tester", description="End-of-line cable tester")
    commands = parser.add_subparsers(dest="command", metavar="command")
    commands.add_parser("run", help="open the application (default)")
    commands.add_parser("init-db", help="create the MySQL database and tables")
    commands.add_parser("create-admin", help="add an employee who can log in")
    commands.add_parser("demo", help="try the application with a simulated machine and its own database")
    access = commands.add_parser("import-access", help="copy the data of the C# application (Windows only)")
    access.add_argument("file", type=Path, help="the eol.accdb file")
    access.add_argument(
        "--skip-rejected", action="store_true", help="import the rest if MySQL cannot take some rows"
    )
    arguments = parser.parse_args()

    config = Config.load()
    try:
        if arguments.command == "demo":
            from .demo import create_context

            run(create_context(config))
            return
        context = AppContext.create(config, StationFiles())
        if arguments.command == "init-db":
            context.database.create_schema()
            print(f"Database '{config.database.name}' is ready on {config.database.host}.")
        elif arguments.command == "create-admin":
            create_admin(context)
        elif arguments.command == "import-access":
            import_access(context, arguments.file, arguments.skip_rejected)
        else:
            run(context)
    except db.Error as error:
        if error.errno == 1049:  # unknown database
            sys.exit(f"The database '{config.database.name}' does not exist yet. Create it with: python db.py")
        sys.exit(f"MySQL: {error}\n{config.database_hint}")


if __name__ == "__main__":
    main()
