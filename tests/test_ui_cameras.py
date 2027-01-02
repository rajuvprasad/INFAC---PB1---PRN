"""The screens with cameras: a test session, stored pictures, and every dialog of Vision Settings.

The cameras are drawn, and the dialogs are worked through their own buttons and fields.
"""

import subprocess
import sys
import time
from datetime import date

import pytest

from eol_tester.domain import CameraResult, CheckReading
from eol_tester.engine import MachineStatus
from eol_tester.hardware.rig import RigError
from eol_tester.station_files import StatusAddresses
from eol_tester.ui.test_console import TestScreen
from eol_tester.vision import camera
from eol_tester.vision import config as vision_config
from eol_tester.vision.optical import optical_check
from eol_tester.vision.part_inspection.vision_controller import VisionController
from eol_tester.vision.stripes import stripe_check

from . import fake_camera
from .fake_camera import STRIPE_GROUP, bench, striped_cable, teach_stripes
from .test_optical_check import CAP_BOX, FOAM_BOX, LIMITS, ROI
from .test_optical_check import scene as capped_cable
from .test_ui import app, dialogs, start_session, wait_until  # noqa: F401 - the fixtures


@pytest.fixture
def cameras(app, monkeypatch):  # noqa: F811
    from eol_tester.ui.vision import camera_dialog, page
    from eol_tester.ui.vision import widgets as vision_widgets

    vision_widgets.use_models(app.context.models)
    monkeypatch.setattr(page, "ask_login", lambda *_: "1234")
    monkeypatch.setattr(camera_dialog, "_windows_cameras", list)
    cameras = fake_camera.install(monkeypatch)
    cameras.pictures = {0: striped_cable(seed=50), 1: capped_cable(seed=3)}
    vision_config.save_camera_config("cam1", 0, 800, 450)
    vision_config.save_camera_config("cam2", 1, 1000, 300)
    yield cameras
    app.show_home()
    wait_until(app, lambda: not camera._STREAMS)  # every camera is let go


def switch_on(*keys):
    settings = vision_config.load_vision_config()
    settings.update({"vision_enabled": False, "cam2_enabled": False}, **dict.fromkeys(keys, True))
    vision_config.save_vision_config(settings)


def shown(view):
    """The verdict in a camera's frame, and its lines."""
    return [text for text in (label.cget("text") for label in (view._strip, *view._lines)) if text]


def on_picture(screen):
    """The labels on the picture of the part."""
    return [text for _, text, _ in screen._picture._labels.values()]


def lamp(screen):
    return screen._lamps["CAMERA"].cget("text").removeprefix("CAMERA\n")


def rows(app):  # noqa: F811
    return app.context.database.query("SELECT ID, TD_OVERALL_STATUS, CAM1, CAM2 FROM TBL_TEST_DATA ORDER BY ID")


# ----- the test screen and work data -----


def test_a_session_with_cameras(app, cameras):  # noqa: F811
    from eol_tester.ui.work_data import WorkDataScreen

    teach_stripes("cam1", "CBL-1001")
    switch_on("vision_enabled", "cam2_enabled")
    screen = start_session(app)
    assert list(screen._views) == ["CAM1", "CAM2"]
    assert "CAM2" in screen._cables.tree.cget("displaycolumns")
    first, second = screen._views.values()
    assert shown(first) == ["ON", "STRIPES  ready"] and shown(second) == ["ON", "Nothing taught"]
    wait_until(app, lambda: first._photo is not None)

    wait_until(app, lambda: screen.ready_count >= 1)
    assert on_picture(screen) == ["CAM1 STRIPES"], "instead of the sensor labels of the part"
    assert lamp(screen) == "ON"
    screen._simulate(True)  # the cameras check the first cable too
    wait_until(app, lambda: not screen._scan.instate(["disabled"]))
    assert shown(first)[0] == "PASS" and on_picture(screen) == ["CAM1 STRIPES PASS"]
    assert lamp(screen) == "PASS"
    assert first._held is not None and screen._popup is None
    screen._simulate_scan(screen._last_trace_code)
    wait_until(app, lambda: screen.ready_count >= 2)
    assert first._held is None, "live again for the next cable"
    assert on_picture(screen) == ["CAM1 STRIPES"] and lamp(screen) == "ON"

    cameras.pictures[0] = striped_cable((370, 400), seed=51)
    said, say = {}, screen._say  # what is shown beside each message: a busy computer may miss those two seconds

    def listen(text, *colour):
        said[text] = shown(first), on_picture(screen), lamp(screen)
        say(text, *colour)

    screen._say = listen
    screen._simulate(True)
    wait_until(app, lambda: screen._popup is not None)
    wait_until(app, lambda: "NG - CAM1" in said)
    # The PLC's own camera says PASS here: it does not count.
    assert said["NG - CAM1"] == (["NG", "STRIPES NG  yellow x2"], ["CAM1 STRIPES NG"], "NG")
    wait_until(app, lambda: screen.ready_count >= 3)
    assert shown(first) == ["ON", "STRIPES NG  yellow x2"], "in grey: it is about the last cable"

    app.show(WorkDataScreen)
    assert [(r["TD_OVERALL_STATUS"], r["CAM1"], r["CAM2"]) for r in rows(app)] == [
        ("OK", "PASS", None), ("NG", "NG", None),
    ]  # fmt: skip
    table = app._screen._table.tree
    table.selection_set(table.get_children()[0])
    frames = app._screen._pictures._frames
    wait_until(app, lambda: frames["CAM1"]._photo and frames["CAM2"]._photo)
    assert [frame._strip.cget("text") for frame in frames.values()] == ["PASS", "NOT CHECKED"], (
        "there is also a picture of the camera that checks nothing here"
    )
    wait_until(app, lambda: app.context.records.pictures(rows(app)[1]["ID"]))


