"""Decoding the text lines sent by the load cells and the length sensor (LVDT)."""

from __future__ import annotations

import math

# Asks a load cell indicator for its current value.
LOAD_REQUEST = b"ID01P"


def _number(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        return math.nan
    return value if math.isfinite(value) else math.nan


def parse_load(line: str) -> float | None:
    """'ID01,+0012.3' -> 12.3. None if the line is not a load reading."""
    fields = line.split(",")
    if len(fields) != 2:
        return None
    value = _number(fields[1])
    return None if math.isnan(value) else value


def parse_lengths(line: str) -> list[float] | None:
    """'ID01,2,+0012,-0034' -> [0.12, -0.34], in mm.

    The second field is the number of values, 2 or 4, also written as 02; they arrive in hundredths
    of a millimetre. The last value is five characters long and may be followed
    by other characters. A value that cannot be read becomes NaN, which fails
    the cable, rather than 0, which could pass it.
    """
    fields = line.split(",")
    try:
        count = int(fields[1])
    except (IndexError, ValueError):
        return None
    if count not in (2, 4):
        return None
    values = fields[2 : 2 + count]
    values += [""] * (count - len(values))
    values[-1] = values[-1][:5]
    return [_number(value) / 100 for value in values]
