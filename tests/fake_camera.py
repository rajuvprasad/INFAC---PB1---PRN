"""Cameras that show drawn pictures. With them in place no real camera can be opened."""

import time

import cv2
import numpy as np

from .cable_scenes import COLOURS_BGR


class FakeCameras:
    """Camera number -> the picture it shows now. A number that is not there has no camera."""

    def __init__(self):
        self.pictures = {}
        self.opened = []  # the camera number, each time one is opened

    def capture(self, index, api=None):
        return _Capture(self, index)


class _Capture:
    def __init__(self, cameras, index):
        self._cameras, self._index = cameras, index
        self._controls = {}
        if self.isOpened():
            cameras.opened.append(index)

    def isOpened(self):
        return self._index in self._cameras.pictures

    def read(self):
        time.sleep(0.003)
        picture = self._cameras.pictures.get(self._index)
        return (False, None) if picture is None else (True, picture.copy())

    def set(self, prop, value):
        self._controls[prop] = value
        return True

    def get(self, prop):
        return self._controls.get(prop, 0.0)

    def getBackendName(self):
        return "DSHOW"

    def release(self):
        pass


def install(monkeypatch) -> FakeCameras:
    cameras = FakeCameras()
    monkeypatch.setattr(cv2, "VideoCapture", cameras.capture)
    return cameras


# ----- a cable with three yellow stripes, taught and shown -----


def striped_cable(centres=(370, 400, 430), colour="yellow", seed=0):
    image = np.full((450, 800, 3), 132, np.uint8)
    cable = image[213:237]
    cable[:] = COLOURS_BGR["black"]
    for x in centres:
        cable[:, x - 4 : x + 4] = COLOURS_BGR[colour]
    noise = np.random.default_rng(seed).integers(-2, 3, image.shape, dtype=np.int16)
    return np.clip(image + noise, 0, 255).astype(np.uint8)


def bench(seed=0):
    """The same place without a cable."""
    noise = np.random.default_rng(seed).integers(-2, 3, (450, 800, 3), dtype=np.int16)
    return np.clip(132 + noise, 0, 255).astype(np.uint8)


STRIPE_GROUP = {
    "area": {"x": 20, "y": 165, "width": 760, "height": 120},
    "roi": {"x": 322, "y": 205, "width": 156, "height": 40},
    "body": "black", "colour": "yellow", "count": 3,
}  # fmt: skip


def teach_stripes(source, part_number):
    from eol_tester.vision.stripes import stripe_check

    frames = [striped_cable(seed=n) for n in range(5)]
    stripe_check.for_camera(source).teach(part_number, frames, [STRIPE_GROUP])