def test_the_camera_lamp_shows_the_worst_of_all_checks(app, cameras):  # noqa: F811
    teach_stripes("cam1", "CBL-1001")
    switch_on("vision_enabled")
    screen = start_session(app)
    off = MachineStatus(dict.fromkeys(StatusAddresses.__dataclass_fields__, False), "OFF", {})
    screen._handle(off)
    assert lamp(screen) == "ON", "the PLC's camera is off, but ours check the part"

    def result(name, verdict, **more):
        return CameraResult(name, verdict, (CheckReading("STRIPES", verdict, ""),), **more)

    for first, second, expected in (
        (result("CAM1", "PASS"), result("CAM2", "PASS"), "PASS"),
        (result("CAM1", "PASS"), result("CAM2", "NG"), "NG"),
        (result("CAM1", "ERROR"), result("CAM2", "PASS"), "ERROR"),
        (result("CAM1", "ERROR", no_cable=True), result("CAM2", "NG"), "NO CABLE"),
        (result("CAM1", "PASS"), CameraResult("CAM2"), "PASS"),  # nothing taught there
    ):
        screen._show_checks([first, second])
        screen._handle(off)
        assert lamp(screen) == expected


def test_the_camera_lamp_is_empty_when_the_session_did_not_start(app, cameras, monkeypatch):  # noqa: F811
    def fail(*_):
        raise RigError("PLC: cannot open COM1")

    monkeypatch.setattr("eol_tester.hardware.simulator.SimulatedRig.open", fail)
    teach_stripes("cam1", "CBL-1001")
    switch_on("vision_enabled")
    screen = start_session(app)
    assert "cannot open COM1" in screen._alerts.texts[0] and lamp(screen) == "–"


def test_a_picture_can_be_opened_large(app, cameras):  # noqa: F811
    import cv2

    from eol_tester.ui.pictures import open_picture

    window = open_picture(app, "CAM1", cv2.imencode(".webp", striped_cable())[1].tobytes())
    app.update()
    assert window.winfo_children()[1].get_image().shape == (450, 800, 3)
    window.destroy()


def test_the_next_cable_keeps_its_verdict_when_the_last_one_is_done(app, cameras):  # noqa: F811
    from eol_tester import engine as events

    teach_stripes("cam1", "CBL-1001")
    switch_on("vision_enabled")
    screen = start_session(app)
    view = screen._views["CAM1"]
    screen._handle(events.CamerasChecking(is_next=True))
    screen._handle(events.CamerasJudged([CameraResult("CAM1", "PASS", picture=bench())]))
    screen._handle(events.ReadyForCable())
    assert view._held is not None
    screen._handle(events.ReadyForCable())
    assert view._held is None


def test_a_camera_without_a_device_stops_the_start(app, cameras):  # noqa: F811
    vision_config.save_camera_config("cam1", -1, 800, 450)
    switch_on("vision_enabled")
    screen = start_session(app)
    assert "Camera 1 is switched on but no device is chosen" in screen._alerts.texts[0]
    assert screen._engine is None and shown(screen._views["CAM1"]) == ["ON"]
    wait_until(app, lambda: "Not set up" in screen._views["CAM1"]._picture.cget("text"))


