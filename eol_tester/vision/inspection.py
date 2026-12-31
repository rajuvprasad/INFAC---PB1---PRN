"""Runs the camera checks taught for a part, one cable at a time, for the test engine."""

from __future__ import annotations

import threading
from typing import Any

import cv2
import numpy as np

from ..domain import CameraResult, CheckReading
from . import camera, captures
from .config import load_camera_config
from .optical import optical_check
from .part_inspection.vision_controller import VisionController
from .stripes import stripe_check

STRIPES, OBJECT, OPTICAL = "STRIPES", "OBJECT", "OPTICAL"
PICTURES = 3  # frames taken of a cable; the stripe check needs more

# A stripe group's cable region and stripes, by the group's verdict (BGR)
_REGION_INK = {"OK": (0, 160, 0), "NG": (0, 0, 255), "ERROR": (0, 165, 255)}


def taught_checks(source: str, part_number: str) -> list[tuple[str, Any]]:
    """The checks a camera runs on a part: those that were taught for it there."""
    checks = [
        (STRIPES, stripe_check.for_camera(source)),
        (OBJECT, VisionController(source)),
        (OPTICAL, optical_check.for_camera(source)),
    ]
    return [(name, check) for name, check in checks if check.has_model(part_number)]


class Inspector:
    """The cameras that check one part. They stay open while the part is tested."""

    def __init__(self, part_number: str, sources: list[str]):
        self.sources = list(sources)
        self._part = part_number
        self._checks = {source: taught_checks(source, part_number) for source in sources}
        self._streams: dict[str, camera.CameraStream] = {}
        self._streams_lock = threading.Lock()
        self._judging = threading.Lock()

    @property
    def checks(self) -> dict[str, list[str]]:
        """Camera -> the names of the checks it runs on this part."""
        return {source: [name for name, _ in checks] for source, checks in self._checks.items()}

    # ----- cameras -----

    def open(self) -> None:
        """Start the cameras. A camera needs about a second before its picture settles, so
        they are not opened again for every cable."""
        with self._streams_lock:
            for source in self.sources:
                self._streams[source] = camera.acquire(*load_camera_config(source))
        threading.Thread(target=captures.remove_old, name="old-pictures", daemon=True).start()

    def close(self) -> None:
        with self._streams_lock:
            streams, self._streams = self._streams, {}
        for stream in streams.values():
            if stream is not None:
                stream.release()

    def stream(self, source: str) -> camera.CameraStream | None:
        """The live picture of a camera, for the screen."""
        return self._streams.get(source)

    def _reopen_if_lost(self, source: str) -> None:
        """A camera that was unplugged is tried again with the next cable."""
        with self._streams_lock:
            stream = self._streams.get(source)
            if stream is not None and not stream.is_alive():
                stream.release()
                self._streams[source] = camera.acquire(*load_camera_config(source))

    # ----- one cable -----

    def take(self) -> dict[str, list[np.ndarray]]:
        """Pictures from every camera at once, taken when nothing in them moves any more.

        A camera that gives no picture has an empty list.
        """
        pictures: dict[str, list[np.ndarray]] = {source: [] for source in self.sources}

        def take_one(source: str) -> None:
            count = PICTURES
            if any(name == STRIPES for name, _ in self._checks[source]):
                # A second set to go by when the frames of the first disagree
                count = 2 * stripe_check.FRAMES_REQUIRED
            try:
                self._reopen_if_lost(source)
                pictures[source], _ = camera.take_still(*load_camera_config(source), count)
            except Exception as error:
                print(f"[{source.upper()}] could not take pictures: {error}")

        takers = [threading.Thread(target=take_one, args=(source,), daemon=True) for source in self.sources]
        for taker in takers:
            taker.start()
        for taker in takers:
            taker.join()
        return pictures

    def judge(self, pictures: dict[str, list[np.ndarray]]) -> list[CameraResult]:
        """Run every check on the pictures. A check that breaks down is an ERROR, not a pass."""
        with self._judging:
            return [self._judge_camera(source, pictures[source]) for source in self.sources]

    def _judge_camera(self, source: str, frames: list[np.ndarray]) -> CameraResult:
        name = source.upper()
        checks = self._checks[source]
        if not frames:
            if not checks:
                return CameraResult(name)
            text = "no picture from the camera"
            return CameraResult(name, "ERROR", tuple(CheckReading(n, "ERROR", text) for n, _ in checks))

        readings, judged, seen, no_cable = [], [], [], False
        for check_name, check in checks:
            try:
                result = check.inspect(self._part, frames=frames)
            except Exception as error:
                readings.append(CheckReading(check_name, "ERROR", str(error) or type(error).__name__))
                continue
            verdict = "PASS" if result.ok else "NG" if result.judgement == "NG" else "ERROR"
            readings.append(CheckReading(check_name, verdict, _reading(check_name, result, verdict),
                                         "" if verdict == "PASS" else result.error or ""))
            no_cable = no_cable or bool(getattr(result, "no_cable", False))
            if getattr(result, "seen", ""):
                seen.append(result.seen)
            if result.frame is not None:
                judged.append((check_name, result, verdict))

        verdict = _combined([reading.verdict for reading in readings], no_cable)
        try:
            picture = _drawn(judged) if judged else frames[-1]
        except Exception as error:  # a drawing problem must not cost the verdict
            print(f"[{name}] could not draw on the picture: {error}")
            picture = frames[-1]
        saved = captures.save(picture, name, self._part, verdict, " + ".join(seen))
        return CameraResult(name, verdict, tuple(readings), no_cable, picture, saved)

    def stored_picture(self, result: CameraResult) -> bytes | None:
        """The picture of a cable, compressed for the database; None if there is none."""
        jpeg = captures.read_bytes(result.picture_file)
        return None if jpeg is None else captures.compressed(jpeg)


