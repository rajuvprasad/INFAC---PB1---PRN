"""The test cycle: measure a cable, judge it, save it, label it, count it.

The engine runs on its own threads and knows nothing about the screen. It
reports what happens by calling emit() with one of the event classes below.
"""

from __future__ import annotations

import math
import threading
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Protocol

from . import db, labels
from .cable_log import CableLog, coil_name
from .data.tests import SCAN_MISSING, SCAN_NG, SCAN_OFF, SCAN_OK, SavedCable, TestRecords
from .domain import (
    LENGTH_DEVICES,
    LOAD_DEVICES,
    CameraResult,
    CheckReading,
    LotLabel,
    Model,
    SpecResult,
    evaluate,
)
from .hardware.rig import Rig, RigCallbacks, RigError
from .lots import LotProgress, LotTracker
from .printing import Printer, PrintError
from .station_files import PushButton, StatusAddresses

# ----- events -----


@dataclass(frozen=True)
class Message:
    """Instruction for the operator's status line."""

    text: str
    is_bad: bool = False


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
    source: str = ""  # what failed: only the same source ends its fault


@dataclass(frozen=True)
class CamerasChecking:
    """The cameras have begun to look at a cable."""

    is_next: bool = False  # the cable before it is still being finished


@dataclass(frozen=True)
class CamerasJudged:
    results: list[CameraResult]


@dataclass(frozen=True)
class Judged:
    """The final result: every value within its limits, and passed by the cameras."""

    results: list[SpecResult]
    ok: bool
    cameras: tuple[CameraResult, ...] = ()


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
    ng_hold: float = 2.0  # how long a failed result stays on screen, or a good one without a scan
    scan_start: float = 6.0  # wait for the scanner's first character
    scan_finish: float = 3.0  # and then for the rest of the scan
    alert_pulse: float = 5.0
    start_press: float = 0.5  # how long START on the screen holds the machine's start button
    start_taken: float = 6.0  # the machine shows a sign of it within this time, or it did not start
    button_poll: float = 0.05
    button_retry: float = 1.0  # after the push button could not be read
    press_again: float = 3.0  # a second press sooner than this is the same start
    camera_limit: float = 30.0  # a camera check that takes longer has failed
    pull_notice: float = 1.0  # the 2nd pull can be over this long before the PLC is read again
    lengths_wait: float = 2.0  # for the lengths, once the PLC shows the 2nd pull
    lengths_kept: float = 10.0  # without a 2nd pull they are not of a finished test


@dataclass(frozen=True)
class SessionSetup:
    """Everything about the part and station that stays fixed during a session."""

    model: Model
    machine_id: str
    employee_code: str
    label_printer: str
    status: StatusAddresses
    sensor_addresses: dict[str, int]  # empty where the cameras take the place of the sensors
    program_coil: int
    machine_on_coil: int
    scan_mismatch_coil: int
    no_scan_coil: int
    logbook_start: bytes
    logbook_end: bytes
    cable_template: bytes | None  # None for parts without a barcode label
    push_button: PushButton | None = None
    vision_result_coils: tuple[int, int] | None = None  # OK, NG; only for stations with cameras
    ports: dict[str, str] = field(default_factory=dict)  # of the sensors, for the log


class Cameras(Protocol):
    """The cameras that check a part; see vision/inspection.py."""

    @property
    def checks(self) -> dict[str, list[str]]: ...

    def open(self) -> None: ...

    def close(self) -> None: ...

    def take(self) -> Any: ...

    def judge(self, pictures: Any) -> list[CameraResult]: ...

    def stored_picture(self, result: CameraResult) -> bytes | None: ...

    def stream(self, source: str) -> Any: ...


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
            self.lengths_at = -math.inf

    def add_load(self, device: str, value: float) -> None:
        with self._lock:
            if value > self._peaks.get(device, math.inf):
                self._peaks[device] = value

    def set_lengths(self, values: list[float]) -> None:
        with self._lock:
            self._lengths = dict(zip(LENGTH_DEVICES, values))
            self.lengths_at = time.monotonic()

    @property
    def has_lengths(self) -> bool:
        with self._lock:
            return bool(self._lengths)

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return {**self._peaks, **self._lengths}


