"""The things the application talks about."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any

LOAD_DEVICES = ("L1", "L2", "L3", "L4")
LENGTH_DEVICES = ("P1", "P2", "P3", "P4")
DEVICES = LOAD_DEVICES + LENGTH_DEVICES


@dataclass
class Spec:
    """Limits for one measurement of a part. Testing uses the normal limits."""

    device: str
    description: str
    unit: str
    master_min: float
    master_max: float
    normal_min: float
    normal_max: float


@dataclass
class SensorLabel:
    """A fixture sensor shown on top of the part picture."""

    label_id: str
    on_text: str = ""
    off_text: str = ""
    x: int = 0
    y: int = 0
    font: str = ""

    @property
    def index(self) -> int:
        return int(self.label_id[1:])

    @property
    def is_used(self) -> bool:
        return bool(self.on_text.strip())


@dataclass
class Model:
    part_number: str
    model_name: str
    alc_code: str
    plc_address: str = ""
    label_template: str = ""
    image_path: str = ""
    vendor_code: str = ""
    eo_number: str = ""
    special_data: str = ""
    initial_id: str = ""
    supplier_section: str = ""
    specs: list[Spec] = field(default_factory=list)
    sensors: list[SensorLabel] = field(default_factory=list)


@dataclass(frozen=True)
class CheckReading:
    """What one camera check found on a cable."""

    check: str  # STRIPES, OBJECT or OPTICAL
    verdict: str  # PASS, NG or ERROR
    text: str  # what it measured or saw
    problem: str = ""  # why it is not a pass


@dataclass(frozen=True)
class CameraResult:
    """What one camera found on a cable. A cable passes when no camera says NG or ERROR."""

    camera: str  # CAM1 or CAM2
    verdict: str = ""  # PASS, NG or ERROR; empty when nothing is taught for the part
    readings: tuple[CheckReading, ...] = ()
    no_cable: bool = False
    picture: Any = None  # the image that was judged, with the findings drawn on it
    picture_file: str | None = None

    @property
    def ok(self) -> bool:
        return self.verdict in ("", "PASS")

    @property
    def problems(self) -> str:
        return "; ".join(f"{r.check} {r.verdict}: {r.problem or r.text}" for r in self.readings if r.verdict != "PASS")


@dataclass
class LotSettings:
    template: str
    lot_size: int


@dataclass
class LotLabel:
    part_number: str
    model_name: str
    work_date: date
    number: int
    size: int
    first_trace_code: str
    last_trace_code: str
    employee_code: str
    print_time: str
    is_printed: bool = False
    serial: str = ""

    def __post_init__(self) -> None:
        if not self.serial:
            self.serial = f"{self.work_date:%Y%m%d}{self.number:04d}"


@dataclass(frozen=True)
class SpecResult:
    spec: Spec
    actual: float

    @property
    def ok(self) -> bool:
        # A reading that could not be understood is NaN, which is never within limits.
        return self.spec.normal_min <= self.actual <= self.spec.normal_max


def evaluate(specs: list[Spec], readings: dict[str, float]) -> list[SpecResult]:
    """Judge one cable. A device that sent nothing counts as an unreadable value."""
    return [SpecResult(spec, readings.get(spec.device, math.nan)) for spec in specs]
