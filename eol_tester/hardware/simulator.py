"""A pretend machine, for trying the application without hardware."""

from __future__ import annotations

import random
import threading
import time
from typing import Callable

from ..domain import LOAD_DEVICES, Spec
from ..station_files import StatusAddresses
from .rig import RigCallbacks


class SimulatedRig:
    """Runs one cable through the station each time run_cable() is called."""

    def __init__(self, status: StatusAddresses, speed: float = 1.0):
        self._status = status
        self._speed = speed
        self._callbacks: RigCallbacks | None = None
        self._lock = threading.Lock()
        self._coils: dict[int, bool] = {status.auto: True, status.home: True, status.camera_on: True}
        self._loads = dict.fromkeys(LOAD_DEVICES, 0.0)
        self._running: threading.Thread | None = None
        self._start_coil: int | None = None
        self._on_start: Callable[[], None] = lambda: None

    def open(self, callbacks: RigCallbacks) -> None:
        self._callbacks = callbacks

    def request_loads(self, devices: list[str]) -> None:
        for device in devices:
            self._callbacks.on_load(device, round(self._loads[device], 1))

    def read_coils(self, addresses: list[int]) -> list[bool]:
        with self._lock:
            return [self._coils.get(address, False) for address in addresses]

    def read_inputs(self, addresses: list[int]) -> list[bool]:
        with self._lock:
            clamped = not self._coils.get(self._status.home, False)
        return [clamped] * len(addresses)

    def write_coil(self, address: int, on: bool) -> None:
        with self._lock:
            is_pressed = on and address == self._start_coil and not self._coils.get(address, False)
            self._coils[address] = on
        if is_pressed:
            self._on_start()

    def connect_start_button(self, address: int, on_start: Callable[[], None]) -> None:
        self._start_coil, self._on_start = address, on_start

    def close(self) -> None:
        self._callbacks = None

    @property
    def is_busy(self) -> bool:
        return bool(self._running and self._running.is_alive())

    def run_cable(self, specs: list[Spec], good: bool) -> None:
        if not self.is_busy:
            self._running = threading.Thread(target=self._cycle, args=(specs, good), daemon=True)
            self._running.start()

    def _set(self, **coils: bool) -> None:
        for name, on in coils.items():
            self.write_coil(getattr(self._status, name), on)

    def _cycle(self, specs: list[Spec], good: bool) -> None:
        targets = {}
        for spec in specs:
            span = spec.normal_max - spec.normal_min
            targets[spec.device] = spec.normal_min + span * random.uniform(0.25, 0.75)
        if not good:
            bad = random.choice(specs)
            targets[bad.device] = bad.normal_max + max(abs(bad.normal_max) * 0.3, 0.5)

        self._set(
            home=False,
            pull1_ok=False, pull1_ng=False,
            pull2_ok=False, pull2_ng=False,
            result_ok=False, result_ng=False,
            camera_ok=False, camera_ng=False,
        )  # fmt: skip
        for step in range(11):  # load test: the force climbs to its peak
            for device in LOAD_DEVICES:
                self._loads[device] = targets.get(device, 0.0) * step / 10
            time.sleep(0.12 * self._speed)
        self._set(pull1_ok=True, camera_ok=good, camera_ng=not good)
        time.sleep(0.4 * self._speed)
        self._loads = dict.fromkeys(LOAD_DEVICES, 0.0)

        self._set(pull2_ok=True, result_ok=good, result_ng=not good)
        time.sleep(0.4 * self._speed)
        lengths = [round(targets.get(device, 0.0), 2) for device in ("P1", "P2", "P3", "P4")]
        if self._callbacks:
            self._callbacks.on_lengths(lengths if {"P3", "P4"} & targets.keys() else lengths[:2])
        self._set(home=True)