def _combined(verdicts: list[str], no_cable: bool) -> str:
    """NG when a check found a wrong part, ERROR when one could not judge it. With no cable
    in the fixture it is ERROR whatever else was found: there is no part to judge."""
    if not verdicts:
        return ""
    if no_cable:
        return "ERROR"
    for verdict in ("NG", "ERROR"):
        if verdict in verdicts:
            return verdict
    return "PASS"


def _reading(name: str, result: Any, verdict: str) -> str:
    """What a check measured or saw, short enough for one line under the live picture."""
    if name == OPTICAL and result.a_mm is not None and result.b_mm is not None:
        lengths = [(f"A {result.a_mm:.2f}", result.a_ok), (f"B {result.b_mm:.2f}", result.b_ok)]
        if result.colour_ok is False:
            wrong = [text for text, ok in lengths if not ok]
            return "  ".join([f"{result.colour.upper()} CAP", *wrong])
        return "  ".join(text for text, _ in lengths)
    if name == OBJECT and verdict != "ERROR":
        return f"{result.match_score:.0%}"
    return getattr(result, "seen", "") or result.error or ""


def _drawn(judged: list[tuple[str, Any, str]]) -> np.ndarray:
    """One picture for the camera, with what every check found drawn on it.

    The object check's own picture has its light evened out for matching, so it is only
    the one drawn on when no other check ran.
    """
    judged = sorted(judged, key=lambda item: item[0] == OBJECT)
    picture = judged[0][1].frame
    for name, result, verdict in judged:
        if name == STRIPES:
            picture = with_stripe_regions(result, picture)
        elif name == OPTICAL:
            picture = result.draw(picture)
        elif result.match_box:
            x, y, w, h = result.match_box
            box = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], np.float32)
            picture = captures.outlined(picture, [box], verdict)
    return picture


def with_stripe_regions(result: Any, picture: np.ndarray) -> np.ndarray:
    """A copy of the picture with each stripe group outlined in its own verdict's colour, so
    it shows which group failed."""
    picture = picture.copy()
    thick = max(2, picture.shape[1] // 320)
    scale = max(0.5, picture.shape[1] / 1280)
    for number, group in enumerate(result.groups, start=1):
        ink = _REGION_INK[group.judgement]
        for shape in group.stripe_boxes:
            cv2.polylines(picture, [np.round(shape).astype(np.int32)], True, ink, thick)
        if group.region:
            x, y, w, h = group.region
            cv2.rectangle(picture, (x, y), (x + w, y + h), ink, thick)
            label = f"GROUP {number}" if len(result.groups) > 1 else "CABLE ROI"
            cv2.putText(picture, label, (x + 4, max(y - 8, 18)), cv2.FONT_HERSHEY_SIMPLEX, scale, ink, thick)
    return picture
