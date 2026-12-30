"""Filling in the placeholders of .prn label templates."""

from __future__ import annotations

import math
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from .domain import LotLabel, Model


def _rounded(value: float, places: str) -> Decimal:
    """Round halves away from zero, as the C# application did. Python would print 12.25 as 12.2."""
    return Decimal(repr(value)).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def format_load(value: float) -> str:
    return "" if math.isnan(value) else str(_rounded(value, "0.1"))


def format_length(value: float) -> str:
    if math.isnan(value):
        return ""
    number = _rounded(value, "0.01")
    return f"+{abs(number)}" if number >= 0 else str(number)


def render(template: bytes, values: dict[str, str]) -> bytes:
    for name, value in values.items():
        template = template.replace(f"@{name}@".encode(), value.encode("utf-8"))
    return template


def _time_values(when: datetime) -> dict[str, str]:
    return {"ddMMyy": f"{when:%d%m%y}", "HH:mm:ss": f"{when:%H:%M:%S}"}


def logbook_label(template: bytes, model: Model, when: datetime) -> bytes:
    return render(
        template,
        {"alcCode": model.alc_code, "partNumber": model.part_number, **_time_values(when)},
    )


def cable_label(
    template: bytes,
    *,
    model: Model,
    machine_id: str,
    serial: str,
    trace_code: str,
    readings: dict[str, float],
    when: datetime,
) -> bytes:
    # The C# application printed the part's text fields in capitals.
    values = {
        "alcCode": model.alc_code,
        "partNumber": model.part_number.upper(),
        "modelName": model.model_name.upper(),
        "vendorCode": model.vendor_code.upper(),
        "eoNumber": model.eo_number.upper(),
        "specialData": model.special_data.upper(),
        "initialID": model.initial_id.upper(),
        "supplierSection": model.supplier_section.upper(),
        "lotNo": serial,
        "traceabilityCode": trace_code,
        "machineID": machine_id,
        "machineID_NoAlphabet": machine_id[2:],
        **_time_values(when),
    }
    for n in range(1, 5):
        values[f"L{n}MaxValue"] = format_load(readings.get(f"L{n}", 0.0))
        values[f"P0{n}Value"] = format_length(readings.get(f"P{n}", 0.0))
    return render(template, values)


def lot_label(template: bytes, lot: LotLabel) -> bytes:
    return render(
        template,
        {
            "PartNumber": lot.part_number,
            "LotSerial": lot.serial,
            "LotNumber": str(lot.number),
            "LotSize": str(lot.size),
            "StartTrace": lot.first_trace_code,
            "EndTrace": lot.last_trace_code,
            "ModelName": lot.model_name,
            "EmployeeCode": lot.employee_code,
            "WorkDate": f"{lot.work_date:%d%m%y}",
            "PrintTime": lot.print_time,
        },
    )