def test_the_cameras_are_live_before_a_part_is_loaded(app, cameras):  # noqa: F811
    switch_on("vision_enabled")
    app.show(TestScreen)
    screen = app._screen
    first, second = screen._views.values()
    wait_until(app, lambda: first._photo is not None and second._photo is not None)
    assert shown(first) == ["ON"] and shown(second) == ["OFF"]

    running = dict(camera._STREAMS)
    screen._check_employee("1234")
    screen._start_session("A1")
    assert camera._STREAMS == running, "the session goes on with the same pictures"
    assert set(screen._streams) == {"cam2"}
    app.show_home()
    assert not camera._STREAMS


def test_a_camera_that_was_unplugged_is_opened_again_by_the_session(app, cameras):  # noqa: F811
    switch_on("vision_enabled")
    app.show(TestScreen)
    wait_until(app, lambda: app._screen._streams)
    app._screen._check_employee("1234")
    app._screen._start_session("A1")
    inspector, picture = app._screen._engine.cameras, cameras.pictures.pop(0)
    wait_until(app, lambda: not inspector.stream("cam1").is_alive(), seconds=15)
    cameras.pictures[0] = picture
    inspector._reopen_if_lost("cam1")
    assert inspector.stream("cam1").is_alive()


def test_a_station_without_cameras_does_not_load_opencv():
    code = (
        "import sys, eol_tester.ui.home, eol_tester.ui.test_console, eol_tester.ui.work_data, eol_tester.session;"
        "sys.exit('cv2' in sys.modules)"
    )
    assert subprocess.run([sys.executable, "-c", code], timeout=60).returncode == 0


# ----- vision settings -----


class Dialog:
    """Finds the buttons and fields of an open dialog the way a person would."""

    def __init__(self, window):
        self.window = window

    def all(self, kind):
        found, queue = [], [self.window]
        while queue:
            widget = queue.pop(0)
            if widget.winfo_class() == kind:
                found.append(widget)
            queue.extend(widget.winfo_children())
        return found

    def button(self, text):
        return next(b for b in self.all("TButton") if b.cget("text") == text)

    def ready(self, text):
        return lambda: not self.button(text).instate(["disabled"])

    def says(self, text):
        return lambda: any(text in str(label.cget("text")) for label in self.all("Label"))

    def judges(self, verdict):
        return lambda: any(label.cget("text") == verdict for label in self.all("Label"))

    def lists_parts(self):
        """The part numbers have come from the database."""
        return any("CBL-1001" in str(box.cget("values")) for box in self.all("TCombobox"))

    @property
    def view(self):
        from eol_tester.ui.vision.roi_view import RoiView

        return next(c for c in self.all("Canvas") if isinstance(c, RoiView))

    def choose(self, position, value):
        box = self.all("TCombobox")[position]
        box.set(next(v for v in box.tk.splitlist(box.cget("values")) if v.startswith(value)))
        box.event_generate("<<ComboboxSelected>>")

    def capture(self):
        """Take a picture and wait until boxes can be drawn on it."""
        yield lambda: self.view.get_image() is not None and self.ready("Capture Frame")()
        self.button("Capture Frame").invoke()
        yield lambda: self.view._editable and self.ready("Capture Frame")()


def work_through(app, open_dialog, steps):  # noqa: F811
    """Open a dialog and go through `steps`, a generator that yields what to wait for."""
    failures = []

    def run():
        dialog = Dialog(app.grab_current())
        script, limit = steps(dialog), time.monotonic() + 15

        def step(condition):
            try:
                assert time.monotonic() < limit, "the dialog did not react in time"
                while condition():
                    condition = next(script)
            except StopIteration:
                return
            except BaseException as error:
                failures.append(error)
                app.tk.eval(dialog.window.protocol("WM_DELETE_WINDOW"))
                return
            app.after(20, step, condition)

        step(lambda: True)

    app.after(50, run)
    result = open_dialog()
    app.update()
    if failures:
        raise failures[0]
    return result


def test_the_page(app, cameras):  # noqa: F811
    app.show_home()
    app._screen._open_vision_settings()
    page = Dialog(app._screen)
    wait_until(app, page.says("Camera 0 ready"))
    wait_until(app, page.says("Camera 1 ready"))
    assert vision_config.cameras_on() == []
    boxes = page.all("TCheckbutton")
    boxes[0].invoke()
    assert vision_config.cameras_on() == ["cam1"]
    boxes[0].invoke()
    assert vision_config.cameras_on() == []
    del cameras.pictures[0]
    page.button("Re-check").invoke()
    wait_until(app, page.says("Camera 0 not responding"))


