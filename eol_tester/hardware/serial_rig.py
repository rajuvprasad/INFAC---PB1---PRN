"""The real machine: PLC, length sensor and up to four load cells."""

from __future__ import annotations

from functools import partial

from ..config import Config
from ..domain import LOAD_DEVICES
from .frames import LOAD_REQUEST, parse_lengths, parse_load
from .plc import Plc
from .rig import RigCallbacks, RigError
from .serial_line import SerialLine


class SerialRig:
    def __init__(self, config: Config):
        self._config = config
        self._plc: Plc | None = None
        self._lvdt: SerialLine | None = None
        self._cells: dict[str, SerialLine] = {}

    def open(self, callbacks: RigCallbacks) -> None:
        config = self._config
        required = {"PLC": config.plc, "LVDT": config.lvdt, "Load cell 1": config.loadcells[0]}
        missing = [name for name, port in required.items() if not port.is_set]
        if missing:
            raise RigError(f"No port is set for: {', '.join(missing)}. See Port Settings.")

        def on_lengths(line: str) -> None:
            values = parse_lengths(line)
            if values is not None:
                callbacks.on_lengths(values)

        def on_load(device: str, line: str) -> None:
            value = parse_load(line)
            if value is not None:
                callbacks.on_load(device, value)

        try:
            self._plc = Plc(config.plc, config.plc_station_id)
            self._lvdt = SerialLine(
                "LVDT", config.lvdt, on_lengths, callbacks.on_error, partial(callbacks.on_raw, "LVDT")
            )
            for device, port in zip(LOAD_DEVICES, config.loadcells):
                if port.is_set:
                    self._cells[device] = SerialLine(
                        device, port, partial(on_load, device), callbacks.on_error, partial(callbacks.on_raw, device)
                    )
        except RigError:
            self.close()
            raise

    def request_loads(self, devices: list[str]) -> None:
        """A load cell without a port stays silent: the log in the terminal shows that nothing came."""
        for device in devices:
            if device in self._cells:
                self._cells[device].write(LOAD_REQUEST)

    def read_coils(self, addresses: list[int]) -> list[bool]:
        return [self._plc.read_coil(address) for address in addresses]

    def read_inputs(self, addresses: list[int]) -> list[bool]:
        return [self._plc.read_input(address) for address in addresses]

    def write_coil(self, address: int, on: bool) -> None:
        self._plc.write_coil(address, on)

    def close(self) -> None:
        for line in (self._lvdt, *self._cells.values()):
            if line:
                line.close()
        if self._plc:
            self._plc.close()
        self._plc, self._lvdt, self._cells = None, None, {}
