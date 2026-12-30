"""The test cycle: measure a cable, judge it, save it, label it, count it.

The engine runs on its own threads and knows nothing about the screen. It
reports what happens by calling emit() with one of the event classes below.
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

from . import db, labels
from .data.tests import SCAN_MISSING, SCAN_NG, SCAN_OK, SavedCable, TestRecords
from .domain import LENGTH_DEVICES, LOAD_DEVICES, LotLabel, Model, SpecResult, evaluate
from .hardware.rig import Rig, RigCallbacks, RigError
from .lots import LotProgress, LotTracker
from .printing import Printer, PrintError
from .station_files import StatusAddresses

# ----- events -----


@dataclass(frozen=True)
class Message:
    """Instruction for the operator's status line."""

    text: str


@dataclass(frozen=True)
class Alert:
    """Something went wrong but testing goes on."""

    title: str
    text: str


@dataclass(frozen=True)
class Prompt:
    """The operator has to do something; testing waits for acknowledge()."""

    title: str
    text: str


@dataclass(frozen=True)
class MachineStatus:
    coils: dict[str, bool]
    camera: str
    sensors: dict[str, bool]


@dataclass(frozen=True)
class RigFault:
    """The machine stopped answering (text), or answers again (empty text)."""

    text: str


@dataclass(frozen=True)
class Judged:
    results: list[SpecResult]
    ok: bool


@dataclass(frozen=True)
class CableSaved:
    ok: bool
    readings: dict[str, float]
    trace_code: str = ""


@dataclass(frozen=True)
class ScanWindow:
    """The label scanner input should be open or closed."""

    is_open: bool


@dataclass(frozen=True)
class ScanRecorded:
    result: str


@dataclass(frozen=True)
class LotChanged:
    progress: LotProgress


@dataclass(frozen=True)
class EndingValidated:
    """The machine rejected the ending NG cable; the session can be closed."""


@dataclass(frozen=True)
class ReadyForCable:
    """The previous result is cleared and the next cable can be tested."""


# ----- setup -----


@dataclass(frozen=True)
class Timings:
    """Seconds."""

    load_poll: float = 0.05
    plc_poll: float = 0.2
    ng_hold: float = 2.0  # how long a failed result stays on screen
    scan_start: float = 6.0  # wait for the scanner's first character
    scan_finish: float = 3.0  # and then for the rest of the scan
    alert_pulse: float = 5.0


@dataclass(frozen=True)
class SessionSetup:
    """Everything about the part and station that stays fixed during a session."""

    model: Model
    machine_id: str
    employee_code: str
    label_printer: str
    status: StatusAddresses
    sensor_addresses: dict[str, int]
    program_coil: int
    machine_on_coil: int
    scan_mismatch_coil: int
    no_scan_coil: int
    logbook_start: bytes
    logbook_end: bytes
    cable_template: bytes | None  # None for parts without a barcode label


class _Readings:
    """Peak loads and the length values of the cable being tested."""

    def __init__(self, load_devices: list[str]):
        self._devices = load_devices
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._peaks = dict.fromkeys(self._devices, 0.0)
            self._lengths: dict[str, float] = {}

    def add_load(self, device: str, value: float) -> None:
        with self._lock:
            if value > self._peaks.get(device, math.inf):
                self._peaks[device] = value

    def set_lengths(self, values: list[float]) -> None:
        with self._lock:
            self._lengths = dict(zip(LENGTH_DEVICES, values))

    @property
    def is_complete(self) -> bool:
        """The length sensor reports last, so its values mean the cable is done."""
        with self._lock:
            return bool(self._lengths)

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return {**self._peaks, **self._lengths}


@dataclass
class _PlcCycle:
    """What the PLC said about one cable."""

    started: bool = False  # the previous cable's result is gone
    camera: str = ""
    finished: threading.Event = field(default_factory=threading.Event)


# ----- engine -----