def test_the_tables_fit_the_smallest_window(app, cameras):  # noqa: F811
    from eol_tester.ui.vision.page import VisionSettingsScreen

    app.show(VisionSettingsScreen)
    app.state("normal")
    app.geometry("1180x700")
    page = Dialog(app._screen)
    for tab in ("Object", "Optical Measurement", "Stripes"):
        next(label for label in page.all("Label") if label.cget("text") == tab).event_generate("<Button-1>")
        app.update()
        tables = [table for table in page.all("Treeview") if table.winfo_ismapped()]
        assert app.winfo_width() == 1180 and len(tables) == 1
        widths = [tables[0].column(column, "width") for column in tables[0].cget("columns")]
        assert sum(widths) <= tables[0].winfo_width(), tab


def test_a_camera_is_only_switched_off_on_purpose(app, cameras, dialogs):  # noqa: F811
    from eol_tester.ui.vision.page import VisionSettingsScreen

    switch_on("vision_enabled")
    app.show(VisionSettingsScreen)
    app.update()
    box = Dialog(app._screen).all("TCheckbutton")[0]
    dialogs.yes = False
    box.invoke()
    assert "Cables then pass without its checks" in dialogs[-1]
    assert vision_config.camera_on("cam1") and box.instate(["selected"])
    dialogs.yes = True
    box.invoke()
    assert not vision_config.camera_on("cam1") and not box.instate(["selected"])
    asked = len(dialogs)
    box.invoke()
    assert vision_config.camera_on("cam1") and len(dialogs) == asked  # no question to switch it on
    history = app.context.actions.between(date.today(), date.today())
    assert [(row["OL_EMPLOYEE_CODE"], row["OL_ACTION"], row["OL_DESCRIPTION"]) for row in history] == [
        ("1234", "CAMERA_ON", "Camera 1"), ("1234", "CAMERA_OFF", "Camera 1"),
    ]  # fmt: skip


def test_teaching_and_deleting_are_in_the_login_history(app, cameras, monkeypatch):  # noqa: F811
    from eol_tester.ui.vision import page

    good = capped_cable()
    teach_stripes("cam1", "CBL-1001")
    check = optical_check.for_camera("cam1")
    check.save_scale(good, [(20, 20), (220, 20)], 20.0)
    check.teach("CBL-1001", [good], ROI, CAP_BOX, "left", LIMITS, FOAM_BOX)
    VisionController("cam1").build_and_save_model("CBL-1001", [good], FOAM_BOX, 0.7)
    for name in ("open_stripe_teach", "open_object_teach", "open_optical_teach"):
        monkeypatch.setattr(page, name, lambda *_: "CBL-2002")
    for name in ("open_camera_dialog", "open_optical_scale", "open_threshold_dialog"):
        monkeypatch.setattr(page, name, lambda *_, **__: True)
    app.show(page.VisionSettingsScreen)
    app.update()
    dialog = Dialog(app._screen)

    def click(text):
        for button in dialog.all("TButton"):
            if button.cget("text") == text and not button.instate(["disabled"]):
                button.invoke()

    click("Configure…")
    click("Calibrate…")
    click("Teach New Part")
    for table in dialog.all("Treeview"):
        taught = [row for row in table.get_children() if "CBL-1001" in f"{row} {table.item(row, 'values')}"]
        if taught:
            table.selection_set(taught[0])
            app.update()
            click("Threshold…")
            click("Delete")
    history = reversed(app.context.actions.between(date.today(), date.today()))
    entries = [(row["OL_ACTION"], row["OL_DESCRIPTION"], row["OL_PART_NUMBER"]) for row in history]
    for number, device in ((1, "0, 800 x 450"), (2, "1, 1000 x 300")):
        assert ("CAMERA_CHANGED", f"Camera {number}: device {device}", "") in entries
        assert ("CAMERA_CALIBRATED", f"Camera {number}, optical measurement", "") in entries
        for what in ("stripes", "object", "optical measurement"):
            assert ("PART_TAUGHT", f"Camera {number}, {what}", "CBL-2002") in entries
    assert ("THRESHOLD_CHANGED", "Camera 1, object: 0.70", "CBL-1001") in entries
    for what in ("stripes", "object", "optical measurement"):
        assert ("CHECK_DELETED", f"Camera 1, {what}", "CBL-1001") in entries


def test_choosing_a_camera(app, cameras):  # noqa: F811
    from eol_tester.ui.vision.camera_dialog import open_camera_dialog

    vision_config.save_camera_config("cam1", -1, 1920, 1080)
    vision_config.save_camera_config("cam2", 1, 1000, 300)

    def steps(dialog):
        yield dialog.says("2 camera(s) detected. Camera 0 is shown")
        yield lambda: dialog.view.get_image() is not None
        dialog.button("Save").invoke()

    assert work_through(app, lambda: open_camera_dialog(app, "cam1", "Camera 1", picture=True), steps)
    assert vision_config.load_camera_config("cam1") == (0, 800, 450)


