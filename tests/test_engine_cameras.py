"""The cameras within the test cycle, with pretend cameras. See test_inspection.py for the real checks."""

import threading
import time
from dataclasses import replace
from datetime import datetime

import pytest

from eol_tester import engine as ev
from eol_tester import session as session_module
from eol_tester.domain import CameraResult, CheckReading
from eol_tester.vision import config as vision_config

from .test_engine import CAMERA_OK, FAST, MACHINE_ON, PART, Session, station  # noqa: F401

HOME, BUTTON = 0x02, 0x07  # the button is an input, so it does not clash with the coil 0x07
VISION_OK, VISION_NG = 0x88, 0x89


def result(camera, verdict, text="", no_cable=False):
    readings = (CheckReading("STRIPES", verdict, text, "" if verdict == "PASS" else text),) if verdict else ()
    return CameraResult(camera, verdict, readings, no_cable, picture_file=f"{camera}.jpg")


class FakeCameras:
    """Says what the test tells it to. `gate` holds the verdict back while it is closed."""

    def __init__(self):
        self.checks = {"cam1": ["STRIPES"], "cam2": ["OBJECT"]}
        self.says = [result("CAM1", "PASS"), result("CAM2", "PASS")]
        self.taken = 0
        self.judged = 0
        self.is_open = False
        self.broken = False
        self.gate = threading.Event()
        self.gate.set()

    def open(self):
        self.is_open = True

    def close(self):
        self.is_open = False

    def take(self):
        self.taken += 1
        if self.broken:
            raise OSError("USB error")
        return self.says  # what was in the fixture at this moment

    def judge(self, pictures):
        self.gate.wait(5)
        self.judged += 1
        return pictures

    def stored_picture(self, result):
        return f"picture of {result.camera}".encode()


@pytest.fixture
def cameras(monkeypatch):
    cameras = FakeCameras()
    monkeypatch.setattr(session_module, "_cameras", lambda part: cameras)
    return cameras


def begin(db, folder, **files):
    for name, text in files.items():
        (folder / f"{name}.txt").write_text(text)
    session = Session(db, folder, datetime(2026, 3, 5, 10, 0, 0))
    session.rig.coils[HOME] = True
    session.start_production()
    time.sleep(0.12)  # the button is read first: one that is down from before is not a press
    session.seen.clear()
    return session


@pytest.fixture
def session(db, station, cameras):  # noqa: F811
    """Without a push button: the pictures are taken when the machine is done."""
    session = begin(db, station)
    yield session
    finish(session, cameras)


@pytest.fixture
def pressed(db, station, cameras):  # noqa: F811
    """With a push button and coils for the verdict."""
    session = begin(db, station, PushButtonPLCAddress="P0007", VisionResultPLCAddress="M0088,M0089")
    yield session
    finish(session, cameras)


def finish(session, cameras):
    cameras.gate.set()
    session.engine.stop()
    session.engine.close()


def eventually(condition):
    end = time.monotonic() + 3
    while not condition():
        assert time.monotonic() < end, "it did not happen"
        time.sleep(0.002)


def press(session):
    session.rig.inputs[BUTTON] = True
    time.sleep(0.12)
    session.rig.inputs[BUTTON] = False
    time.sleep(0.12)


def names(session):
    return [type(event).__name__ for event in session.seen]


def signals(session):
    return [(address, on) for address, on in session.rig.writes if address in (VISION_OK, VISION_NG)]


def test_verdicts_and_pictures_are_saved_with_a_good_cable(session, cameras):
    assert cameras.is_open
    assert session.good_cable() == "OK"
    row = session.rows()[0]
    assert (row["TD_OVERALL_STATUS"], row["CAM1"], row["CAM2"]) == ("OK", "PASS", "PASS")
    session.engine.stop()
    session.engine.close()
    assert not cameras.is_open
    records = session.engine._records
    assert records.pictures(row["ID"]) == {"CAM1": b"picture of CAM1", "CAM2": b"picture of CAM2"}
    records.delete([row["ID"]])
    assert records.pictures(row["ID"]) == {}, "the pictures go with their record"


