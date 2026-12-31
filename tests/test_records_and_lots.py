from datetime import date, datetime

import pytest

from eol_tester.data.lots import Lots
from eol_tester.data.models import Models
from eol_tester.data.tests import ReportFilter, TestRecords, make_trace_code
from eol_tester.domain import LotSettings
from eol_tester.lots import LotTracker
from eol_tester.printing import PrintError

from .test_employees_and_models import sample_model

DAY = date(2026, 3, 5)
PART = "CBL-100"


class Paper:
    def __init__(self):
        self.printed = []
        self.broken = False

    def send(self, printer_name, data):
        if self.broken:
            raise PrintError("out of paper")
        self.printed.append(data.decode())


@pytest.fixture
def records(db):
    Models(db).add(sample_model(), "E1")
    return TestRecords(db)


def save(records, when=datetime(2026, 3, 5, 10, 0), ok=True, **readings):
    method = records.save_ok if ok else records.save_ng
    return method(
        machine_id="PB1",
        part_number=PART,
        readings=readings or {"L1": 15.0, "P1": 0.1},
        camera="PASS",
        employee_code="1234",
        when=when,
    )


def tracker(db, paper, size=3, errors=None):
    return LotTracker(
        store=Lots(db),
        printer=paper,
        printer_name="LOT",
        model=sample_model(),
        settings=LotSettings("lot.prn", size),
        template=b"@LotNumber@:@LotSize@:@StartTrace@:@EndTrace@",
        employee_code="1234",
        on_print_error=lambda lot, error: (errors if errors is not None else []).append(lot),
        clock=lambda: datetime(2026, 3, 5, 14, 0, 0),
    )


def test_trace_code_format():
    assert make_trace_code(datetime(2026, 12, 30), "PB1", 42) == "261230I1G1A0000042"


def test_serials_count_up_and_restart_each_day(records):
    assert save(records).serial == "0000001"
    assert save(records).serial == "0000002"
    assert save(records, ok=False) > 0, "the ID of the record"
    assert save(records).trace_code == "260305I1G1A0000003"
    assert save(records, datetime(2026, 3, 6, 0, 1)).serial == "0000001"


def test_serials_continue_after_a_restart_on_a_day_where_day_and_month_are_ambiguous(records, db):
    """The C# application restarted at 1 here on PCs with day-first dates."""
    save(records)
    assert save(TestRecords(db)).serial == "0000002"


def test_unreadable_values_are_stored_as_empty(records, db):
    save(records, ok=False, L1=float("nan"), P1=0.2)
    row = db.query_one("SELECT * FROM TBL_TEST_DATA")
    assert row["L1"] is None and row["P1"] == 0.2 and row["TD_TRACEABILITY_CODE"] is None


def test_scan_result_is_only_written_once(records):
    cable = save(records)
    records.set_scan_result(PART, cable.trace_code, "OK")
    records.set_scan_result(PART, cable.trace_code, "NG")
    assert records.good_cables(PART, DAY)[0]["TD_BARCODE_SCAN_RESULT"] == "OK"


def test_clock_check(records):
    assert records.days_since_last_test(DAY) is None
    save(records)
    assert records.days_since_last_test(date(2026, 3, 8)) == 3
    assert records.days_since_last_test(date(2026, 3, 4)) == -1


def test_report_filters(records, db):
    save(records)
    save(records, ok=False)
    save(records, datetime(2026, 3, 9, 8, 0))
    assert len(records.report(ReportFilter(DAY, date(2026, 3, 9)))) == 3
    assert len(records.report(ReportFilter(DAY, DAY, result="NG"))) == 1
    assert records.report(ReportFilter(DAY, DAY, part_number="OTHER")) == []
    assert len(records.report(ReportFilter(DAY, DAY, part_active=True))) == 2
    assert records.report(ReportFilter(DAY, DAY, part_active=False)) == []


def test_archiving_covers_records_whose_part_is_unknown(records, db):
    save(records)
    db.execute("UPDATE TBL_TEST_DATA SET TD_PART_NUMBER = 'GONE'")
    today = date(2026, 6, 5)
    assert records.count_older_than(90, today) == 1
    assert records.count_older_than(93, today) == 0
    rows = records.older_than(90, today)
    assert records.delete([row["ID"] for row in rows]) == 1
    assert records.totals() == (0, None)


def test_full_lots_are_printed_and_recorded(records, db):
    paper = Paper()
    lots = tracker(db, paper)
    lots.start(DAY)
    for _ in range(4):
        lots.add(save(records).trace_code)
    assert paper.printed == ["1:3:260305I1G1A0000001:260305I1G1A0000003"]
    assert (lots.progress.lot_number, lots.progress.count, lots.progress.total_today) == (2, 1, 4)
    stored = Lots(db).for_part(PART, DAY)
    assert [(lot.serial, lot.size, lot.is_printed) for lot in stored] == [("202603050001", 3, True)]


def test_a_restart_resumes_the_open_lot(records, db):
    lots = tracker(db, Paper())
    lots.start(DAY)
    for _ in range(5):
        lots.add(save(records).trace_code)

    paper = Paper()
    resumed = tracker(db, paper)
    resumed.start(DAY)
    assert resumed.progress == lots.progress
    resumed.close_partial()
    assert paper.printed == ["2:2:260305I1G1A0000004:260305I1G1A0000005"]

    after_close = tracker(db, Paper())
    after_close.start(DAY)
    assert (after_close.progress.lot_number, after_close.progress.count) == (3, 0)


def test_lots_missed_by_a_crash_are_all_labelled_on_restart(records, db):
    for _ in range(7):
        save(records)
    paper = Paper()
    lots = tracker(db, paper)
    lots.start(DAY)
    assert [text[:3] for text in paper.printed] == ["1:3", "2:3"]
    assert lots.progress.count == 1


def test_a_lot_that_did_not_print_is_recorded_as_not_printed(records, db):
    paper, errors = Paper(), []
    paper.broken = True
    lots = tracker(db, paper, size=1, errors=errors)
    lots.start(DAY)
    lots.add(save(records).trace_code)
    assert len(errors) == 1
    assert [lot.is_printed for lot in Lots(db).for_part(PART, DAY)] == [False]
    assert lots.progress.lot_number == 2


def test_closing_an_empty_lot_prints_nothing(db):
    paper = Paper()
    lots = tracker(db, paper)
    lots.start(DAY)
    lots.close_partial()
    assert paper.printed == []