def test_teaching_and_testing_stripes(app, cameras):  # noqa: F811
    from eol_tester.ui.vision.stripe_check import open_stripe_teach, open_stripe_test

    check = stripe_check.for_camera("cam1")

    def teach(dialog):
        yield dialog.lists_parts
        dialog.choose(0, "CBL-2002")
        yield from dialog.capture()
        dialog.view.set_roi(STRIPE_GROUP["area"])
        yield lambda: dialog.view.get_roi() is None  # the stripes are drawn next
        dialog.view.set_roi(STRIPE_GROUP["roi"])
        yield dialog.says("yellow × 3")
        dialog.choose(1, "black")
        dialog.choose(2, "yellow")
        yield dialog.ready("Save")
        dialog.button("Save").invoke()

    assert work_through(app, lambda: open_stripe_teach(app, check), teach) == "CBL-2002"
    assert check.taught_parts() == ["CBL-2002"]

    def test(dialog):
        yield dialog.judges("PASS")
        cameras.pictures[0] = striped_cable((370, 400), seed=51)
        yield dialog.ready("Run Again")
        dialog.button("Run Again").invoke()
        yield dialog.judges("NG")
        dialog.button("Close").invoke()

    work_through(app, lambda: open_stripe_test(app, check, "CBL-2002"), test)


def test_calibrating_teaching_and_testing_the_optical_measurement(app, cameras):  # noqa: F811
    from eol_tester.ui.vision.optical_check import open_optical_scale, open_optical_teach, open_optical_test

    check = optical_check.for_camera("cam2")

    def calibrate(dialog):
        yield from dialog.capture()
        dialog.view.set_points([(20, 20), (220, 20)])
        entry = dialog.all("TEntry")[0]
        entry.delete(0, "end")
        entry.insert(0, "20")
        yield dialog.ready("Save")
        dialog.button("Save").invoke()

    assert work_through(app, lambda: open_optical_scale(app, check), calibrate)
    assert check.load_scale()["mm_per_px"] == pytest.approx(0.1)

    def teach(dialog):
        yield dialog.lists_parts
        dialog.choose(0, "CBL-1001")
        yield from dialog.capture()
        for box in (ROI, CAP_BOX, FOAM_BOX):  # each is asked for after the one before
            dialog.view.set_roi(box)
        for entry, limit in zip(dialog.all("TEntry"), ("a_min", "a_max", "b_min", "b_max")):
            entry.insert(0, str(LIMITS[limit]))
        yield dialog.ready("Save")
        assert dialog.says("Within the limits")()
        dialog.button("Save").invoke()

    assert work_through(app, lambda: open_optical_teach(app, check), teach) == "CBL-1001"

    def test(dialog):
        yield dialog.judges("PASS")
        dialog.button("Close").invoke()

    work_through(app, lambda: open_optical_test(app, check, "CBL-1001"), test)


def test_teaching_and_testing_the_object(app, cameras):  # noqa: F811
    from eol_tester.ui.vision.object_check import open_object_teach, open_object_test, open_threshold_dialog

    check = VisionController("cam2")

    def teach(dialog):
        yield dialog.lists_parts
        dialog.choose(0, "CBL-1001")
        yield lambda: dialog.view.get_image() is not None
        for number in range(3):
            dialog.button("Capture Frame").invoke()
            yield dialog.says(f"{number + 1} captured")
            dialog.view.set_roi(FOAM_BOX)
        yield dialog.ready("Save Dataset")
        dialog.button("Save Dataset").invoke()

    assert work_through(app, lambda: open_object_teach(app, check), teach) == "CBL-1001"

    def lower(dialog):
        yield dialog.says("Match threshold")
        dialog.all("TScale")[0].set(0.6)
        dialog.button("Save").invoke()

    assert work_through(app, lambda: open_threshold_dialog(app, check, "CBL-1001", 0.75), lower)
    assert check.model_info("CBL-1001")["threshold"] == pytest.approx(0.6)

    def test(dialog):
        yield dialog.judges("PASS")
        cameras.pictures[1] = capped_cable(seed=4, foam=False)
        yield dialog.ready("Run Again")
        dialog.button("Run Again").invoke()
        yield dialog.says("The best match scored")
        dialog.button("Close").invoke()

    work_through(app, lambda: open_object_test(app, check, "CBL-1001"), test)
