"""Command line: python -m eol_tester [command]"""

from __future__ import annotations

import argparse
import getpass
import sys

from . import db
from .config import Config
from .context import AppContext
from .station_files import StationFiles


def run(context: AppContext) -> None:
    from .ui.app import App

    app = App(context)
    app.show_home()
    app.mainloop()


def create_admin(context: AppContext) -> None:
    from .data.employees import Employee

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


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m eol_tester", description="End-of-line cable tester")
    commands = parser.add_subparsers(dest="command", metavar="command")
    commands.add_parser("run", help="open the application (default)")
    commands.add_parser("init-db", help="create the MySQL database and tables")
    commands.add_parser("create-admin", help="add an employee who can log in")
    commands.add_parser("demo", help="try the application with a simulated machine and its own database")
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
        else:
            run(context)
    except db.Error as error:
        sys.exit(f"MySQL: {error}\nCheck the [database] section of {config.path}.")


if __name__ == "__main__":
    main()
