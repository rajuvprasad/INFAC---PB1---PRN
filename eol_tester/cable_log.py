"""What happened while a cable was tested, for the terminal: to find out why a value or a verdict is missing."""

from __future__ import annotations

import math
import sys
import threading
from collections import deque
from datetime import datetime
from typing import Callable

from .domain import LENGTH_DEVICES, LOAD_DEVICES, CameraResult, SpecResult
from .station_files import StatusAddresses

LENGTH_SENSOR = "LVDT"
COIL_NAMES = {
    "auto": "AUTO", "home": "HOME", "pull1_ok": "1st PULL OK", "pull1_ng": "1st PULL NG",
    "pull2_ok": "2nd PULL OK", "pull2_ng": "2nd PULL NG", "result_ok": "RESULT OK", "result_ng": "RESULT NG",
    "camera_ok": "CAMERA OK", "camera_ng": "CAMERA NG", "camera_on": "CAMERA ON",
}  # fmt: skip
SHOWN_BYTES = 60  # of what a sensor sent, the newest


def coil_name(address: int) -> str:
    """As it is written in the station files."""
    return f"M{address:04X}"


def write_to_terminal(text: str) -> None:
    """On a thread of its own: a terminal in which somebody selects text stands still, and
    the machine must not wait for it."""

    def write() -> None:
        try:
            encoding = getattr(sys.stdout, "encoding", None) or "ascii"
            print(text.encode(encoding, "replace").decode(encoding), flush=True)
        except (OSError, ValueError, AttributeError):
            pass  # there is no terminal

    threading.Thread(target=write, name="cable-log", daemon=True).start()


class CableLog:
    """Collects from every thread of the engine what belongs to one cable."""

    def __init__(
        self,
        title: str,
        status: StatusAddresses,
        ports: dict[str, str],
        write: Callable[[str], None] = write_to_terminal,
    ):
        self._title = title
        self._status = status
        self._ports = ports  # device -> "COM5, 9600 baud"
        self.write = write
        self._lock = threading.Lock()
        self._coils: dict[str, bool] = {}
        self.begin()

    def begin(self) -> None:
        """The next cable."""
        with self._lock:
            self._notes: deque[str] = deque(maxlen=60)
            self._bytes: dict[str, int] = {}
            self._tails: dict[str, bytes] = {}
            self._values: dict[str, int] = {}
            self._peaks: dict[str, tuple[float, str]] = {}
            self._has_begun = False

    # ----- while the cable is tested -----

    def note(self, text: str) -> None:
        with self._lock:
            self._note(text)

    def _note(self, text: str) -> None:
        self._notes.append(f"  {datetime.now():%H:%M:%S.%f}"[:-3] + f"  {text}")

    def started(self, text: str) -> None:
        with self._lock:
            self._has_begun = True
            self._note(text)

    def received(self, device: str, data: bytes) -> None:
        """Everything a sensor sends, before anybody tries to understand it."""
        with self._lock:
            self._bytes[device] = self._bytes.get(device, 0) + len(data)
            self._tails[device] = (self._tails.get(device, b"") + data)[-SHOWN_BYTES:]

    def load(self, device: str, value: float) -> None:
        with self._lock:
            self._values[device] = self._values.get(device, 0) + 1
            if value > self._peaks.get(device, (0.0, ""))[0]:
                self._peaks[device] = value, f"{datetime.now():%H:%M:%S}"

    def lengths(self, values: list[float]) -> None:
        with self._lock:
            self._values[LENGTH_SENSOR] = self._values.get(LENGTH_SENSOR, 0) + 1
            shown = ", ".join(f"{device} {value:.2f}" for device, value in zip(LENGTH_DEVICES, values))
            self._note(f"length sensor: {shown}")

    def coils(self, coils: dict[str, bool]) -> None:
        with self._lock:
            for name, on in coils.items():
                if self._coils and self._coils.get(name) != on:
                    self._note(f"PLC: {COIL_NAMES[name]} {'on' if on else 'off'}")
                    self._has_begun = self._has_begun or (on and name.startswith(("pull", "result")))
            self._coils = dict(coils)

    # ----- afterwards -----

    def show(self, verdict: str, results: list[SpecResult] = (), cameras: list[CameraResult] = ()) -> None:
        with self._lock:
            lines = ["", f"==== TEST  {datetime.now():%d-%m-%Y %H:%M:%S}  {self._title} ====", *self._notes]
            if self._coils:
                lines.append("PLC now:")
                lines += [
                    f"  {COIL_NAMES[name]:<12} {coil_name(getattr(self._status, name))}  {'ON' if on else 'off'}"
                    for name, on in self._coils.items()
                ]
            lines.append("Sensors:")
            loads = [device for device in LOAD_DEVICES if device in {r.spec.device for r in results} | {"L1"}]
            lines += [f"  {device:<5} {self._heard(device)}" for device in (*loads, LENGTH_SENSOR)]
            if results:
                lines.append("Values:")
                lines += [self._value(result) for result in results]
            for camera in cameras:
                if camera.verdict:
                    found = "; ".join(f"{r.check} {r.verdict} {r.problem or r.text}".strip() for r in camera.readings)
                    lines.append(f"{camera.camera}: {camera.verdict}  {found}")
            lines += [f"VERDICT: {verdict}", "=" * 60]
            self._has_begun = False  # until something happens again
        self.write("\n".join(lines))

    def show_unfinished(self) -> None:
        """The test of a cable that began and never got a verdict."""
        if self._has_begun:
            self.show("none - the test was not finished")

    def _heard(self, device: str) -> str:
        port = f" ({self._ports[device]})" if device in self._ports else ""
        count = self._values.get(device, 0)
        if device in self._peaks:
            port += ", highest {:g} at {}".format(*self._peaks[device])
        if device not in self._bytes:
            return f"{count} values{port}" if count else f"NOTHING RECEIVED{port}"
        text = f"{self._bytes[device]} bytes, {count} values{port}, last: {self._tails[device]!r}"
        return text if count else f"NOT UNDERSTOOD: {text}"

    def _value(self, result: SpecResult) -> str:
        spec = result.spec
        limits = f"{spec.normal_min:g} to {spec.normal_max:g} {spec.unit}"
        start = f"  {spec.device}  {spec.description[:24]:<24}"
        if not math.isnan(result.actual):
            return f"{start} {result.actual:>10.2f}  limits {limits}  {'OK' if result.ok else 'NG'}"
        return f"{start} unreadable  limits {limits}  NG - {self._why_unreadable(spec.device)}"

    def _why_unreadable(self, device: str) -> str:
        source = LENGTH_SENSOR if device in LENGTH_DEVICES else device
        if self._values.get(source):
            return f"{source} sent no number for {device}"
        if source in self._bytes:
            return f"{source} did not send a line such as ID01,2,+0012,-0034: check its baud rate and format"
        return f"{source} sent nothing: check its cable, power and COM port"
