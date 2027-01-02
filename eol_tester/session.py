"""Preparing a test session from a scanned ALC code."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from .config import Config
from .data.lots import Lots
from .data.models import Models
from .data.tests import TestRecords
from .db import Database
from .domain import LOAD_DEVICES
from .engine import Cameras, SessionSetup, TestEngine, Timings
from .hardware.rig import Rig
from .lots import LotTracker
from .printing import Printer
from .station_files import (
    LOGBOOK_END_TEMPLATE,
    LOGBOOK_START_TEMPLATE,
    NO_LABEL,
    StationFileError,
    StationFiles,
    parse_address,
)
from .vision import config as vision_config


class SessionError(Exception):
    """The session cannot start; the text tells the operator what to fix."""


def build_engine(
    *,
    config: Config,
    database: Database,
    files: StationFiles,
    rig: Rig,
    printer: Printer,
    alc_code: str,
    employee_code: str,
    emit: Callable[[Any], None],
    clock: Callable[[], datetime] = datetime.now,
    timings: Timings = Timings(),
) -> tuple[TestEngine, SessionSetup]:
    """Check everything the session will need, before touching the machine."""
    models = Models(database)
    model = models.by_alc_code(alc_code)
    if model is None:
        raise SessionError(f"No part has the ALC code '{alc_code}'.")
    part = model.part_number
    if not model.specs:
        raise SessionError(f"Part {part} has no specifications. Add them in Model Settings.")
    lot_settings = models.lot_settings(part)
    if lot_settings is None:
        raise SessionError(f"Part {part} has no lot label settings. Set them in Lot Labels.")

    cameras = _cameras(part)
    try:
        # Where a camera checks the part, its checks take the place of the fixture's sensors.
        has_checks = cameras is not None and any(cameras.checks.values())
        addresses = [] if has_checks else files.input_sensors()
        used = [sensor for sensor in model.sensors if sensor.is_used] if addresses else []
        if any(sensor.index >= len(addresses) for sensor in used):
            raise StationFileError("InputSensors.txt has fewer addresses than this part uses")
        has_label = model.label_template not in ("", NO_LABEL)
        setup = SessionSetup(
            model=model,
            machine_id=config.machine_id,
            employee_code=employee_code,
            label_printer=config.label_printer,
            status=files.process_status(),
            sensor_addresses={sensor.label_id: addresses[sensor.index] for sensor in used},
            program_coil=parse_address(model.plc_address),
            machine_on_coil=files.machine_on_coil(),
            scan_mismatch_coil=files.scan_mismatch_alert_coil(),
            no_scan_coil=files.no_scan_alert_coil(),
            logbook_start=files.template(LOGBOOK_START_TEMPLATE),
            logbook_end=files.template(LOGBOOK_END_TEMPLATE),
            cable_template=files.template(model.label_template) if has_label else None,
            push_button=files.push_button(),
            vision_result_coils=files.vision_result_coils() if cameras else None,
            ports={
                device: f"{port.port}, {port.baud} baud"
                for device, port in [("LVDT", config.lvdt), *zip(LOAD_DEVICES, config.loadcells)]
                if port.is_set
            },
        )
        lot_template = files.template(lot_settings.template)
    except StationFileError as error:
        raise SessionError(f"{error}.") from error

    engine: TestEngine
    lots = LotTracker(
        store=Lots(database),
        printer=printer,
        printer_name=config.lot_printer,
        model=model,
        settings=lot_settings,
        template=lot_template,
        employee_code=employee_code,
        on_print_error=lambda lot, error: engine.report_unprinted_lot(lot, error),
        clock=clock,
    )
    engine = TestEngine(
        setup=setup,
        rig=rig,
        records=TestRecords(database),
        lots=lots,
        printer=printer,
        emit=emit,
        cameras=cameras,
        clock=clock,
        timings=timings,
    )
    engine.scans_label = config.label_scan
    return engine, setup


def _cameras(part_number: str) -> Cameras | None:
    """The cameras that are switched on in Vision Settings, or None."""
    sources = vision_config.cameras_on()
    if not sources:
        return None
    missing = [source[-1] for source in sources if vision_config.load_camera_config(source)[0] < 0]
    if missing:
        raise SessionError(
            f"Camera {' and '.join(missing)} is switched on but no device is chosen for it."
            " Choose one in Vision Settings, or switch the camera off there."
        )
    try:
        from .vision.inspection import Inspector
    except ImportError as error:
        raise SessionError(
            f"The camera checks cannot run ({error}). Install the packages in requirements.txt,"
            " or switch the cameras off in Vision Settings."
        ) from error
    return Inspector(part_number, sources)