class TestEngine:
    __test__ = False  # not a pytest class

    def __init__(
        self,
        *,
        setup: SessionSetup,
        rig: Rig,
        records: TestRecords,
        lots: LotTracker,
        printer: Printer,
        emit: Callable[[Any], None],
        clock: Callable[[], datetime] = datetime.now,
        timings: Timings = Timings(),
    ):
        self._setup = setup
        self._rig = rig
        self._records = records
        self._lots = lots
        self._printer = printer
        self._emit = emit
        self._clock = clock
        self._timings = timings

        used = {spec.device for spec in setup.model.specs}
        self._load_devices = [d for d in LOAD_DEVICES if d == "L1" or d in used]
        self._readings = _Readings(self._load_devices)
        self._plc = _PlcCycle()

        self._stop = threading.Event()
        self._acknowledged = threading.Event()
        self._scan_started = threading.Event()
        self._scan_done = threading.Event()
        self._scan_text = ""
        self._pulses: dict[int, threading.Timer] = {}
        self._faults: dict[str, str] = {}
        self._threads: list[threading.Thread] = []
        self.production_started = False
        self._ending = False

    # ----- called by the screen -----

    @property
    def expects_ng_cable(self) -> bool:
        """Work on a part starts and ends with a cable that is known to be bad."""
        return self._ending or not self.production_started

    def validate_ending(self) -> None:
        """Take the next cable as the known bad one that ends the work on this part."""
        self._ending = True

    def start(self) -> None:
        """Connect to the machine and begin. Raises RigError or db.Error."""
        self._rig.open(
            RigCallbacks(
                on_load=self._readings.add_load,
                on_lengths=self._readings.set_lengths,
                on_error=lambda text: self._emit(RigFault(text)),
            )
        )
        try:
            self._rig.write_coil(self._setup.program_coil, True)
            self._rig.write_coil(self._setup.machine_on_coil, True)
            self._lots.start(self._clock().date())
        except Exception:
            self._rig.close()
            raise
        self._emit(LotChanged(self._lots.progress))
        self._emit(Message("Please validate the NG cable"))
        self._threads = [
            threading.Thread(target=self._watch_plc, name="engine-plc", daemon=True),
            threading.Thread(target=self._run, name="engine-cycle", daemon=True),
        ]
        for thread in self._threads:
            thread.start()

    def acknowledge(self) -> None:
        self._acknowledged.set()

    def scan_started(self) -> None:
        """The scanner has sent its first character."""
        self._scan_started.set()

    def submit_scan(self, text: str) -> None:
        self._scan_text = text
        self._scan_started.set()
        self._scan_done.set()

    def stop(self) -> None:
        """Stop testing. A cable that is already saved is still finished properly."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=10)

    def print_ending_label(self) -> None:
        """Print the log book entry that ends the session. Raises PrintError."""
        self._print_logbook(self._setup.logbook_end)

    def close(self) -> list[str]:
        """Label the open lot and release the machine. Returns what went wrong, if anything."""
        problems = []
        try:
            self._lots.close_partial()
        except db.Error as error:
            problems.append(f"The last lot could not be recorded: {error}")
        for address in list(self._pulses):
            self._end_pulse(address)
        try:
            self._rig.write_coil(self._setup.program_coil, False)
        except RigError as error:
            problems.append(f"The PLC program could not be switched off: {error}")
        self._rig.close()
        return problems

    def report_unprinted_lot(self, lot: LotLabel, error: PrintError) -> None:
        """Passed to the LotTracker as its on_print_error."""
        self._emit(
            Alert(
                "Lot label not printed",
                f"Lot {lot.number} is saved but its label did not print ({error})."
                " Print it from the Lot Labels screen.",
            )
        )

    # ----- PLC -----

    def _watch_plc(self) -> None:
        names = list(StatusAddresses.__dataclass_fields__)
        addresses = [getattr(self._setup.status, name) for name in names]
        sensors = self._setup.sensor_addresses
        while not self._stop.wait(self._timings.plc_poll):
            cycle = self._plc
            # After the PLC's verdict its state is held until the cable is finished.
            if cycle.finished.is_set():
                continue
            try:
                coils = dict(zip(names, self._rig.read_coils(addresses)))
                inputs = dict(zip(sensors, self._rig.read_inputs(list(sensors.values()))))
            except RigError as error:
                self._set_fault("plc", str(error))
                continue
            self._set_fault("plc", "")
            has_result = coils["result_ok"] or coils["result_ng"]
            if not has_result and not cycle.started:
                # Until now the PLC may still have shown the previous cable.
                cycle.started, cycle.camera = True, ""
            camera = _camera_state(coils)
            if camera in ("PASS", "NG", "OFF"):
                cycle.camera = camera
            self._emit(MachineStatus(coils, camera, inputs))
            if cycle.started and has_result:
                cycle.finished.set()

    def _set_fault(self, source: str, text: str) -> None:
        """Report a fault once when it appears and once when it is gone."""
        if self._faults.get(source, "") != text:
            self._faults[source] = text
            self._emit(RigFault(text))

    def _pulse(self, address: int) -> None:
        try:
            self._rig.write_coil(address, True)
        except RigError as error:
            self._emit(Alert("PLC alert failed", str(error)))
            return
        timer = threading.Timer(self._timings.alert_pulse, self._end_pulse, args=(address,))
        timer.daemon = True
        self._pulses[address] = timer
        timer.start()

    def _end_pulse(self, address: int) -> None:
        timer = self._pulses.pop(address, None)
        if timer is None:
            return
        timer.cancel()
        try:
            self._rig.write_coil(address, False)
        except RigError as error:
            self._emit(Alert("PLC alert failed", str(error)))

    # ----- the cycle -----

    def _run(self) -> None:
        while not self._stop.wait(self._timings.load_poll):
            try:
                self._rig.request_loads(self._load_devices)
                self._set_fault("loads", "")
            except RigError as error:
                self._set_fault("loads", str(error))
            if self._readings.is_complete:
                self._finish_cable()

    def _finish_cable(self) -> None:
        ending = self._ending  # decided now, even if the operator asks for it during this cable
        when = self._clock()
        readings = self._readings.snapshot()
        results = evaluate(self._setup.model.specs, readings)
        ok = all(result.ok for result in results)
        self._emit(Judged(results, ok))

        if ending:
            self._check_ending_cable(ok)
        elif not self.production_started:
            self._check_ng_cable(ok, when)
        elif ok:
            self._accept(readings, when)
        else:
            self._reject(readings, when)

        if not ok or ending or not self.production_started:
            self._stop.wait(self._timings.ng_hold)
        if ending and not ok:
            self._stop.set()
            self._emit(EndingValidated())
        self._prepare_next()

    def _prepare_next(self) -> None:
        self._readings.reset()
        self._plc = _PlcCycle()
        if self._stop.is_set():
            return
        try:
            self._rig.write_coil(self._setup.machine_on_coil, True)
        except RigError as error:
            self._set_fault("plc", str(error))
        self._emit(ReadyForCable())

    def _check_ng_cable(self, ok: bool, when: datetime) -> None:
        """A session starts by proving that the station rejects a known-bad cable."""
        if ok:
            self._emit(Message("NG validation NOT OK, please repeat the NG validation"))
            return
        self._emit(Message("NG validation successful, continue to testing"))
        self.production_started = True
        try:
            self._print_logbook(self._setup.logbook_start, when)
        except PrintError as error:
            self._emit(Alert("Starting label not printed", str(error)))
            return
        self._acknowledged.clear()
        self._emit(
            Prompt(
                "Part starting label",
                "Take the printed label and paste it in the log book as the starting label.",
            )
        )
        self._wait_for(self._acknowledged)

    def _check_ending_cable(self, ok: bool) -> None:
        if ok:
            self._emit(Message("NG validation NOT OK, please repeat the NG validation"))
        else:
            self._emit(Message("NG validation successful"))

    def _reject(self, readings: dict[str, float], when: datetime) -> None:
        try:
            self._records.save_ng(**self._record(readings, when))
        except db.Error as error:
            self._emit(Alert("Result not saved", f"The NG result could not be saved: {error}"))
            return
        self._emit(CableSaved(False, readings))

    def _accept(self, readings: dict[str, float], when: datetime) -> None:
        try:
            if when.date() != self._lots.work_date:  # past midnight: the lot belongs to yesterday
                self._lots.close_partial()
                self._lots.start(when.date())
            saved = self._records.save_ok(**self._record(readings, when))
        except db.Error as error:
            self._emit(
                Alert(
                    "Cable not saved",
                    f"This good cable was NOT saved or labelled ({error}). Please test it again.",
                )
            )
            return
        self._emit(CableSaved(True, readings, saved.trace_code))

        if self._setup.cable_template is not None:
            self._label_and_scan(saved, readings, when)
        try:
            self._lots.add(saved.trace_code)
        except db.Error as error:
            self._emit(Alert("Lot not saved", f"The lot could not be recorded yet: {error}"))
        self._emit(LotChanged(self._lots.progress))

    def _record(self, readings: dict[str, float], when: datetime) -> dict[str, Any]:
        # The lengths can arrive just before the PLC is read again: give its verdict a moment.
        self._wait_for(self._plc.finished, 2 * self._timings.plc_poll)
        return {
            "machine_id": self._setup.machine_id,
            "part_number": self._setup.model.part_number,
            "readings": readings,
            "camera": self._plc.camera,
            "employee_code": self._setup.employee_code,
            "when": when,
        }

    # ----- labels -----

    def _print_logbook(self, template: bytes, when: datetime | None = None) -> None:
        label = labels.logbook_label(template, self._setup.model, when or self._clock())
        self._printer.send(self._setup.label_printer, label)

    def _label_and_scan(
        self, saved: SavedCable, readings: dict[str, float], when: datetime
    ) -> None:
        label = labels.cable_label(
            self._setup.cable_template,
            model=self._setup.model,
            machine_id=self._setup.machine_id,
            serial=saved.serial,
            trace_code=saved.trace_code,
            readings=readings,
            when=when,
        )
        self._scan_text = ""
        self._scan_started.clear()
        self._scan_done.clear()
        try:
            self._printer.send(self._setup.label_printer, label)
        except PrintError as error:
            self._emit(
                Alert(
                    "Label not printed",
                    f"The label for {saved.trace_code} did not print ({error}).",
                )
            )
            return

        self._emit(ScanWindow(True))
        if self._wait_for(self._scan_started, self._timings.scan_start):
            self._wait_for(self._scan_done, self._timings.scan_finish)
        self._emit(ScanWindow(False))

        text = self._scan_text
        if not text:
            result, alert_coil = SCAN_MISSING, self._setup.no_scan_coil
        elif saved.trace_code in text:
            result, alert_coil = SCAN_OK, None
        else:
            result, alert_coil = SCAN_NG, self._setup.scan_mismatch_coil
        try:
            self._records.set_scan_result(self._setup.model.part_number, saved.trace_code, result)
        except db.Error as error:
            self._emit(Alert("Scan result not saved", str(error)))
        if alert_coil is not None and not self._stop.is_set():
            self._pulse(alert_coil)
        self._emit(ScanRecorded(result))

    def _wait_for(self, event: threading.Event, timeout: float = math.inf) -> bool:
        """Wait for the operator, giving up on timeout or when the session is stopped."""
        deadline = time.monotonic() + timeout
        while not event.wait(0.02):
            if self._stop.is_set() or time.monotonic() >= deadline:
                return False
        return True


def _camera_state(coils: dict[str, bool]) -> str:
    if not coils["camera_on"]:
        return "OFF"
    if coils["camera_ok"] and coils["camera_ng"]:
        return "ERROR"
    if coils["camera_ok"]:
        return "PASS"
    return "NG" if coils["camera_ng"] else "ON"
