"""Keeps a second copy from competing for the serial ports and the running lot."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import IO


def acquire(folder: Path) -> IO[str] | None:
    """Return a handle to keep open while running, or None if another copy holds it.

    The operating system lets go of the lock when the program ends, even after a crash.
    """
    handle = (folder / ".running").open("a+")
    try:
        if sys.platform == "win32":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle
