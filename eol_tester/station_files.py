"""The text files and .prn templates that describe one physical station.

File names and formats are the ones the C# application used, so a station's
existing files can be copied into the folder unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import PROJECT_DIR

LOGBOOK_START_TEMPLATE = "EOL_LOG_BOOK_STARTING_ENTRY.prn"
LOGBOOK_END_TEMPLATE = "EOL_LOG_BOOK_ENDING_ENTRY.prn"
NO_LABEL = "NO_BARCODE_PRINT_FILE"
SENSOR_LABEL_COUNT = 16


class StationFileError(Exception):
    """A station file is missing, empty or malformed."""


def parse_address(text: str) -> int:
    """Turn a PLC address such as 'M0800' (type letter, then hex) into a Modbus address."""
    text = text.strip()
    try:
        return int(text[1:], 16) & 0xFFFF
    except ValueError:
        raise StationFileError(f"'{text}' is not a valid PLC address") from None


@dataclass(frozen=True)
class StatusAddresses:
    """PLC coils in the order they are listed in ProcessStatus.txt."""

    auto: int
    home: int
    pull1_ok: int
    pull1_ng: int
    pull2_ok: int
    pull2_ng: int
    result_ok: int
    result_ng: int
    camera_ok: int
    camera_ng: int
    camera_on: int


@dataclass(frozen=True)
class PushButton:
    """The button on the machine that starts the PLC's test."""

    address: int
    is_coil: bool


class StationFiles:
    def __init__(self, folder: Path | None = None):
        self.folder = Path(folder or PROJECT_DIR / "station_files")

    def _read(self, name: str) -> str:
        try:
            return (self.folder / name).read_text(encoding="utf-8-sig").strip()
        except FileNotFoundError:
            return ""

    def _list(self, name: str) -> list[str]:
        items = self._read(name).replace("\n", ",").split(",")
        return [item.strip() for item in items if item.strip()]

    def _required_list(self, name: str) -> list[str]:
        items = self._list(name)
        if not items:
            raise StationFileError(f"{name} is missing or empty")
        return items

    def _coil(self, name: str) -> int:
        text = self._read(name)
        if not text:
            raise StationFileError(f"{name} is missing or empty")
        return parse_address(text)

    def process_status(self) -> StatusAddresses:
        addresses = [parse_address(a) for a in self._required_list("ProcessStatus.txt")]
        expected = len(StatusAddresses.__dataclass_fields__)
        if len(addresses) < expected:
            raise StationFileError(
                f"ProcessStatus.txt needs {expected} addresses but has {len(addresses)}"
            )
        return StatusAddresses(*addresses[:expected])

    def machine_on_coil(self) -> int:
        return self._coil("MachineOnPLCCoilAddress.txt")

    def scan_mismatch_alert_coil(self) -> int:
        return self._coil("AlertOnPLCCoilAddress.txt")

    def no_scan_alert_coil(self) -> int:
        return self._coil("AlertOnNoLabelScan.txt")

    # ----- optional -----

    def input_sensors(self) -> list[int]:
        """The sensors of the fixture; none where the cameras do their work."""
        return [parse_address(a) for a in self._list("InputSensors.txt")]

    def push_button(self) -> PushButton | None:
        """With it, a test can be started on the screen if it is a coil, and the cameras
        take their pictures the moment a test is started."""
        text = self._read("PushButtonPLCAddress.txt")
        return PushButton(parse_address(text), text[0].upper() == "M") if text else None

    def vision_result_coils(self) -> tuple[int, int] | None:
        """The coils that tell the PLC the cameras' verdict: OK, NG."""
        addresses = [parse_address(a) for a in self._list("VisionResultPLCAddress.txt")]
        if not addresses:
            return None
        if len(addresses) != 2 or addresses[0] == addresses[1]:
            raise StationFileError("VisionResultPLCAddress.txt needs two different addresses: OK,NG")
        return addresses[0], addresses[1]

    def employee_codes(self) -> list[str]:
        return self._required_list("EmployeeCodes.txt")

    def plc_programs(self) -> list[str]:
        return self._required_list("ProgramSelectionInPLC.txt")

    def label_templates(self) -> list[str]:
        return self._required_list("BarcodePrintFileNames.txt")

    def lot_label_templates(self) -> list[str]:
        return self._required_list("LotLabelPrintFileNames.txt")

    def sensor_names(self) -> list[str]:
        names = self._required_list("partlabels.txt")
        if len(names) != SENSOR_LABEL_COUNT or len(set(names)) != len(names):
            raise StationFileError(
                f"partlabels.txt must list exactly {SENSOR_LABEL_COUNT} different names"
            )
        if any(len(name) != 3 for name in names):
            raise StationFileError("Every name in partlabels.txt must be 3 characters long")
        return names

    def template(self, name: str) -> bytes:
        """Read a .prn file as bytes; printer files can contain binary graphics."""
        try:
            content = (self.folder / name).read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            raise StationFileError(f"Label template {name} was not found") from None
        content = content.removeprefix(b"\xef\xbb\xbf")
        if not content.strip():
            raise StationFileError(f"Label template {name} is empty")
        return content