@dataclass
class _PlcCycle:
    """What the PLC said about one cable."""

    started: bool = False  # the previous cable's result is gone
    is_clear: bool = False  # and so is its 2nd pull
    is_pull1_clear: bool = False  # and its 1st
    is_pulling: bool = False  # the 1st pull is done; not every PLC switches HOME off
    camera: str = ""
    pulled_at: float = math.inf  # when the 2nd pull was seen to be over
    finished: threading.Event = field(default_factory=threading.Event)

    @property
    def is_pulled(self) -> bool:
        return self.pulled_at < math.inf


class _CameraCheck:
    """The cameras' look at one cable: first the pictures, then the verdicts."""

    def __init__(self, at_start: bool, early: bool):
        self.at_start = at_start  # the pictures were taken when the machine was started
        self.early = early  # begun while the previous cable was still being finished
        self.begun = time.monotonic()
        self.results: list[CameraResult] | None = None
        self.done = threading.Event()

    @property
    def passed(self) -> bool:
        return self.results is not None and all(result.ok for result in self.results)

    @property
    def judged_something(self) -> bool:
        return any(result.verdict for result in self.results or [])

    @property
    def no_cable(self) -> bool:
        return any(result.no_cable for result in self.results or [])

    def verdict(self, camera: str) -> str:
        return next((r.verdict for r in self.results or [] if r.camera == camera), "")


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
        cameras: Cameras | None = None,
        clock: Callable[[], datetime] = datetime.now,
        timings: Timings = Timings(),
    ):
        self._setup = setup
        self._rig = rig
        self._records = records
        self._lots = lots
        self._printer = printer
        self._emit = emit
        self.cameras = cameras
        self._clock = clock
        self._timings = timings

        used = {spec.device for spec in setup.model.specs}
        self._load_devices = [d for d in LOAD_DEVICES if d == "L1" or d in used]
        self._needs_lengths = not used.isdisjoint(LENGTH_DEVICES)
        self._readings = _Readings(self._load_devices)
        self._plc = _PlcCycle()
        self.log = CableLog(f"part {setup.model.part_number}  machine {setup.machine_id}", setup.status, setup.ports)

        self._camera_lock = threading.Lock()
        self._camera_check: _CameraCheck | None = None  # of the cable in the machine
        self._finishing: _CameraCheck | None = None  # of the cable being saved and labelled
        self._at_home = False
        self._is_moving = False
        self._start_press: threading.Thread | None = None
        self._start_is_held = False
        self._signal_lock = threading.Lock()
        self._signal: tuple[bool | None, bool | None] = (None, None)  # the vision result coils
        self._picture_threads: list[threading.Thread] = []

        self._stop = threading.Event()
        self._acknowledged = threading.Event()
        self._scan_started = threading.Event()
        self._scan_done = threading.Event()
        self._scan_text = ""
        self._pulses: dict[int, threading.Timer] = {}
        self._faults: dict[str, str] = {}
        self._threads: list[threading.Thread] = []
        self.production_started = False  # a cable was tested, so there is work to finish
        self._ending = False
        self.scans_label = True  # the screen may change it at any time; it counts from the next label

    # ----- called by the screen -----

    @property
    def expects_ng_cable(self) -> bool:
        """Work on a part ends with a cable that is known to be bad."""
        return self._ending

    def validate_ending(self) -> None:
        """Take the next cable as the known bad one that ends the work on this part."""
        self._ending = True

    def start(self) -> None:
        """Connect to the machine and begin. Raises RigError or db.Error."""
        self._rig.open(
            RigCallbacks(
                on_load=self._add_load,
                on_lengths=self._set_lengths,
                on_error=self._line_lost,
                on_raw=self.log.received,
            )
        )
        try:
            self._rig.write_coil(self._setup.program_coil, True)
            self._rig.write_coil(self._setup.machine_on_coil, True)
            self._lots.start(self._clock().date())
            if self.cameras:
                self.cameras.open()
        except Exception:
            self._rig.close()
            if self.cameras:
                self.cameras.close()
            raise
        self._signal_vision()
        self._emit(LotChanged(self._lots.progress))
        self._threads = [
            threading.Thread(target=self._guard, args=(work,), name=name, daemon=True)
            for work, name in (
                (self._watch_plc, "engine-plc"),
                (self._run, "engine-cycle"),
                *([(self._watch_button, "engine-button")] if self._watches_button else []),
            )
        ]
        for thread in self._threads:
            thread.start()

    def _add_load(self, device: str, value: float) -> None:
        self._readings.add_load(device, value)
        self.log.load(device, value)

    def _set_lengths(self, values: list[float]) -> None:
        self.log.lengths(values)
        self._readings.set_lengths(values)

    @property
    def has_start_button(self) -> bool:
        """Whether the application can press it: an input of the PLC can only be read."""
        return self._setup.push_button is not None and self._setup.push_button.is_coil

    @property
    def can_start(self) -> bool:
        """Not while the machine moves, nor before the last cable is saved and labelled."""
        return (
            self.has_start_button
            and bool(self._threads)
            and not self._stop.is_set()
            and not (self._start_press and self._start_press.is_alive())
            and not self._is_moving
            and not self._plc.is_pulling
            and not self._plc.is_pulled
            and not self._readings.has_lengths
        )

    def press_start(self) -> None:
        """Press the machine's start button in place of the operator."""
        if self.can_start:
            self._start_press = threading.Thread(target=self._press_start, name="engine-start", daemon=True)
            self._start_press.start()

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
        for thread in (*self._threads, *([self._start_press] if self._start_press else [])):
            thread.join(timeout=10 + (self._timings.camera_limit if self.cameras else 0))

    def print_ending_label(self) -> None:
        """Print the log book entry that ends the session. Raises PrintError."""
        self._print_logbook(self._setup.logbook_end)

    def close(self) -> list[str]:
        """Label the open lot and release the machine. Returns what went wrong, if anything."""
        self.log.show_unfinished()
        problems = []
        try:
            self._lots.close_partial()
        except db.Error as error:
            problems.append(f"The last lot could not be recorded: {error}")
        for address in list(self._pulses):
            self._end_pulse(address)
        if self._start_is_held and (problem := self._release_start()):
            problems.append(f"The start signal could not be switched off at the PLC: {problem}")
        with self._camera_lock:
            self._camera_check = self._finishing = None
        self._signal_vision()
        try:
            self._rig.write_coil(self._setup.program_coil, False)
        except RigError as error:
            problems.append(f"The PLC program could not be switched off: {error}")
        self._rig.close()
        if self.cameras:
            self.cameras.close()
        for thread in self._picture_threads:  # the pictures of the last cables
            thread.join(timeout=10)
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
                if self._watches_button:
                    self._at_home = self._read_home()
                continue
            try:
                coils = dict(zip(names, self._rig.read_coils(addresses)))
                inputs = dict(zip(sensors, self._rig.read_inputs(list(sensors.values()))))
            except RigError as error:
                self._set_fault("plc", str(error))
                continue
            self._set_fault("plc", "")
            self.log.coils(coils)
            has_result = coils["result_ok"] or coils["result_ng"]
            if not has_result and not cycle.started:
                # Until now the PLC may still have shown the previous cable.
                cycle.started, cycle.camera = True, ""
            self._at_home = coils["home"]
            self._is_moving = coils["auto"] and not coils["home"]
            camera = "ON" if self._signal_hides_camera else _camera_state(coils)
            if camera in ("PASS", "NG", "OFF"):
                cycle.camera = camera
            self._emit(MachineStatus(coils, camera, inputs))
            if cycle.started and has_result:
                cycle.finished.set()
            has_pull1 = coils["pull1_ok"] or coils["pull1_ng"]
            cycle.is_pull1_clear = cycle.is_pull1_clear or not has_pull1
            cycle.is_pulling = cycle.is_pull1_clear and has_pull1
            is_pulled = coils["pull2_ok"] or coils["pull2_ng"] or has_result
            if not is_pulled:
                cycle.is_clear = True
            elif (cycle.is_clear or cycle.finished.is_set()) and not cycle.is_pulled:
                cycle.pulled_at = time.monotonic()

    def _set_fault(self, source: str, text: str) -> None:
        """Report a fault once when it appears and once when it is gone."""
        if self._faults.get(source, "") != text:
            self._faults[source] = text
            self.log.note(text or f"{source}: in order again")
            self._emit(RigFault(text, source))

    def _line_lost(self, text: str) -> None:
        """A sensor's connection is only opened at the start of a session."""
        self._emit(RigFault(f"{text}. Check the cable, then click Main menu and start again.", source=text))

    def _press_start(self) -> None:
        was_at_home = self._at_home
        self.log.started(f"START clicked, {coil_name(self._setup.push_button.address)} switched on")
        self._start_is_held = True
        try:
            self._rig.write_coil(self._setup.push_button.address, True)
            is_pressed = True
            self._stop.wait(self._timings.start_press)
        except RigError as error:
            is_pressed = False
            self._emit(Alert("Test not started", f"The start signal did not reach the PLC ({error})."))
        # Let go even then, for the PLC may have got it all the same, and until it is certain:
        # a start that stays on could move the machine when nobody expects it.
        problem = self._release_start()
        if problem:
            self._emit(
                Alert(
                    "Start signal still on",
                    f"The start signal could not be switched off at the PLC ({problem}). The machine may start by"
                    " itself: keep your hands out of it, and check the connection to the PLC.",
                )
            )
        while self._start_is_held and not self._stop.wait(self._timings.button_retry):
            self._release_start()
        if is_pressed and was_at_home and not self._has_started():
            self._emit(Message("The machine did not start - check it and press START again", is_bad=True))
            self.log.show(f"none - the machine did not start within {self._timings.start_taken:g} s of START")

    def _release_start(self) -> str:
        """Returns what went wrong, if anything."""
        try:
            self._rig.write_coil(self._setup.push_button.address, False)
        except RigError as error:
            return str(error)
        self._start_is_held = False
        return ""

    def _has_started(self) -> bool:
        deadline = time.monotonic() + self._timings.start_taken
        while time.monotonic() < deadline and not self._stop.wait(0.02):
            cycle = self._plc
            if self._is_moving or cycle.is_pulling or cycle.is_pulled or self._readings.has_lengths:
                return True
        return self._stop.is_set()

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

    # ----- cameras -----

    @property
    def _watches_button(self) -> bool:
        return self.cameras is not None and self._setup.push_button is not None

    def _read_home(self) -> bool:
        try:
            return self._rig.read_coils([self._setup.status.home])[0]
        except RigError:
            return False

    def _watch_button(self) -> None:
        """Notice each press of the machine's push button, however short."""
        button = self._setup.push_button
        read = self._rig.read_coils if button.is_coil else self._rig.read_inputs
        was_on = True  # held down from before is not a press
        while not self._stop.wait(self._timings.button_poll):
            try:
                is_on = read([button.address])[0]
            except RigError as error:
                self._set_fault("button", str(error))
                was_on = True
                self._stop.wait(self._timings.button_retry)
                continue
            self._set_fault("button", "")
            if is_on and not was_on:
                self.log.started(f"start signal {'M' if button.is_coil else 'P'}{button.address:04X} is on")
                self._button_pressed()
            was_on = is_on

    def _button_pressed(self) -> None:
        """Take the pictures now, while the PLC starts to test the cable."""
        if self.expects_ng_cable:  # the cameras do not check a known-bad cable
            return
        with self._camera_lock:
            earlier = self._camera_check
            if earlier:
                # The machine may not have started for an early press, and then it is not
                # certain which cable was in it: the next press takes new pictures.
                was_early = earlier.early and self._finishing is None
                long_ago = time.monotonic() - earlier.begun >= self._timings.press_again
                if self._plc.is_pulling or not (self._at_home and (was_early or long_ago)):
                    return  # the test it started is still running
        self._begin_camera_check(at_start=True)

    def _begin_camera_check(self, at_start: bool) -> _CameraCheck:
        with self._camera_lock:
            check = self._camera_check = _CameraCheck(at_start, early=self._finishing is not None)
        self._emit(CamerasChecking(is_next=check.early))
        threading.Thread(target=self._look, args=(check,), name="engine-cameras", daemon=True).start()
        self._signal_vision()  # after the pictures are under way, so it does not delay them
        return check

    def _look(self, check: _CameraCheck) -> None:
        try:
            results = self.cameras.judge(self.cameras.take())
        except Exception as error:
            traceback.print_exc()
            results = self._camera_errors(str(error) or type(error).__name__)
        self._settle(check, results)

    def _camera_errors(self, problem: str) -> list[CameraResult]:
        return [
            CameraResult(source.upper(), "ERROR", tuple(CheckReading(n, "ERROR", problem) for n in names))
            for source, names in self.cameras.checks.items()
            if names
        ]

    def _settle(self, check: _CameraCheck, results: list[CameraResult]) -> None:
        with self._camera_lock:
            if check.results is not None:  # it was given up on
                return
            check.results = results
            is_current = check is self._camera_check or check is self._finishing
        if is_current:  # and not replaced by a later start
            self._emit(CamerasJudged(results))
        check.done.set()
        self._signal_vision()

    def _wait_for_cameras(self) -> _CameraCheck:
        """The verdicts on the cable that was just measured."""
        if self._camera_check is None:
            self._emit(Message("Leave the cable in place - the cameras are checking it"))
            self._begin_camera_check(at_start=False)
        elif not self._camera_check.done.is_set():
            self._emit(Message("The cameras are still checking the cable"))
        with self._camera_lock:
            # From here on, a press of the button is about the next cable.
            check = self._finishing = self._camera_check
            self._camera_check = None
        if not check.done.wait(self._timings.camera_limit):
            self._settle(check, self._camera_errors("no verdict in time"))
            check.done.wait()
        return check

    def _forget_cameras(self) -> None:
        """The cable is finished: withdraw its verdict from the PLC."""
        with self._camera_lock:
            self._finishing = None
        self._signal_vision(restart=True)

    def _signal_vision(self, restart: bool = False) -> None:
        """Tell the PLC the cameras' verdict: one coil for OK, one for NG. Both are off while
        there is none. `restart` switches them off first, so that equal verdicts on two
        cables are still two signals."""
        if self.cameras is None or self._setup.vision_result_coils is None:
            return
        with self._signal_lock:
            check = self._finishing or self._camera_check
            has_verdict = check is not None and check.done.is_set() and check.judged_something
            if restart:
                self._write_signal(False, False)
            self._write_signal(has_verdict and check.passed, has_verdict and not check.passed)

    def _write_signal(self, *wanted: bool) -> None:
        try:
            for state in (False, True):  # off before on: never both at once
                for index, on in enumerate(wanted):
                    if on is state and self._signal[index] != on:
                        self._rig.write_coil(self._setup.vision_result_coils[index], on)
                        self._signal = (on, self._signal[1]) if index == 0 else (self._signal[0], on)
        except RigError as error:
            self._emit(Alert("Camera verdict not sent to the PLC", str(error)))

    @property
    def _signal_hides_camera(self) -> bool:
        """Some machines take our verdict on the coils that show the PLC's own camera. While
        it is on, those coils say nothing new."""
        status = self._setup.status
        own = self._setup.vision_result_coils or ()
        return any(self._signal) and bool({status.camera_ok, status.camera_ng}.intersection(own))

    def _store_pictures(self, record_id: int, check: _CameraCheck | None) -> None:
        """Beside the test: a cable is never lost or held up for want of its pictures."""

        def store() -> None:
            for result in check.results:
                try:
                    picture = self.cameras.stored_picture(result)
                    if picture:
                        self._records.save_picture(record_id, result.camera, picture)
                except Exception as error:
                    self._emit(
                        Alert(
                            "Camera picture not stored",
                            f"The result is saved, but not the picture of {result.camera} ({error})."
                            " If the application was updated, run: python db.py",
                        )
                    )
                    return

        if check is None:
            return
        self._picture_threads = [t for t in self._picture_threads if t.is_alive()]
        thread = threading.Thread(target=store, name="engine-pictures", daemon=True)
        self._picture_threads.append(thread)
        thread.start()

    # ----- the cycle -----

    def _guard(self, work: Callable[[], None]) -> None:
        """Without its threads the engine tests nothing, and the screen would just stand still."""
        try:
            work()
        except Exception as error:
            traceback.print_exc()
            self._stop.set()
            self._emit(Message("Testing has stopped", is_bad=True))
            self._emit(
                Alert(
                    "Testing has stopped",
                    f"Unexpected error ({type(error).__name__}: {error}). Look in Work data whether the last"
                    " cable was saved. To go on, click Main menu and start again.",
                )
            )

    def _run(self) -> None:
        self._print_starting_label()
        self._prepare_next()
        while not self._stop.wait(self._timings.load_poll):
            try:
                self._rig.request_loads(self._load_devices)
                self._set_fault("loads", "")
            except RigError as error:
                self._set_fault("loads", str(error))
            if self._is_measured():
                self._finish_cable()

    def _is_measured(self) -> bool:
        """After the 2nd pull, with the lengths that the sensor reports at its end."""
        now, pulled_at, lengths_at = time.monotonic(), self._plc.pulled_at, self._readings.lengths_at
        if pulled_at < math.inf:
            return (
                not self._needs_lengths
                or lengths_at >= pulled_at - self._timings.pull_notice
                or (self._readings.has_lengths and self._plc.finished.is_set())  # no more will come
                or now - pulled_at >= self._timings.lengths_wait
            )
        if self._readings.has_lengths and now - lengths_at >= self._timings.lengths_kept:
            self._readings.reset()  # or they would count for the next cable
            self._emit(Message("Lengths, but no 2nd pull from the PLC - test the cable again", is_bad=True))
            self.log.show("none - lengths came, but the PLC did not show the 2nd pull")
            self.log.begin()
        return False

    def _finish_cable(self) -> None:
        ending = self._ending  # decided now, even if the operator asks for it during this cable
        when = self._clock()
        readings = self._readings.snapshot()
        results = evaluate(self._setup.model.specs, readings)
        ok = all(result.ok for result in results)
        has_lengths = not self._needs_lengths or not readings.keys().isdisjoint(LENGTH_DEVICES)
        if not has_lengths:
            self._emit(
                Alert(
                    "No length values",
                    "The machine finished the 2nd pull, but the length sensor sent nothing, so this cable"
                    " does not pass. Check the cable and the port of the sensor (LVDT).",
                )
            )
        check = None
        if self.cameras and not ending:
            check = self._wait_for_cameras()
            ok = ok and check.passed
        self._emit(Judged(results, ok, tuple(check.results) if check else ()))
        self.log.show("PASS" if ok else "NG", results, check.results if check else [])

        if check and check.no_cable and check.at_start:
            self._emit(
                Alert(
                    "No cable",
                    "The cameras found no cable in the fixture when the test was started, so nothing"
                    " was saved. Put the cable in and test it again.",
                )
            )
        elif ending:
            is_rejected = not ok and has_lengths  # a silent sensor proves nothing
            self._check_ending_cable(is_rejected)
        else:
            self.production_started = True
            if ok:
                self._accept(readings, when, check)
            else:
                self._reject(readings, when, check)

        if not ok or ending:
            self._stop.wait(self._timings.ng_hold)
        if ending and is_rejected:
            self._stop.set()
            self._emit(EndingValidated())
        self._prepare_next()

    def _prepare_next(self) -> None:
        self._readings.reset()
        self._forget_cameras()
        self.log.begin()
        self._plc = _PlcCycle()
        if self._stop.is_set():
            return
        try:
            self._rig.write_coil(self._setup.machine_on_coil, True)
        except RigError as error:
            self._set_fault("plc", str(error))
        self._emit(ReadyForCable())

    def _print_starting_label(self) -> None:
        """The log book entry that begins the work on a part. Testing waits until it is pasted."""
        try:
            self._print_logbook(self._setup.logbook_start)
        except PrintError as error:
            self._emit(Alert("Starting label not printed", str(error)))
            return
        self._acknowledged.clear()
        self._emit(Message("Paste the starting label in the log book"))
        self._emit(
            Prompt(
                "Part starting label",
                "Take the printed label and paste it in the log book as the starting label.",
            )
        )
        self._wait_for(self._acknowledged)

    def _check_ending_cable(self, is_rejected: bool) -> None:
        """Work on a part ends by proving that the station rejects a known-bad cable."""
        if is_rejected:
            self._emit(Message("NG validation successful"))
        else:
            self._emit(Message("NG validation NOT OK, please repeat the NG validation", is_bad=True))

    def _reject(self, readings: dict[str, float], when: datetime, check: _CameraCheck | None) -> None:
        try:
            record_id = self._records.save_ng(**self._record(readings, when, check))
        except db.Error as error:
            self._emit(Alert("Result not saved", f"The NG result could not be saved: {error}"))
            return
        self._emit(CableSaved(False, readings))
        self._store_pictures(record_id, check)

    def _accept(self, readings: dict[str, float], when: datetime, check: _CameraCheck | None) -> None:
        try:
            if when.date() != self._lots.work_date:  # past midnight: the lot belongs to yesterday
                self._lots.close_partial()
                self._lots.start(when.date())
            saved = self._records.save_ok(**self._record(readings, when, check))
        except db.Error as error:
            self._emit(
                Alert(
                    "Cable not saved",
                    f"This good cable was NOT saved or labelled ({error}). Please test it again.",
                )
            )
            self._emit(Message("NOT SAVED - test this cable again", is_bad=True))
            self._stop.wait(self._timings.ng_hold)  # it said PASS: leave time to see that it is not
            return
        self._emit(CableSaved(True, readings, saved.trace_code))
        self._store_pictures(saved.record_id, check)

        has_label, is_scanned = self._setup.cable_template is not None, self.scans_label
        if has_label:
            self._label_and_scan(saved, readings, when, is_scanned)
        try:
            self._lots.add(saved.trace_code)
        except db.Error as error:
            self._emit(Alert("Lot not saved", f"The lot could not be recorded yet: {error}"))
        self._emit(LotChanged(self._lots.progress))
        if has_label and not is_scanned:
            self._stop.wait(self._timings.ng_hold)  # the scan would have given time to see the PASS

    def _record(
        self, readings: dict[str, float], when: datetime, check: _CameraCheck | None
    ) -> dict[str, Any]:
        # The PLC's verdict can come just after the 2nd pull: give it a moment.
        self._wait_for(self._plc.finished, 2 * self._timings.plc_poll)
        return {
            "machine_id": self._setup.machine_id,
            "part_number": self._setup.model.part_number,
            "readings": readings,
            # A camera of the PLC counts only where the application's own camera 1 checks nothing.
            "camera": (check.verdict("CAM1") if check else "") or self._plc.camera,
            "camera_2": check.verdict("CAM2") if check else "",
            "employee_code": self._setup.employee_code,
            "when": when,
        }

    # ----- labels -----

    def _print_logbook(self, template: bytes, when: datetime | None = None) -> None:
        label = labels.logbook_label(template, self._setup.model, when or self._clock())
        self._printer.send(self._setup.label_printer, label)

    def _label_and_scan(
        self, saved: SavedCable, readings: dict[str, float], when: datetime, is_scanned: bool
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

        if not is_scanned:
            self._save_scan(saved, SCAN_OFF)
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
        self._save_scan(saved, result)
        if alert_coil is not None and not self._stop.is_set():
            self._pulse(alert_coil)

    def _save_scan(self, saved: SavedCable, result: str) -> None:
        try:
            self._records.set_scan_result(self._setup.model.part_number, saved.trace_code, result)
        except db.Error as error:
            self._emit(Alert("Scan result not saved", str(error)))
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
