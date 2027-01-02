"""Adds one part for testing to the database of this station:

    python seed.py

Running it again is safe: a part that exists keeps its values, and only what was still empty is
filled in, specifications too. Delete the part in Model settings when it is no longer needed.
"""

import sys
from dataclasses import replace

from eol_tester import db, demo
from eol_tester.config import Config
from eol_tester.context import AppContext
from eol_tester.domain import DEVICES, LOAD_DEVICES, LotSettings, Model, SensorLabel, Spec
from eol_tester.station_files import (
    LOGBOOK_END_TEMPLATE,
    LOGBOOK_START_TEMPLATE,
    NO_LABEL,
    StationFileError,
    StationFiles,
)

# The PLC program and the label templates are the first free ones in station_files.
# A cable passes only if every specification does: take out the ones this machine does not measure.
# Each of L1 to L4 needs its own load cell, and P3 and P4 a length sensor that sends four values.
PART = Model(
    part_number="TEST-001",
    model_name="Test cable",
    alc_code="TEST1",
    specs=[
        # device, description, unit, master limits, normal limits (these decide)
        Spec("L1", "Pull load", "kgf", 9, 26, 10, 25),
        Spec("L2", "Pull load 2", "kgf", 9, 26, 10, 25),
        Spec("L3", "Pull load 3", "kgf", 9, 26, 10, 25),
        Spec("L4", "Pull load 4", "kgf", 9, 26, 10, 25),
        Spec("P1", "Shift conduit", "mm", -1.5, 1.5, -1, 1),
        Spec("P2", "Shift inner", "mm", -1.5, 1.5, -1, 1),
        Spec("P3", "Select conduit", "mm", -1.5, 1.5, -1, 1),
        Spec("P4", "Select inner", "mm", -1.5, 1.5, -1, 1),
    ],
    sensors=[SensorLabel("L0", "SENSOR 1 ON", "SENSOR 1 OFF", 90, 110)],
)
LOT_SIZE = 3


def add_part(context: AppContext) -> Model:
    models, files = context.models, context.files
    number = PART.part_number
    saved = models.by_part_number(number)
    if saved and not models.is_active(number):
        sys.exit(f"Part {number} was deleted in Model settings. Choose another number and ALC code in seed.py.")
    if not saved and models.is_taken(number, PART.alc_code):
        sys.exit(f"Another part already has the ALC code {PART.alc_code}. Choose another one in seed.py.")

    used = {model.plc_address for model in models.active()}
    program = next((address for address in _read(files.plc_programs) if address not in used), "")
    template = next(iter(_read(files.label_templates)), "")
    if not saved:
        picture = demo.DEMO_DIR / "cable.png"
        demo.draw_cable(picture)
        models.add(replace(PART, plc_address=program, label_template=template, image_path=str(picture)), "seed.py")
    else:
        measured = {spec.device for spec in saved.specs}
        specs = saved.specs + [spec for spec in PART.specs if spec.device not in measured]
        full = replace(
            saved,
            plc_address=saved.plc_address or program,
            label_template=saved.label_template or template,
            specs=sorted(specs, key=lambda spec: DEVICES.index(spec.device)),
        )
        if full != saved:
            models.update(full, "seed.py")
    lot_templates = _read(files.lot_label_templates)
    if lot_templates and models.lot_settings(number) is None:
        models.save_lot_settings(number, LotSettings(lot_templates[0], LOT_SIZE))
    return models.by_part_number(number)


def still_missing(context: AppContext, part: Model) -> list[str]:
    """What has to be done before this part can be tested."""
    files, problems = context.files, []
    if not context.config.is_station_ready:
        problems.append("Set the machine ID and both archive folders in Admin")
    measured = {spec.device for spec in part.specs}
    ports = zip(LOAD_DEVICES, context.config.loadcells)
    if missing := [device for device, port in ports if device in measured and not port.is_set]:
        problems.append(
            f"No port is set for {', '.join(missing)}: choose it in Port settings, or take the specification"
            " out in Model settings"
        )
    templates = {LOGBOOK_START_TEMPLATE, LOGBOOK_END_TEMPLATE, part.label_template} - {"", NO_LABEL}
    if lot := context.models.lot_settings(part.part_number):
        templates.add(lot.template)
    for read in (
        files.employee_codes,
        files.process_status,
        files.plc_programs,
        files.machine_on_coil,
        files.scan_mismatch_alert_coil,
        files.no_scan_alert_coil,
        files.lot_label_templates,
        *(lambda name=name: files.template(name) for name in sorted(templates)),
    ):
        try:
            read()
        except StationFileError as error:
            problems.append(str(error))
    if not part.plc_address and _read(files.plc_programs):
        problems.append("Every program in ProgramSelectionInPLC.txt is used by another part")
    return problems


def _read(names) -> list[str]:
    try:
        return names()
    except StationFileError:  # still_missing() tells about it
        return []


def main() -> None:
    config = Config.load()
    context = AppContext.create(config, StationFiles())
    try:
        context.database.create_schema()
        part = add_part(context)
        problems = still_missing(context, part)
    except db.Error as error:
        sys.exit(f"MySQL: {error}\n{config.database_hint}")
    print(f"Part {part.part_number} is in the database '{config.database.name}' on {config.database.host}.")
    print(f"  ALC code      {part.alc_code}")
    print(f"  Employee code {next(iter(_read(context.files.employee_codes)), '-')}")
    print(f"  PLC program   {part.plc_address or '-'}")
    if problems:
        print(f"Before it can be tested (the files are in {context.files.folder}):")
        for problem in problems:
            print(f"  - {problem}")
    if not part.plc_address or context.models.lot_settings(part.part_number) is None:
        print("When the station files are filled in, run seed.py again: it completes the part.")


if __name__ == "__main__":
    main()
