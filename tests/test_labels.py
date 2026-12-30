from datetime import date, datetime

from eol_tester import labels
from eol_tester.domain import LotLabel, Model

WHEN = datetime(2026, 3, 5, 14, 7, 9)


def test_values_are_rounded_like_the_csharp_labels():
    assert labels.format_load(12.25) == "12.3"
    assert labels.format_load(0.0) == "0.0"
    assert labels.format_length(0.125) == "+0.13"
    assert labels.format_length(-0.125) == "-0.13"
    assert labels.format_length(0) == "+0.00"
    assert labels.format_length(-0.001) == "+0.00"
    assert labels.format_load(float("nan")) == ""


def test_cable_label_fills_every_placeholder():
    template = (
        b"@alcCode@|@partNumber@|@modelName@|@vendorCode@|@eoNumber@|@specialData@|@initialID@|"
        b"@supplierSection@|@lotNo@|@traceabilityCode@|@L1MaxValue@|@L2MaxValue@|@P01Value@|"
        b"@P02Value@|@ddMMyy@|@HH:mm:ss@|@machineID@|@machineID_NoAlphabet@\xff"
    )
    model = Model("cbl-1", "shift", "a1", "", "", "", "v", "eo", "sd", "id", "ss")
    out = labels.cable_label(
        template,
        model=model,
        machine_id="PB1",
        serial="0000042",
        trace_code="T42",
        readings={"L1": 15.04, "P1": -0.2, "P2": 0.31},
        when=WHEN,
    )
    assert out == (
        b"a1|CBL-1|SHIFT|V|EO|SD|ID|SS|0000042|T42|15.0|0.0|-0.20|+0.31|050326|14:07:09|PB1|1\xff"
    )


def test_lot_label():
    lot = LotLabel("CBL-1", "Shift", date(2026, 3, 5), 2, 50, "A", "B", "1234", "02:07:09 PM")
    template = b"@LotSerial@ @LotNumber@ @LotSize@ @StartTrace@-@EndTrace@ @WorkDate@ @PrintTime@"
    assert labels.lot_label(template, lot) == b"202603050002 2 50 A-B 050326 02:07:09 PM"
