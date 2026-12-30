"""Station settings, stored in config.ini next to the package."""

from __future__ import annotations

import configparser
import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOADCELL_COUNT = 4
BAUD_RATES = (9600, 19200, 38400, 57600, 115200)


@dataclass
class DatabaseConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "eol_tester"
    password: str = ""
    name: str = "eol_tester"


@dataclass
class PortConfig:
    port: str = ""
    baud: int = 9600

    @property
    def is_set(self) -> bool:
        return bool(self.port)


@dataclass
class Config:
    path: Path
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    machine_id: str = ""
    archive_folder_1: str = ""
    archive_folder_2: str = ""
    label_printer: str = "EOL_LABEL_PRNTR"
    lot_printer: str = "LOT_LABEL_PRNTR"
    plc: PortConfig = field(default_factory=PortConfig)
    plc_station_id: int = 1
    lvdt: PortConfig = field(default_factory=PortConfig)
    loadcells: list[PortConfig] = field(
        default_factory=lambda: [PortConfig() for _ in range(LOADCELL_COUNT)]
    )

    @property
    def is_station_ready(self) -> bool:
        """Testing stays locked until the station has an identity and both archive folders."""
        folders = (self.archive_folder_1, self.archive_folder_2)
        return len(self.machine_id) == 3 and all(f and Path(f).is_dir() for f in folders)

    @classmethod
    def load(cls, path: Path | None = None) -> Config:
        path = Path(path or os.environ.get("EOL_CONFIG") or PROJECT_DIR / "config.ini")
        # Interpolation is off so that a "%" in a password is taken literally.
        ini = configparser.ConfigParser(interpolation=None)
        ini.read(path, encoding="utf-8")

        def port(section: str) -> PortConfig:
            return PortConfig(
                ini.get(section, "port", fallback=""),
                ini.getint(section, "baud", fallback=9600),
            )

        defaults = DatabaseConfig()
        return cls(
            path=path,
            database=DatabaseConfig(
                host=ini.get("database", "host", fallback=defaults.host),
                port=ini.getint("database", "port", fallback=defaults.port),
                user=ini.get("database", "user", fallback=defaults.user),
                password=os.environ.get("EOL_DB_PASSWORD")
                or ini.get("database", "password", fallback=""),
                name=ini.get("database", "name", fallback=defaults.name),
            ),
            machine_id=ini.get("station", "machine_id", fallback=""),
            archive_folder_1=ini.get("station", "archive_folder_1", fallback=""),
            archive_folder_2=ini.get("station", "archive_folder_2", fallback=""),
            label_printer=ini.get("printers", "label", fallback="EOL_LABEL_PRNTR"),
            lot_printer=ini.get("printers", "lot", fallback="LOT_LABEL_PRNTR"),
            plc=port("plc"),
            plc_station_id=ini.getint("plc", "station_id", fallback=1),
            lvdt=port("lvdt"),
            loadcells=[port(f"loadcell_{n}") for n in range(1, LOADCELL_COUNT + 1)],
        )

    def save(self) -> None:
        """Write the station settings, leaving the [database] section as it is on disk."""
        ini = configparser.ConfigParser(interpolation=None)
        ini.read(self.path, encoding="utf-8")

        def put(section: str, **values: object) -> None:
            if not ini.has_section(section):
                ini.add_section(section)
            for key, value in values.items():
                ini.set(section, key, str(value))

        put(
            "station",
            machine_id=self.machine_id,
            archive_folder_1=self.archive_folder_1,
            archive_folder_2=self.archive_folder_2,
        )
        put("printers", label=self.label_printer, lot=self.lot_printer)
        put("plc", port=self.plc.port, baud=self.plc.baud, station_id=self.plc_station_id)
        put("lvdt", port=self.lvdt.port, baud=self.lvdt.baud)
        for n, cell in enumerate(self.loadcells, start=1):
            put(f"loadcell_{n}", port=cell.port, baud=cell.baud)

        temporary = self.path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as handle:
            ini.write(handle)
        temporary.replace(self.path)
