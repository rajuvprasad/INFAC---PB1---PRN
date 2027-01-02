import queue
import time
from dataclasses import replace
from datetime import date, datetime

import pytest

from eol_tester import db as database_module
from eol_tester import engine as ev
from eol_tester.config import Config
from eol_tester.data.lots import Lots
from eol_tester.data.models import Models
from eol_tester.data.tests import TestRecords
from eol_tester.domain import LotSettings, Model, SensorLabel, Spec
from eol_tester.hardware.rig import RigError
from eol_tester.printing import PrintError
from eol_tester.session import SessionError, build_engine
from eol_tester.station_files import StationFiles

FAST = ev.Timings(
    load_poll=0.002, plc_poll=0.004, ng_hold=0.01, scan_start=0.3, scan_finish=0.3, alert_pulse=0.05,
    start_press=0.02, start_taken=0.1, button_retry=0.02, lengths_wait=0.5,
)  # fmt: skip
STATUS = "M0001,M0002,M0003,M0004,M0005,M0006,M0007,M0008,M0009,M000A,M000B"
PROGRAM, MACHINE_ON, MISMATCH, NO_SCAN = 0x100, 0x200, 0x300, 0x301
PULL1_OK, PULL2_OK, PULL2_NG = 0x03, 0x05, 0x06
PART = "CBL-1"


class FakeRig:
    def __init__(self):
        self.coils = {0x0B: True}  # camera on
        self.inputs = {}
        self.writes = []
        self.load = 0.0
        self.dead = False
        self.closed = False

    def open(self, callbacks):
        self.callbacks = callbacks

    def request_loads(self, devices):
        for device in devices:
            self.callbacks.on_load(device, self.load)

    def read_coils(self, addresses):
        if self.dead:
            raise RigError("PLC: no answer")
        return [self.coils.get(address, False) for address in addresses]

    def read_inputs(self, addresses):
        return [self.inputs.get(address, False) for address in addresses]

    def write_coil(self, address, on):
        self.writes.append((address, on))

    def close(self):
        self.closed = True


class Paper:
    def __init__(self):
        self.printed = []
        self.fail_on = None

    def send(self, printer_name, data):
        if self.fail_on and self.fail_on in data.decode():
            raise PrintError("offline")
        self.printed.append((printer_name, data.decode()))

    def texts(self, prefix):
        return [text for _, text in self.printed if text.startswith(prefix)]


class Session:
    """Drives an engine the way an operator and a cable would."""

    def __init__(self, db, folder, now):
        self.db = db
        self.now = now
        self.rig = FakeRig()
        self.paper = Paper()
        self.events = queue.Queue()
        self.seen = []
        self.terminal = []
        self.engine, self.setup = build_engine(
            config=Config(path=folder / "config.ini", machine_id="PB1"),
            database=db,
            files=StationFiles(folder),
            rig=self.rig,
            printer=self.paper,
            alc_code="A1",
            employee_code="1234",
            emit=self.events.put,
            clock=lambda: self.now,
            timings=FAST,
        )
        self.engine.log.write = self.terminal.append

    def wait(self, kind, **expected):
        while True:
            event = self.events.get(timeout=5)
            self.seen.append(event)
            if isinstance(event, kind) and all(getattr(event, k) == v for k, v in expected.items()):
                return event

    def measure(self, load, *lengths):
        """Pull to a load, let go, then report the 2nd pull and the lengths."""
        self.rig.coils[PULL2_OK] = False
        until(lambda: self.engine._plc.is_clear)
        self.rig.load = load
        self._let_polls_pass()
        self.rig.load = 0.0
        self._let_polls_pass()
        self.rig.coils[PULL2_OK] = True
        if lengths:
            self.rig.callbacks.on_lengths(list(lengths))

    @staticmethod
    def _let_polls_pass():
        time.sleep(0.03)

    def start_production(self):
        self.engine.start()
        self.wait(ev.Prompt)
        self.engine.acknowledge()
        self.wait(ev.ReadyForCable)

    def good_cable(self, scan="match"):
        self.measure(15.0, 0.1, -0.1)
        self.wait(ev.ScanWindow, is_open=True)
        if scan == "match":
            scan = self.paper.texts("CABLE")[-1].split("|")[1] + "|extra"
        if scan:
            self.engine.submit_scan(scan)
        result = self.wait(ev.ScanRecorded).result
        self.wait(ev.ReadyForCable)
        return result

    def rows(self):
        return self.db.query("SELECT * FROM TBL_TEST_DATA ORDER BY ID")


