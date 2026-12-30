"""Sending raw label data to a printer."""

from __future__ import annotations

import itertools
import subprocess
import sys
from pathlib import Path
from typing import Protocol


class PrintError(Exception):
    """The label did not reach the printer."""


class Printer(Protocol):
    def send(self, printer_name: str, data: bytes) -> None:
        """Queue the label, or raise PrintError."""


class SystemPrinter:
    """Raw printing through the Windows spooler, or CUPS on macOS and Linux."""

    def send(self, printer_name: str, data: bytes) -> None:
        if sys.platform == "win32":
            self._send_windows(printer_name, data)
        else:
            self._send_cups(printer_name, data)

    @staticmethod
    def _send_windows(printer_name: str, data: bytes) -> None:
        import pywintypes
        import win32print

        try:
            handle = win32print.OpenPrinter(printer_name)
            try:
                win32print.StartDocPrinter(handle, 1, ("EOL LABEL", None, "RAW"))
                try:
                    win32print.StartPagePrinter(handle)
                    win32print.WritePrinter(handle, data)
                    win32print.EndPagePrinter(handle)
                finally:
                    win32print.EndDocPrinter(handle)
            finally:
                win32print.ClosePrinter(handle)
        except pywintypes.error as error:
            raise PrintError(f"{printer_name}: {error.strerror}") from error

    @staticmethod
    def _send_cups(printer_name: str, data: bytes) -> None:
        try:
            subprocess.run(
                ["lp", "-d", printer_name, "-o", "raw"],
                input=data,
                capture_output=True,
                check=True,
                timeout=10,
            )
        except subprocess.CalledProcessError as error:
            raise PrintError(f"{printer_name}: {error.stderr.decode().strip()}") from error
        except (OSError, subprocess.TimeoutExpired) as error:
            raise PrintError(f"{printer_name}: {error}") from error


class FolderPrinter:
    """Writes each label to a file. Used by the simulator."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self._numbers = itertools.count(1)

    def send(self, printer_name: str, data: bytes) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"{next(self._numbers):04d}_{printer_name}.prn"
        path.write_bytes(data)
