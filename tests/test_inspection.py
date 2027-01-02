"""The checks of a cable, from the camera's pictures to the verdicts. The cameras are drawn."""

import time

import cv2
import numpy as np
import pytest

from eol_tester.vision import camera, config
from eol_tester.vision.config import save_camera_config
from eol_tester.vision.inspection import Inspector, taught_checks
from eol_tester.vision.optical import optical_check
from eol_tester.vision.part_inspection.vision_controller import VisionController

from . import fake_camera
from .fake_camera import bench, striped_cable, teach_stripes
from .test_optical_check import CAP_BOX, FOAM_BOX, LIMITS, ROI
from .test_optical_check import scene as capped_cable

PART = "CBL-1001"


@pytest.fixture
def cameras(monkeypatch):
    cameras = fake_camera.install(monkeypatch)
    save_camera_config("cam1", 0, 1280, 720)
    save_camera_config("cam2", 1, 1280, 720)
    cameras.pictures = {0: striped_cable(seed=50), 1: capped_cable(seed=3)}
    yield cameras
    assert not camera._STREAMS, "every camera is let go"


@pytest.fixture
def inspector(cameras):
    """Camera 1 checks the stripes, camera 2 the cap and that the foam is there."""
    teach_stripes("cam1", PART)
    optical = optical_check.for_camera("cam2")
    good = capped_cable()
    optical.save_scale(good, [(20, 20), (220, 20)], 20.0)
    _, result = optical.teach(PART, [good], ROI, CAP_BOX, "left", LIMITS, FOAM_BOX)
    assert result.ok, result.error
    VisionController("cam2").build_and_save_model(PART, [good], FOAM_BOX, 0.7)
    inspector = Inspector(PART, ["cam1", "cam2"])
    inspector.open()
    yield inspector
    inspector.close()


def check(inspector):
    return inspector.judge(inspector.take())


def test_only_taught_checks_are_run(inspector):
    assert inspector.checks == {"cam1": ["STRIPES"], "cam2": ["OBJECT", "OPTICAL"]}
    assert taught_checks("cam1", "CBL-9999") == []


def test_a_good_cable(inspector, vision_folder):
    first, second = check(inspector)
    assert (first.camera, first.verdict, first.ok) == ("CAM1", "PASS", True)
    assert (second.camera, second.verdict) == ("CAM2", "PASS")
    assert [reading.check for reading in second.readings] == ["OBJECT", "OPTICAL"]
    assert second.readings[1].text.startswith("A 4") and "B 1" in second.readings[1].text

    assert (vision_folder / first.picture_file).is_file()
    stored = inspector.stored_picture(first)
    picture = cv2.imdecode(np.frombuffer(stored, np.uint8), cv2.IMREAD_COLOR)
    assert picture.shape == (450, 800, 3)


def test_one_picture_is_taken_even_when_the_machine_moves(inspector, cameras, monkeypatch):
    """The stripes used to need five pictures in which the cable lies still."""
    moving = iter(range(0, 10_000, 7))
    monkeypatch.setattr(
        fake_camera._Capture, "read",
        lambda self: (time.sleep(0.003), (True, np.roll(cameras.pictures[self._index], next(moving) % 90, axis=1)))[1],
    )  # fmt: skip
    pictures = inspector.take()
    assert [len(taken) for taken in pictures.values()] == [1, 1]
    first, _ = inspector.judge(pictures)
    assert (first.verdict, first.readings[0].text) == ("PASS", "yellow x3")


def test_the_picture_is_newer_than_the_start(inspector, cameras):
    assert check(inspector)[0].verdict == "PASS"
    cameras.pictures[0] = striped_cable((370, 400), seed=51)
    time.sleep(0.05)  # the picture that was being read
    assert check(inspector)[0].verdict == "NG"


def test_the_picture_of_a_bad_cable_is_kept_to_look_into(inspector, cameras, vision_folder):
    cameras.pictures[0] = bench(seed=52)
    check(inspector)
    assert list(vision_folder.glob("vision_captures/*/*_cam1*raw.png"))
    cameras.pictures[0] = striped_cable((370, 400), seed=51)
    check(inspector)
    assert (vision_folder / "logs" / "stripe_read_failed" / "ng_cam1.png").is_file()


def test_a_missing_stripe_and_no_foam(inspector, cameras):
    cameras.pictures[0] = striped_cable((370, 400), seed=51)
    cameras.pictures[1] = capped_cable(seed=4, foam=False)
    first, second = check(inspector)
    assert (first.verdict, first.no_cable) == ("NG", False)
    assert first.readings[0].problem
    assert not second.ok
    assert second.readings[0].verdict == "NG", "the object check looks for the foam"


def test_an_empty_fixture_is_no_cable(inspector, cameras):
    cameras.pictures[0] = bench(seed=52)
    first, _ = check(inspector)
    assert (first.verdict, first.no_cable) == ("ERROR", True)


def test_a_camera_without_a_picture_is_an_error(inspector, cameras):
    del cameras.pictures[0]
    first, second = check(inspector)
    assert (first.verdict, first.readings[0].text) == ("ERROR", "no picture from the camera")
    assert first.picture is None and inspector.stored_picture(first) is None
    assert second.verdict == "PASS", "the other camera is not held up"


def test_a_camera_that_was_unplugged_is_opened_again(inspector, cameras):
    picture = cameras.pictures.pop(0)
    assert check(inspector)[0].verdict == "ERROR"
    cameras.pictures[0] = picture
    assert check(inspector)[0].verdict == "PASS"
    assert cameras.opened.count(0) == 2


def test_a_check_that_breaks_down_is_not_a_pass(inspector, monkeypatch):
    monkeypatch.setattr(optical_check.OpticalCheck, "inspect", lambda *_, **__: 1 / 0)
    _, second = check(inspector)
    assert (second.verdict, second.readings[1].text) == ("ERROR", "division by zero")


def test_each_camera_has_its_own_switch(vision_folder):
    def switch(**settings):
        config.save_vision_config({**config.load_vision_config(), **settings})
        return config.cameras_on()

    assert config.cameras_on() == []
    assert switch(vision_enabled=True) == ["cam1"]
    assert switch(vision_enabled=False, cam2_enabled=True) == ["cam2"]
    # a file from before camera 2 had a switch
    (vision_folder / "vision_config.json").write_text('{"vision_enabled": true}')
    assert config.cameras_on() == ["cam1", "cam2"]