@pytest.fixture
def station(db, tmp_path):
    files = {
        "InputSensors.txt": "X0400,X0401",
        "ProcessStatus.txt": STATUS,
        "MachineOnPLCCoilAddress.txt": "M0200",
        "AlertOnPLCCoilAddress.txt": "M0300",
        "AlertOnNoLabelScan.txt": "M0301",
        "EOL_LOG_BOOK_STARTING_ENTRY.prn": "START|@partNumber@|@ddMMyy@",
        "EOL_LOG_BOOK_ENDING_ENTRY.prn": "END|@partNumber@|@HH:mm:ss@",
        "cable.prn": "CABLE|@traceabilityCode@|@L1MaxValue@|@P01Value@",
        "lot.prn": "LOT|@LotNumber@|@LotSize@|@StartTrace@|@EndTrace@|@WorkDate@",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    models = Models(db)
    models.add(
        Model(
            PART, "Shift", "A1", "M0100", "cable.prn",
            specs=[
                Spec("L1", "Pull", "kgf", 0, 30, 10, 20),
                Spec("P1", "Conduit", "mm", -1, 1, -0.5, 0.5),
                Spec("P2", "Inner", "mm", -1, 1, -0.5, 0.5),
            ],
            sensors=[SensorLabel("L0", "", ""), SensorLabel("L1", "ON", "OFF")],
        ),
        "E1",
    )  # fmt: skip
    models.save_lot_settings(PART, LotSettings("lot.prn", 2))
    return tmp_path


@pytest.fixture
def session(db, station):
    session = Session(db, station, datetime(2026, 3, 5, 10, 0, 0))
    yield session
    session.engine.stop()


def test_production_starts_with_the_starting_label_and_no_ng_cable(session):
    session.engine.start()
    assert session.rig.writes[:2] == [(PROGRAM, True), (MACHINE_ON, True)]
    assert "starting label" in session.wait(ev.Prompt).text
    assert session.paper.printed == [("EOL_LABEL_PRNTR", f"START|{PART}|050326")]
    session._let_polls_pass()
    assert ev.ReadyForCable not in map(type, session.events.queue), "the label is not pasted yet"

    session.engine.acknowledge()
    session.wait(ev.ReadyForCable)
    assert not session.engine.expects_ng_cable
    assert not session.engine.production_started, "nothing to finish yet"
    assert session.good_cable() == "OK"  # the very first cable counts
    assert session.engine.production_started
    assert [row["TD_OVERALL_STATUS"] for row in session.rows()] == ["OK"]


def test_a_bad_first_cable_is_an_ordinary_ng_cable(session):
    session.start_production()
    session.measure(5.0, 0.0, 0.0)
    session.wait(ev.CableSaved, ok=False)
    session.wait(ev.ReadyForCable)
    assert session.engine.production_started
    assert [row["TD_OVERALL_STATUS"] for row in session.rows()] == ["NG"]


def test_testing_goes_on_without_a_starting_label(session):
    session.paper.fail_on = "START"
    session.engine.start()
    assert session.wait(ev.Alert).title == "Starting label not printed"
    session.wait(ev.ReadyForCable)
    assert session.good_cable() == "OK"


def test_a_session_can_be_stopped_before_the_starting_label_is_pasted(session):
    session.engine.start()
    session.wait(ev.Prompt)
    session.engine.stop()
    assert session.engine.close() == [] and session.rig.closed
    assert not session.engine.production_started


# ----- the start button on the screen -----

START = 0x00C
AUTO, AT_HOME = 0x01, 0x02


@pytest.fixture
def startable(db, station):
    (station / "PushButtonPLCAddress.txt").write_text("M00C")
    session = Session(db, station, datetime(2026, 3, 5, 10, 0, 0))
    session.rig.coils.update({AUTO: True, AT_HOME: True})
    yield session
    session.rig.dead_writes = False
    session.engine.stop()


def until(condition):
    end = time.monotonic() + 3
    while not condition():
        assert time.monotonic() < end, "it did not happen"
        time.sleep(0.002)


def starts(session):
    return [on for address, on in session.rig.writes if address == START]


def test_start_presses_the_button_of_the_machine_and_lets_go(startable):
    engine = startable.engine
    engine.press_start()  # not before the session
    assert not engine.can_start and starts(startable) == []
    engine.start()
    until(lambda: engine._at_home)
    engine.press_start()
    engine.press_start()  # a double click is one press
    assert not engine.can_start
    startable.rig.coils[AT_HOME] = False  # the machine moves
    until(lambda: not engine._start_press.is_alive())
    assert starts(startable) == [True, False]
    assert not engine.can_start
    engine.press_start()  # it would cut into the pull
    assert starts(startable) == [True, False]
    startable.rig.coils[AT_HOME] = True
    until(lambda: engine.can_start)


def test_a_machine_that_keeps_home_on_has_started_all_the_same(startable):
    """As AT9 does. Another START would cut into the pull."""
    engine = startable.engine
    startable.start_production()
    until(lambda: engine.can_start and engine._plc.is_pull1_clear)
    engine._timings = replace(FAST, start_taken=0.5)
    engine.press_start()
    time.sleep(0.1)
    startable.rig.coils[PULL1_OK] = True
    until(lambda: not engine._start_press.is_alive())
    startable._let_polls_pass()
    assert not any(isinstance(event, ev.Message) and event.is_bad for event in list(startable.events.queue))
    assert not engine.can_start
    startable.rig.callbacks.on_lengths([0.15, 0.97])
    startable.rig.coils.update({PULL2_OK: True, 0x07: True})
    startable.wait(ev.ReadyForCable)
    assert engine.can_start, "also while the PLC still shows the last cable"


def test_after_the_plcs_result_no_more_lengths_are_awaited(session):
    session.start_production()
    session.engine._timings = replace(FAST, pull_notice=0.0, lengths_wait=30.0)
    until(lambda: session.engine._plc.is_clear)
    session.rig.callbacks.on_lengths([0.1, -0.1])
    time.sleep(0.05)
    session.rig.coils.update({PULL2_OK: True, 0x07: True})
    session.wait(ev.Judged)


def test_start_waits_until_the_last_cable_is_finished(startable):
    startable.start_production()
    until(lambda: startable.engine.can_start)
    startable.measure(15.0, 0.1, -0.1)
    startable.wait(ev.ScanWindow, is_open=True)
    startable.engine.press_start()
    assert not startable.engine.can_start and starts(startable) == []
    startable.wait(ev.ReadyForCable)
    until(lambda: startable.engine.can_start)


def test_the_operator_is_told_that_the_machine_did_not_start(startable):
    startable.engine.start()
    until(lambda: startable.engine._at_home)
    startable.engine.press_start()
    assert "did not start" in startable.wait(ev.Message, is_bad=True).text
    until(lambda: startable.terminal)
    assert "START clicked, M000C switched on" in startable.terminal[0]
    assert "the machine did not start within 0.1 s" in startable.terminal[0]
    until(lambda: startable.engine.can_start)


def test_the_start_signal_never_stays_on(startable):
    startable.engine.start()
    write = startable.rig.write_coil

    def lose_the_line(address, on):
        if address == START and not on and startable.rig.dead_writes:
            raise RigError("PLC: no answer")
        write(address, on)

    startable.rig.dead_writes = True
    startable.rig.write_coil = lose_the_line
    startable.engine.press_start()
    startable.wait(ev.Alert, title="Start signal still on")
    assert starts(startable) == [True] and not startable.engine.can_start
    startable.rig.dead_writes = False  # the PLC answers again
    until(lambda: starts(startable) == [True, False])

    until(lambda: startable.engine.can_start)
    startable.rig.dead_writes = True
    startable.engine.press_start()
    startable.wait(ev.Alert, title="Start signal still on")
    startable.engine.stop()
    assert any("start signal" in problem for problem in startable.engine.close())


@pytest.mark.parametrize("address", [None, "P0007"])
def test_a_button_that_can_only_be_read_is_not_pressed(db, station, address):
    if address:
        (station / "PushButtonPLCAddress.txt").write_text(address)
    session = Session(db, station, datetime(2026, 3, 5, 10, 0, 0))
    session.engine.start()
    writes = list(session.rig.writes)
    session.engine.press_start()
    assert not session.engine.has_start_button and not session.engine.can_start
    assert session.rig.writes == writes
    session.engine.stop()


# ----- cables -----


def test_a_good_cable_is_saved_labelled_scanned_and_counted(session):
    session.start_production()
    assert session.good_cable() == "OK"
    row = session.rows()[0]
    assert (row["L1"], row["P1"], row["P2"]) == (15.0, 0.1, -0.1), "the peak load is kept"
    assert row["TD_TRACEABILITY_CODE"] == "260305I1G1A0000001"
    assert (row["TD_OVERALL_STATUS"], row["TD_BARCODE_SCAN_RESULT"]) == ("OK", "OK")
    assert session.paper.texts("CABLE") == ["CABLE|260305I1G1A0000001|15.0|+0.10"]
    lot = [e for e in session.seen if isinstance(e, ev.LotChanged)][-1].progress
    assert (lot.count, lot.size, lot.total_today) == (1, 2, 1)


def test_loads_do_not_leak_into_the_next_cable(session):
    session.start_production()
    session.good_cable()
    session.measure(3.0, 0.0, 0.0)
    session.wait(ev.CableSaved, ok=False)
    assert session.rows()[1]["L1"] == 3.0


@pytest.mark.parametrize(
    "load, lengths",
    [(25.0, (0, 0)), (9.9, (0, 0)), (15.0, (0.51, 0)), (15.0, (0, float("nan"))), (15.0, (0,))],
)
def test_out_of_limits_unreadable_or_missing_values_are_ng(session, load, lengths):
    session.start_production()
    session.measure(load, *lengths)
    assert session.wait(ev.Judged).ok is False
    session.wait(ev.ReadyForCable)
    row = session.rows()[0]
    assert (row["TD_OVERALL_STATUS"], row["TD_TRACEABILITY_CODE"]) == ("NG", None)
    assert session.paper.texts("CABLE") == []


def judged_within(session, seconds):
    time.sleep(seconds)
    events = list(session.events.queue)
    return [event.ok for event in events if isinstance(event, ev.Judged)]


@pytest.mark.parametrize("coil", [PULL2_OK, PULL2_NG, 0x07, 0x08])  # or the PLC's result, if that is seen first
def test_the_verdict_comes_after_the_second_pull(session, coil):
    session.start_production()
    until(lambda: session.engine._plc.is_clear)
    session.rig.load = 15.0
    session._let_polls_pass()
    session.rig.coils[PULL1_OK] = True
    session.rig.callbacks.on_lengths([0.1, -0.1])
    assert judged_within(session, 0.3) == [], "the first pull is not the end of the test"
    session.rig.coils[coil] = True
    assert session.wait(ev.Judged).ok is True


def test_the_lengths_of_the_second_pull_count(session):
    """Not those that the sensor sent some time before it."""
    session.start_production()
    session.engine._timings = replace(FAST, pull_notice=0.02, lengths_wait=1.0)
    until(lambda: session.engine._plc.is_clear)
    session.rig.load = 15.0
    session._let_polls_pass()
    session.rig.callbacks.on_lengths([0.1, -0.1])
    time.sleep(0.1)
    session.rig.coils[PULL2_OK] = True
    assert judged_within(session, 0.1) == []
    session.rig.callbacks.on_lengths([0.9, -0.1])
    assert session.wait(ev.Judged).ok is False


def test_without_lengths_a_cable_does_not_pass(session):
    session.start_production()
    session.measure(15.0)
    assert session.wait(ev.Alert).title == "No length values"
    assert session.wait(ev.Judged).ok is False
    session.wait(ev.ReadyForCable)
    assert [row["TD_OVERALL_STATUS"] for row in session.rows()] == ["NG"]

    session.engine.validate_ending()
    session.measure(15.0)
    assert "NOT OK" in session.wait(ev.Message).text, "a silent sensor does not prove that bad cables are rejected"
    session.wait(ev.ReadyForCable)


def test_lengths_without_a_second_pull_do_not_count_for_the_next_cable(session):
    session.start_production()
    session.engine._timings = replace(FAST, lengths_kept=0.1)
    session.rig.callbacks.on_lengths([0.1, -0.1])
    assert "no 2nd pull" in session.wait(ev.Message, is_bad=True).text
    session.measure(15.0)
    assert session.wait(ev.Judged).ok is False


def test_the_last_second_pull_does_not_count_for_the_next_cable(session):
    session.start_production()
    session.good_cable()  # and the PLC still shows it
    session.rig.callbacks.on_lengths([0.1, -0.1])
    assert judged_within(session, 0.3) == []


# ----- the log in the terminal -----


def test_every_verdict_is_explained_in_the_terminal(session):
    session.start_production()
    session.rig.callbacks.on_raw("LVDT", b"ID01,2,+0010,-0010\r\n")
    session.good_cable()
    session.measure(5.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    good, bad = session.terminal
    assert "part CBL-1  machine PB1" in good and "VERDICT: PASS" in good
    assert "PLC: 2nd PULL OK on" in good and "2nd PULL OK  M0005  ON" in good
    assert "length sensor: P1 0.10, P2 -0.10" in good
    assert ", highest 15 at " in good and ", highest 5 at " in bad
    assert r"1 values, last: b'ID01,2,+0010,-0010\r\n'" in good
    assert "VERDICT: NG" in bad and "ID01" not in bad, "only what belongs to this cable"
    assert [line.split()[-1] for line in bad.splitlines() if "limits" in line] == ["NG", "OK", "OK"]


@pytest.mark.parametrize(
    "sent, reason",
    [
        (b"", "LVDT sent nothing: check its cable, power and COM port"),
        (b"\xff\x00garbage", "LVDT did not send a line such as ID01,2,+0012,-0034: check its baud rate and format"),
    ],
)
def test_an_unreadable_length_says_why(session, sent, reason):
    session.start_production()
    if sent:
        session.rig.callbacks.on_raw("LVDT", sent)
    session.measure(15.0)
    session.wait(ev.ReadyForCable)
    log = session.terminal[0]
    assert log.count(f"unreadable  limits -0.5 to 0.5 mm  NG - {reason}") == 2
    assert ("NOT UNDERSTOOD: 9 bytes" if sent else "NOTHING RECEIVED") in log
    assert sent == b"" or r"b'\xff\x00garbage'" in log


def test_a_test_without_a_verdict_is_shown_at_the_end(session):
    session.start_production()
    until(lambda: session.engine._plc.is_clear)
    session.rig.coils[PULL1_OK] = True
    session._let_polls_pass()
    session.engine.stop()
    session.engine.close()
    assert len(session.terminal) == 1
    assert "1st PULL OK on" in session.terminal[0] and "the test was not finished" in session.terminal[0]


def test_nothing_is_shown_without_a_test(session):
    session.start_production()
    session._let_polls_pass()
    session.engine.stop()
    session.engine.close()
    assert session.terminal == []


def test_limits_are_inclusive(session):
    session.start_production()
    session.measure(20.0, 0.5, -0.5)
    assert session.wait(ev.Judged).ok is True


def test_a_wrong_scan_pulses_the_mismatch_alert(session):
    session.start_production()
    assert session.good_cable(scan="something else") == "NG"
    session._let_polls_pass(), session._let_polls_pass(), session._let_polls_pass()
    assert [w for w in session.rig.writes if w[0] == MISMATCH] == [(MISMATCH, True), (MISMATCH, False)]


def test_a_missing_scan_is_recorded_and_alerts(session):
    session.start_production()
    assert session.good_cable(scan=None) == "***"
    assert (NO_SCAN, True) in session.rig.writes
    assert session.rows()[0]["TD_BARCODE_SCAN_RESULT"] == "***"


def test_without_the_scan_a_label_is_printed_and_nobody_waits_for_it(session):
    session.start_production()
    session.engine.scans_label = False
    session.measure(15.0, 0.1, -0.1)
    assert session.wait(ev.ScanRecorded).result == "OFF"
    session.wait(ev.ReadyForCable)
    assert ev.ScanWindow not in map(type, session.seen)
    assert len(session.paper.texts("CABLE")) == 1
    assert not {NO_SCAN, MISMATCH} & {address for address, _ in session.rig.writes}
    session.engine.scans_label = True  # back on, from the next cable
    assert session.good_cable() == "OK"
    assert [row["TD_BARCODE_SCAN_RESULT"] for row in session.rows()] == ["OFF", "OK"]


def test_full_and_partial_lots(session):
    session.start_production()
    for _ in range(3):
        session.good_cable()
    session.engine.stop()
    session.engine.print_ending_label()
    assert session.engine.close() == []
    assert session.paper.texts("LOT") == [
        "LOT|1|2|260305I1G1A0000001|260305I1G1A0000002|050326",
        "LOT|2|1|260305I1G1A0000003|260305I1G1A0000003|050326",
    ]
    assert session.paper.texts("END") == [f"END|{PART}|10:00:00"]
    assert session.rig.writes[-1] == (PROGRAM, False)
    assert session.rig.closed


def test_midnight_closes_the_lot_and_restarts_the_serial(session, db):
    session.start_production()
    session.good_cable()
    session.now = datetime(2026, 3, 6, 0, 5)
    session.good_cable()
    assert session.paper.texts("LOT") == ["LOT|1|1|260305I1G1A0000001|260305I1G1A0000001|050326"]
    assert session.rows()[1]["TD_TRACEABILITY_CODE"] == "260306I1G1A0000001"
    session.engine.stop()
    session.engine.close()
    assert [lot.number for lot in Lots(db).for_part(PART, date(2026, 3, 6))] == [1]


def test_a_cable_that_cannot_be_saved_is_not_labelled_or_counted(session, monkeypatch):
    session.start_production()

    def fail(self, **_):
        raise database_module.Error("server has gone away")

    with monkeypatch.context() as patch:
        patch.setattr(TestRecords, "save_ok", fail)
        session.measure(15.0, 0.0, 0.0)
        assert "test it again" in session.wait(ev.Alert).text
        assert "NOT SAVED" in session.wait(ev.Message, is_bad=True).text
        session.wait(ev.ReadyForCable)
    assert session.paper.texts("CABLE") == []
    session.good_cable()
    assert [row["TD_LOT_NUMBER"] for row in session.rows()] == ["0000001"]
    lot = [e for e in session.seen if isinstance(e, ev.LotChanged)][-1].progress
    assert lot.total_today == 1


def test_printer_failures_are_reported(session, db):
    session.start_production()
    session.paper.fail_on = "LOT"
    session.good_cable()
    session.good_cable()
    alert = next(e for e in session.seen if isinstance(e, ev.Alert))
    assert alert.title == "Lot label not printed"
    assert [lot.is_printed for lot in Lots(db).for_part(PART, date(2026, 3, 5))] == [False]

    session.paper.fail_on = "CABLE"
    session.measure(15.0, 0.0, 0.0)
    assert session.wait(ev.Alert).title == "Label not printed"


@pytest.mark.parametrize(
    "coils, expected",
    [({9: True}, "PASS"), ({10: True}, "NG"), ({0x0B: False}, "OFF"), ({}, None)],
)
def test_camera_result_is_recorded(session, coils, expected):
    session.rig.coils.update(coils)
    session.start_production()
    session._let_polls_pass()
    session.good_cable()
    assert session.rows()[0]["CAM1"] == expected


CAMERA_OK, CAMERA_NG, RESULT_OK, RESULT_NG = 0x09, 0x0A, 0x07, 0x08


def test_a_result_the_plc_still_holds_does_not_count_for_the_next_cable(session):
    session.start_production()
    session._let_polls_pass()
    session.rig.coils.update({CAMERA_NG: True, RESULT_NG: True})
    session.measure(99.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    session._let_polls_pass()  # the next cable is not in place yet

    session.rig.coils.update({CAMERA_NG: False, RESULT_NG: False, PULL2_OK: False})  # now it is
    session._let_polls_pass()
    session.rig.coils.update({CAMERA_OK: True, RESULT_OK: True})
    session.good_cable()
    assert [row["CAM1"] for row in session.rows()] == ["NG", "PASS"]


def test_a_camera_that_says_nothing_leaves_the_result_empty(session):
    session.start_production()
    session._let_polls_pass()
    session.rig.coils.update({CAMERA_NG: True, RESULT_NG: True})
    session.measure(99.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    session._let_polls_pass()
    session.rig.coils.update({CAMERA_NG: False, RESULT_NG: False})
    session.good_cable()
    assert [row["CAM1"] or "" for row in session.rows()] == ["NG", ""]


def test_a_verdict_arriving_with_the_lengths_is_not_missed(session):
    session.start_production()
    session._let_polls_pass()
    session.rig.load = 15.0
    session._let_polls_pass()
    session.rig.coils.update({CAMERA_OK: True, RESULT_OK: True})
    session.rig.callbacks.on_lengths([0.0, 0.0])
    session.wait(ev.ScanWindow, is_open=True)
    assert [row["CAM1"] for row in session.rows()] == ["PASS"]


def test_sensor_and_plc_state_reach_the_screen(session):
    session.rig.inputs[0x401] = True
    session.rig.coils[0x02] = True
    session.engine.start()
    status = session.wait(ev.MachineStatus)
    assert status.sensors == {"L1": True}, "only labels in use are read"
    assert status.coils["home"] and not status.coils["auto"]


@pytest.mark.parametrize("has_labels", [True, False])
def test_a_test_runs_without_fixture_sensors(db, station, has_labels):
    (station / "InputSensors.txt").write_text("")
    if not has_labels:
        db.execute("DELETE FROM TBL_MODEL_LABEL_DETAILS")
    session = Session(db, station, datetime(2026, 3, 5, 10, 0, 0))
    session.start_production()
    assert session.wait(ev.MachineStatus).sensors == {}
    assert session.good_cable() == "OK"
    session.engine.stop()


def test_a_sensor_without_an_address_is_explained(db, station):
    (station / "InputSensors.txt").write_text("X0400")  # the part uses the second one
    with pytest.raises(SessionError, match="fewer addresses"):
        Session(db, station, datetime(2026, 3, 5))


def test_a_lost_plc_is_reported_once_and_recovers(session):
    session.engine.start()
    session.wait(ev.MachineStatus)
    session.rig.dead = True
    assert session.wait(ev.RigFault).text == "PLC: no answer"
    session._let_polls_pass()
    session.rig.dead = False
    assert session.wait(ev.RigFault).text == ""


def test_the_end_of_one_fault_does_not_end_another(session):
    session.engine._set_fault("loads", "L1: gone")
    session.engine._set_fault("plc", "PLC: no answer")
    session.engine._set_fault("plc", "")
    faults = [session.wait(ev.RigFault) for _ in range(3)]
    assert [(fault.source, bool(fault.text)) for fault in faults] == [("loads", True), ("plc", True), ("plc", False)]


def test_a_lost_sensor_says_how_to_go_on(session):
    session.engine.start()
    session.rig.callbacks.on_error("LVDT: connection lost")
    assert "start again" in session.wait(ev.RigFault).text


def test_an_unexpected_error_is_not_silent(session, monkeypatch):
    session.start_production()

    def fail(*_, **__):
        raise KeyError("template")

    with monkeypatch.context() as patch:
        patch.setattr("eol_tester.engine.labels.cable_label", fail)
        session.measure(15.0, 0.0, 0.0)
        assert session.wait(ev.Message, is_bad=True).text == "Testing has stopped"
        assert "KeyError" in session.wait(ev.Alert).text
    assert len(session.rows()) == 1
    session.engine.stop()
    assert session.engine.close() == []
    assert session.rig.closed


def test_a_part_ends_with_a_rejected_ng_cable(session):
    session.start_production()
    session.good_cable()
    session.engine.validate_ending()
    assert session.engine.expects_ng_cable

    session.measure(15.0, 0.0, 0.0)  # a good cable does not prove anything
    assert "NOT OK" in session.wait(ev.Message).text
    session.wait(ev.ReadyForCable)
    session.measure(99.0, 0.0, 0.0)
    assert session.wait(ev.Message).text == "NG validation successful"
    session.wait(ev.EndingValidated)

    session.engine.stop()
    assert session.engine.close() == []
    assert (PROGRAM, False) in session.rig.writes
    assert len(session.rows()) == 1  # validation cables are not production
    assert len(session.paper.texts("LOT")) == 1


def test_asking_for_the_next_model_during_a_scan_finishes_that_cable_first(session):
    session.start_production()
    session.measure(15.0, 0.1, -0.1)
    session.wait(ev.ScanWindow, is_open=True)
    session.engine.validate_ending()
    session.engine.submit_scan(session.paper.texts("CABLE")[-1].split("|")[1])
    assert session.wait(ev.ScanRecorded).result == "OK"
    session.wait(ev.ReadyForCable)
    session.measure(99.0, 0.0, 0.0)
    session.wait(ev.EndingValidated)
    assert len(session.rows()) == 1


def test_stopping_during_a_scan_still_counts_the_saved_cable(session, db):
    session.start_production()
    session.measure(15.0, 0.0, 0.0)
    session.wait(ev.ScanWindow, is_open=True)
    session.engine.stop()
    session.engine.close()
    assert len(session.rows()) == 1
    assert [lot.size for lot in Lots(db).for_part(PART, date(2026, 3, 5))] == [1]


def test_setup_problems_are_explained(db, station):
    def build():
        Session(db, station, datetime(2026, 3, 5))

    (station / "lot.prn").unlink()
    with pytest.raises(SessionError, match="lot.prn was not found"):
        build()
    (station / "MachineOnPLCCoilAddress.txt").write_text("")
    with pytest.raises(SessionError, match="MachineOnPLCCoilAddress.txt is missing or empty"):
        build()
    db.execute("DELETE FROM TBL_LOT_LABEL_SETTINGS")
    with pytest.raises(SessionError, match="no lot label settings"):
        build()
    db.execute("DELETE FROM TBL_MODEL_SPECIFICATION")
    with pytest.raises(SessionError, match="no specifications"):
        build()
    db.execute("UPDATE TBL_MODEL_MASTER SET MM_STATUS = FALSE")
    with pytest.raises(SessionError, match="No part has the ALC code"):
        build()
