"""A serial device that sends lines of text."""

from __future__ import annotations

import threading
from typing import Callable

import serial

from ..config import PortConfig
from .rig import RigError


class SerialLine:
    def __init__(
        self,
        name: str,
        config: PortConfig,
        on_line: Callable[[str], None],
        on_error: Callable[[str], None],
        on_raw: Callable[[bytes], None] = lambda data: None,
    ):
        self.name = name
        self._on_line = on_line
        self._on_error = on_error
        self._on_raw = on_raw
        self._closing = threading.Event()
        try:
            self._port = serial.Serial(config.port, config.baud, timeout=0.1, write_timeout=1)
        except (serial.SerialException, ValueError, OSError) as error:
            raise RigError(f"{name}: cannot open {config.port} ({error})") from error
        self._reader = threading.Thread(target=self._read, name=f"serial-{name}", daemon=True)
        self._reader.start()

    def write(self, data: bytes) -> None:
        try:
            self._port.write(data)
        except (serial.SerialException, OSError) as error:
            raise RigError(f"{self.name}: {error}") from error

    def _read(self) -> None:
        buffer = b""
        while not self._closing.is_set():
            try:
                data = self._port.read(self._port.in_waiting or 1)
            except (serial.SerialException, OSError, TypeError) as error:
                if not self._closing.is_set():
                    self._on_error(f"{self.name}: connection lost ({error})")
                return
            if data:
                self._on_raw(data)
            *lines, buffer = (buffer + data).split(b"\n")
            for line in lines:
                self._on_line(line.decode("ascii", errors="replace").strip("\r"))

    def close(self) -> None:
        self._closing.set()
        self._reader.join(timeout=1)
        self._port.close()