@pytest.mark.parametrize("verdict", ["NG", "ERROR"])
@pytest.mark.parametrize("camera", ["CAM1", "CAM2"])
def test_a_cable_with_good_values_fails_on_either_camera(session, cameras, camera, verdict):
    cameras.says = [result(c, verdict if c == camera else "PASS", "red x2") for c in ("CAM1", "CAM2")]
    session.measure(15.0, 0.0, 0.0)
    judged = session.wait(ev.Judged)
    assert not judged.ok and all(spec.ok for spec in judged.results)
    session.wait(ev.ReadyForCable)
    row = session.rows()[0]
    assert row["TD_OVERALL_STATUS"] == "NG" and row[camera] == verdict
    assert session.paper.texts("CABLE") == [], "no label"
    assert names(session).index("CamerasJudged") < names(session).index("Judged")


def test_bad_values_fail_a_cable_the_cameras_pass(session):
    session.measure(5.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    row = session.rows()[0]
    assert (row["TD_OVERALL_STATUS"], row["CAM1"], row["CAM2"]) == ("NG", "PASS", "PASS")


def test_the_known_bad_cable_is_not_shown_to_the_cameras(session, cameras):
    session.engine.validate_ending()
    session.measure(5.0, 0.0, 0.0)
    session.wait(ev.EndingValidated)
    assert cameras.taken == 0 and session.rows() == []


def test_the_cameras_take_the_place_of_the_sensors(session, cameras):
    assert session.setup.model.sensors and session.setup.sensor_addresses == {}
    assert session.wait(ev.MachineStatus).sensors == {}


def test_the_sensors_stay_where_nothing_is_taught(db, station, cameras):  # noqa: F811
    cameras.checks = {"cam1": [], "cam2": []}
    session = begin(db, station)
    assert session.wait(ev.MachineStatus).sensors == {"L1": False}
    finish(session, cameras)


def test_a_camera_without_a_taught_part_leaves_the_result_to_the_plc(session, cameras):
    cameras.says = [result("CAM1", ""), result("CAM2", "")]
    session.rig.coils[CAMERA_OK] = True
    session._let_polls_pass()
    session.good_cable()
    row = session.rows()[0]
    assert (row["TD_OVERALL_STATUS"], row["CAM1"], row["CAM2"]) == ("OK", "PASS", None)


def test_a_camera_that_breaks_down_fails_the_cable(session, cameras):
    cameras.broken = True
    session.measure(15.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    row = session.rows()[0]
    assert (row["TD_OVERALL_STATUS"], row["CAM1"], row["CAM2"]) == ("NG", "ERROR", "ERROR")
    cameras.broken = False
    assert session.good_cable() == "OK"


def test_a_camera_check_that_never_ends_fails_the_cable(session, cameras):
    session.engine._timings = replace(FAST, camera_limit=0.1)
    cameras.gate.clear()
    session.measure(15.0, 0.0, 0.0)
    assert "no verdict in time" in session.wait(ev.CamerasJudged).results[0].problems
    session.wait(ev.ReadyForCable)
    assert session.rows()[0]["CAM1"] == "ERROR"
    cameras.gate.set()
    eventually(lambda: cameras.judged == 1)
    assert session.good_cable() == "OK"
    assert [type(e) for e in session.seen].count(ev.CamerasJudged) == 2, "the late verdict is dropped"


def test_a_result_is_kept_when_its_pictures_cannot_be_stored(session, db):
    db.execute("RENAME TABLE TBL_TEST_IMAGES TO HIDDEN_IMAGES")
    try:
        session.good_cable()
        session.engine.stop()
        session.engine.close()
        while not session.events.empty():
            session.seen.append(session.events.get())
        alerts = [event.text for event in session.seen if isinstance(event, ev.Alert)]
        assert len(alerts) == 1 and "python db.py" in alerts[0]
        assert session.rows()[0]["TD_OVERALL_STATUS"] == "OK"
    finally:
        db.execute("RENAME TABLE HIDDEN_IMAGES TO TBL_TEST_IMAGES")


# ----- with the machine's push button -----


def test_the_button_takes_the_pictures_before_the_result(pressed, cameras):
    press(pressed)
    pressed.wait(ev.CamerasJudged)
    assert (cameras.taken, pressed.rows()) == (1, [])
    pressed.good_cable()
    assert cameras.taken == 1, "the cable may be taken out as soon as the machine is done"
    assert pressed.rows()[0]["CAM1"] == "PASS"


def test_a_result_waits_for_slow_verdicts(pressed, cameras):
    cameras.gate.clear()
    cameras.says = [result("CAM1", "NG"), result("CAM2", "PASS")]
    press(pressed)
    pressed.measure(15.0, 0.0, 0.0)
    pressed.wait(ev.Message, text="The cameras are still checking the cable")
    assert pressed.rows() == []
    cameras.gate.set()
    assert not pressed.wait(ev.Judged).ok


def test_a_missed_press_is_made_up_for_at_the_end(pressed, cameras):
    pressed.good_cable()
    assert cameras.taken == 1


def test_a_button_held_down_or_pressed_again_does_not_count(pressed, cameras):
    pressed.rig.inputs[BUTTON] = True
    eventually(lambda: cameras.taken == 1)
    time.sleep(0.15)
    pressed.rig.inputs[BUTTON] = False
    pressed.rig.coils[HOME] = False  # the test is running
    time.sleep(0.12)
    press(pressed)
    assert cameras.taken == 1


def test_a_test_started_again_later_gets_new_pictures(pressed, cameras):
    pressed.engine._timings = replace(FAST, press_again=0.3)
    cameras.says = [result("CAM1", "NG"), result("CAM2", "PASS")]
    press(pressed)  # the machine stops half-way, and the operator puts in another cable
    time.sleep(0.2)
    cameras.says = [result("CAM1", "PASS"), result("CAM2", "PASS")]
    press(pressed)
    assert cameras.taken == 2
    pressed.good_cable()
    assert pressed.rows()[0]["CAM1"] == "PASS"


def test_an_early_press_never_gives_a_cable_the_pictures_of_the_one_before(pressed, cameras):
    pressed.engine._timings = replace(FAST, ng_hold=0.6)
    pressed.measure(5.0, 0.0, 0.0)
    pressed.wait(ev.CableSaved, ok=False)
    press(pressed)  # the finished cable is still in the machine, which does not start
    assert cameras.taken == 2
    pressed.wait(ev.ReadyForCable)
    time.sleep(0.03)
    cameras.says = [result("CAM1", "NG"), result("CAM2", "PASS")]
    press(pressed)  # sooner than a second press counts otherwise
    assert cameras.taken == 3
    pressed.measure(15.0, 0.0, 0.0)
    pressed.wait(ev.ReadyForCable)
    assert pressed.rows()[1]["CAM1"] == "NG"


def test_without_a_cable_nothing_is_saved(pressed, cameras):
    cameras.says = [result("CAM1", "ERROR", "no cable", no_cable=True), result("CAM2", "PASS")]
    press(pressed)
    pressed.measure(0.0, 0.0, 0.0)
    assert not pressed.wait(ev.Judged).ok
    assert pressed.wait(ev.Alert).title == "No cable"
    pressed.wait(ev.ReadyForCable)
    assert pressed.rows() == []


def test_a_cable_taken_out_too_soon_is_saved_as_ng(session, cameras):
    cameras.says = [result("CAM1", "ERROR", "no cable", no_cable=True), result("CAM2", "PASS")]
    session.measure(15.0, 0.0, 0.0)
    session.wait(ev.ReadyForCable)
    assert (session.rows()[0]["TD_OVERALL_STATUS"], session.rows()[0]["CAM1"]) == ("NG", "ERROR")


# ----- telling the PLC -----


def test_the_plc_is_told_the_verdict_until_the_cable_is_finished(pressed, cameras):
    assert signals(pressed) == [(VISION_OK, False), (VISION_NG, False)]
    pressed.rig.writes.clear()
    press(pressed)
    assert signals(pressed) == [(VISION_OK, True)], "during the test"
    pressed.good_cable()
    assert signals(pressed) == [(VISION_OK, True), (VISION_OK, False)]
    order = [address for address, _ in pressed.rig.writes]
    assert order.index(VISION_OK) < order.index(MACHINE_ON), "it is gone before the next cable"

    cameras.says = [result("CAM1", "PASS"), result("CAM2", "ERROR")]
    pressed.measure(15.0, 0.0, 0.0)
    pressed.wait(ev.ReadyForCable)
    assert signals(pressed)[2:] == [(VISION_NG, True), (VISION_NG, False)]


def test_nothing_is_written_to_the_plc_without_the_address_file(session):
    session.good_cable()
    assert signals(session) == []


def test_our_own_verdict_is_not_taken_for_the_plcs_camera(db, station, cameras):  # noqa: F811
    cameras.says = [result("CAM1", ""), result("CAM2", "PASS")]
    session = begin(db, station, PushButtonPLCAddress="P0007", VisionResultPLCAddress="M0009,M000A")
    try:
        write = session.rig.write_coil

        def write_and_show(address, on):
            write(address, on)
            session.rig.coils[address] = on

        session.rig.write_coil = write_and_show
        press(session)
        assert session.rig.coils[CAMERA_OK]
        session.good_cable()
        assert (session.rows()[0]["CAM1"], session.rows()[0]["CAM2"]) == (None, "PASS")
        assert not session.rig.coils[CAMERA_OK]
    finally:
        finish(session, cameras)


def test_start_on_the_screen_takes_the_pictures_too(db, station, cameras):  # noqa: F811
    session = begin(db, station, PushButtonPLCAddress="M00C")
    try:
        write = session.rig.write_coil

        def write_and_show(address, on):
            write(address, on)
            session.rig.coils[address] = on

        session.rig.write_coil = write_and_show
        eventually(lambda: session.engine.can_start)
        time.sleep(0.12)  # as in press(): the button is looked at 20 times a second
        session.engine._timings = replace(session.engine._timings, start_press=0.12)
        session.engine.press_start()
        eventually(lambda: "CamerasChecking" in [type(event).__name__ for event in list(session.events.queue)])
        assert session.good_cable() == "OK"
        assert (session.rows()[0]["CAM1"], session.rows()[0]["CAM2"]) == ("PASS", "PASS")
        assert names(session).count("CamerasChecking") == 1
    finally:
        finish(session, cameras)


# ----- setting up -----


@pytest.mark.parametrize(
    "name, text",
    [("PushButtonPLCAddress", "P0007 START"), ("VisionResultPLCAddress", "M0088"), ("VisionResultPLCAddress", "M0088,M0088")],
)
def test_bad_addresses_are_refused(db, station, cameras, name, text):  # noqa: F811
    with pytest.raises(session_module.SessionError):
        begin(db, station, **{name: text})


def test_cameras_are_off_until_they_are_switched_on(db, station):  # noqa: F811
    assert vision_config.cameras_on() == []
    assert session_module._cameras(PART) is None


def test_a_camera_without_a_device_stops_the_session(db, station):  # noqa: F811
    vision_config.save_vision_config({**vision_config.load_vision_config(), "vision_enabled": True, "cam2_enabled": True})
    vision_config.save_camera_config("cam1", 0, 1280, 720)
    with pytest.raises(session_module.SessionError, match="Camera 2 is switched on"):
        session_module._cameras(PART)
