"""The services every screen works with."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .config import Config
from .data.actions import ActionLog
from .data.employees import Employees
from .data.lots import Lots
from .data.models import Models
from .data.tests import TestRecords
from .db import Database
from .hardware.rig import Rig
from .hardware.serial_rig import SerialRig
from .hardware.simulator import SimulatedRig
from .printing import FolderPrinter, Printer, SystemPrinter
from .station_files import StationFiles
from .vision import config as vision_config


@dataclass
class AppContext:
    config: Config
    files: StationFiles
    database: Database
    printer: Printer
    create_rig: Callable[[], Rig]
    simulated: bool = False
    employees: Employees = field(init=False)
    models: Models = field(init=False)
    records: TestRecords = field(init=False)
    lots: Lots = field(init=False)
    actions: ActionLog = field(init=False)

    def __post_init__(self) -> None:
        vision_config.use_folder(self.config.path.parent / vision_config.FOLDER_NAME)
        self.employees = Employees(self.database)
        self.models = Models(self.database)
        self.records = TestRecords(self.database)
        self.lots = Lots(self.database)
        self.actions = ActionLog(self.database, self.config)

    @classmethod
    def create(cls, config: Config, files: StationFiles, *, simulated: bool = False) -> AppContext:
        if simulated:
            printer: Printer = FolderPrinter(config.path.parent / "simulated_prints")
            create_rig: Callable[[], Rig] = lambda: SimulatedRig(files.process_status())
        else:
            printer = SystemPrinter()
            create_rig = lambda: SerialRig(config)
        return cls(config, files, Database(config.database), printer, create_rig, simulated)
