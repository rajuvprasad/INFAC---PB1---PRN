"""A complete pretend station: sample files, parts and a simulated machine."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .config import PROJECT_DIR, Config
from .context import AppContext
from .data.employees import Employee
from .domain import LotSettings, Model, SensorLabel, Spec
from .station_files import StationFiles

DEMO_DIR = PROJECT_DIR / "demo"
DEMO_LOGIN = "demo"


def create_context(config: Config) -> AppContext:
    """Use the configured MySQL server, but a separate "<name>_demo" database."""
    config.database.name += "_demo"
    config.path = DEMO_DIR / "config.ini"
    config.machine_id = "PB1"
    for number in (1, 2):
        folder = DEMO_DIR / f"archive_{number}"
        folder.mkdir(parents=True, exist_ok=True)
        setattr(config, f"archive_folder_{number}", str(folder))
    context = AppContext.create(config, StationFiles(DEMO_DIR / "station_files"), simulated=True)
    context.database.create_schema()
    _seed(context)
    return context


def _seed(context: AppContext) -> None:
    if not context.employees.exists(DEMO_LOGIN):
        context.employees.add(Employee(DEMO_LOGIN, "Demo user"), DEMO_LOGIN)
    if context.models.part_numbers():
        return
    picture = DEMO_DIR / "cable.png"
    _draw_cable(picture)
    shift = Model(
        "CBL-1001", "Shift cable", "A1", "M0101", "cable_label.prn", str(picture),
        vendor_code="V123", eo_number="EO-77", special_data="SD1", initial_id="ID1", supplier_section="S1",
        specs=[
            Spec("L1", "Pull load", "kgf", 9, 26, 10, 25),
            Spec("P1", "Shift conduit", "mm", -1.5, 1.5, -1, 1),
            Spec("P2", "Shift inner", "mm", -1.5, 1.5, -1, 1),
        ],
        sensors=[
            SensorLabel("L0", "CLAMP CLOSED", "CLAMP OPEN", 90, 110),
            SensorLabel("L1", "CABLE IN PLACE", "NO CABLE", 800, 110),
        ],
    )  # fmt: skip
    select = Model(
        "CBL-2002", "Shift and select cable", "B2", "M0102", "cable_label.prn", str(picture),
        specs=[
            Spec("L1", "Shift pull load", "kgf", 9, 26, 10, 25),
            Spec("L2", "Select pull load", "kgf", 9, 31, 10, 30),
            Spec("P1", "Shift conduit", "mm", -1.5, 1.5, -1, 1),
            Spec("P2", "Shift inner", "mm", -1.5, 1.5, -1, 1),
            Spec("P3", "Select conduit", "mm", -2.5, 2.5, -2, 2),
            Spec("P4", "Select inner", "mm", -2.5, 2.5, -2, 2),
        ],
        sensors=[SensorLabel("L2", "FIXTURE READY", "FIXTURE OPEN", 420, 90)],
    )  # fmt: skip
    for model, lot_size in ((shift, 3), (select, 5)):
        context.models.add(model, DEMO_LOGIN)
        context.models.save_lot_settings(model.part_number, LotSettings("lot_label.prn", lot_size))


def _draw_cable(path: Path) -> None:
    image = Image.new("RGB", (1047, 352), "#f7f8fa")
    draw = ImageDraw.Draw(image)
    draw.line([(150, 210), (330, 190), (520, 230), (710, 190), (890, 210)], fill="#2b3036", width=22, joint="curve")
    for x in (90, 850):
        draw.rounded_rectangle((x, 175, x + 100, 245), radius=14, fill="#9aa4ae", outline="#5c6773", width=3)
        draw.ellipse((x + 32, 192, x + 68, 228), fill="#f7f8fa", outline="#5c6773", width=3)
    draw.text((470, 300), "Demo cable", fill="#5c6773")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
