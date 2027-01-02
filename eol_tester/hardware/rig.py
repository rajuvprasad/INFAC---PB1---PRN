"""What the test engine needs from the machine, whether real or simulated."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol


class RigError(Exception):
    """A serial port or the PLC could not be reached."""


@dataclass(frozen=True)
class RigCallbacks:
    """Called from the rig's own threads."""

    on_load: Callable[[str, float], None]  # device ("L1".."L4"), value
    on_lengths: Callable[[list[float]], None]  # P1, P2 and possibly P3, P4
    on_error: Callable[[str], None]
    on_raw: Callable[[str, bytes], None] = lambda device, data: None  # "LVDT" or "L1".., as it was sent


class Rig(Protocol):
    def open(self, callbacks: RigCallbacks) -> None: ...

    def request_loads(self, devices: list[str]) -> None: ...

    def read_coils(self, addresses: list[int]) -> list[bool]: ...

    def read_inputs(self, addresses: list[int]) -> list[bool]: ...

    def write_coil(self, address: int, on: bool) -> None: ...

    def close(self) -> None: ...
