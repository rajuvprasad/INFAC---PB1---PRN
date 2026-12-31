"""The PLC, spoken to over Modbus RTU."""

from __future__ import annotations

import threading

from pymodbus.client import ModbusSerialClient
from pymodbus.exceptions import ModbusException

from ..config import PortConfig
from .rig import RigError


class TurnLock:
    """A lock that lets threads in in the order they came.

    With a plain lock the status reads, one straight after another, can keep the read of
    the push button waiting until after a short press.
    """

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._next_turn = self._now_serving = 0

    def __enter__(self) -> None:
        with self._changed:
            turn = self._next_turn
            self._next_turn += 1
            while turn != self._now_serving:
                self._changed.wait()

    def __exit__(self, *_: object) -> None:
        with self._changed:
            self._now_serving += 1
            self._changed.notify_all()


class Plc:
    """Safe to use from several threads; one request is on the wire at a time."""

    def __init__(self, config: PortConfig, station_id: int):
        self._station_id = station_id
        self._lock = TurnLock()
        self._client = ModbusSerialClient(
            config.port, baudrate=config.baud, timeout=0.5, retries=0
        )
        if not self._client.connect():
            raise RigError(f"PLC: cannot open {config.port}")

    def read_coil(self, address: int) -> bool:
        return self._call(self._client.read_coils, address, count=1).bits[0]

    def read_input(self, address: int) -> bool:
        return self._call(self._client.read_discrete_inputs, address, count=1).bits[0]

    def write_coil(self, address: int, on: bool) -> None:
        self._call(self._client.write_coil, address, on)

    def _call(self, function, address, *args, **kwargs):
        with self._lock:
            try:
                response = function(address, *args, device_id=self._station_id, **kwargs)
            except (ModbusException, OSError) as error:
                raise RigError(f"PLC: no answer from station {self._station_id}") from error
        if response.isError():
            raise RigError(f"PLC: address {address:#06x} was refused ({response})")
        return response

    def close(self) -> None:
        with self._lock:
            self._client.close()
