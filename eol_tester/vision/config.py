"""
vision/config.py
================
Settings both camera checks share: which device each camera is and at what size
(camera_cfg.ini), and the vision settings (vision_config.json). They are kept in
one folder with the taught parts and the pictures, vision_data beside config.ini.

This module needs no OpenCV, so a station without cameras never loads it.
"""
import configparser
import json
import os
from pathlib import Path
from typing import Tuple

from ..config import PROJECT_DIR

FOLDER_NAME = "vision_data"
_folder = PROJECT_DIR / FOLDER_NAME

# The cameras, by the names their settings are saved under, and the setting that
# turns each one's checks on
SOURCES = ("cam1", "cam2")
CHECK_KEYS = {"cam1": "vision_enabled", "cam2": "cam2_enabled"}


def use_folder(folder) -> None:
    """Keep the settings, taught parts and pictures in `folder` from here on."""
    global _folder
    _folder = Path(folder)


def folder() -> str:
    return str(_folder)


def models_root() -> str:
    return os.path.join(folder(), "vision_models")


def _vision_cfg_path() -> str:
    return os.path.join(folder(), "vision_config.json")


def _cam_cfg_path() -> str:
    return os.path.join(folder(), "camera_cfg.ini")


DEFAULT_MATCH_THRESHOLD = 0.75

# The largest frame the application works with, 4K. At 1920x1080 a thin
# wire is only about 12 px thick, so a camera may be set larger, but 4K is
# heavy for the line PC's two-core i3: decoding took a third of the PC at
# the camera's own rate (so larger frames are asked for at 15 fps, see
# camera.py) and judging stripes about 2.5 s a frame (so the stripe check
# allows more time, see stripe_check.time_scale()).
MAX_WIDTH, MAX_HEIGHT = 3840, 2160

# The size a camera starts at, and past which a size is heavy for the line PC
BASE_WIDTH, BASE_HEIGHT = 1920, 1080


def fit_size(width: int, height: int) -> Tuple[int, int]:
    """`width` x `height` shrunk, keeping its shape, to fit within
    MAX_WIDTH x MAX_HEIGHT; as it is when it fits. A size of 0 (the camera's
    own) is left as it is."""
    if width <= 0 or height <= 0:
        return width, height
    scale = min(1.0, MAX_WIDTH / width, MAX_HEIGHT / height)
    return max(1, int(round(width * scale))), max(1, int(round(height * scale)))


def _default_config() -> dict:
    return {
        "vision_enabled": False,
        "camera_source": "cam1",
        "match_threshold": DEFAULT_MATCH_THRESHOLD,
        "part_mapping": {},
    }


def load_vision_config() -> dict:
    cfg = _default_config()
    if os.path.exists(_vision_cfg_path()):
        try:
            with open(_vision_cfg_path(), "r") as f:
                cfg.update(json.load(f))
        except (OSError, ValueError):
            pass
    # In files from before each camera had its own switch, one switched both
    cfg.setdefault(CHECK_KEYS["cam2"], cfg[CHECK_KEYS["cam1"]])
    return cfg


def save_vision_config(cfg: dict):
    os.makedirs(folder(), exist_ok=True)
    with open(_vision_cfg_path(), "w") as f:
        json.dump(cfg, f, indent=4)
        f.write("\n")


def camera_on(source: str) -> bool:
    """Whether a camera checks the cables."""
    return bool(load_vision_config()[CHECK_KEYS[source]])


def cameras_on() -> list:
    return [source for source in SOURCES if camera_on(source)]


def load_camera_config(source: str) -> Tuple[int, int, int]:
    """(index, width, height) saved for a camera source such as "cam1".

    An index of -1 means no device has been chosen for that source yet. A
    size saved larger than MAX_WIDTH x MAX_HEIGHT comes back fitted within it;
    with none saved, it is BASE_WIDTH x BASE_HEIGHT, 1920x1080.
    """
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    width, height = fit_size(cfg.getint("CAMERA", f"{source}_width", fallback=BASE_WIDTH),
                             cfg.getint("CAMERA", f"{source}_height", fallback=BASE_HEIGHT))
    return cfg.getint("CAMERA", f"{source}_index", fallback=-1), width, height


def save_camera_config(source: str, index: int, width: int, height: int):
    """Store the device and resolution for one camera source.

    Other sources already in the file are kept as they are.
    """
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    if not cfg.has_section("CAMERA"):
        cfg.add_section("CAMERA")
    width, height = fit_size(int(width), int(height))
    cfg.set("CAMERA", f"{source}_index", str(int(index)))
    cfg.set("CAMERA", f"{source}_width", str(int(width)))
    cfg.set("CAMERA", f"{source}_height", str(int(height)))
    os.makedirs(folder(), exist_ok=True)
    with open(_cam_cfg_path(), "w") as f:
        cfg.write(f)


# ── Picture controls ────────────────────────────────────────────────────────
# The camera's own saturation, sharpness, exposure, white balance and focus,
# set on the device each time it is opened, and the frames averaged against
# noise (see camera.CameraStream._smooth). Both cameras have them: either can check stripes,
# which are judged by colour, and a camera left on auto washes pale stripes
# out and shifts their tint from one part to the next.

TUNED_SOURCES = ("cam1", "cam2")
PICTURE_CONTROLS = ("saturation", "sharpness", "exposure", "white_balance", "focus",
                    "noise_reduction")
_AUTO = "auto"


def load_picture_controls(source: str) -> dict:
    """The picture controls saved for a camera source, {} if none are.

    Each of PICTURE_CONTROLS is a number for the camera, or None: exposure,
    white balance and focus left to the camera's auto, saturation and
    sharpness as the camera has them, noise_reduction off.
    """
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    controls = {}
    for name in PICTURE_CONTROLS:
        value = cfg.get("CAMERA", f"{source}_{name}", fallback=None)
        if value is None:
            continue
        try:
            controls[name] = None if value == _AUTO else float(value)
        except ValueError:
            controls[name] = None
    return controls


def save_picture_controls(source: str, controls: dict):
    """Store a camera source's picture controls, as load_picture_controls() gives them."""
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    if not cfg.has_section("CAMERA"):
        cfg.add_section("CAMERA")
    for name in PICTURE_CONTROLS:
        value = controls.get(name)
        cfg.set("CAMERA", f"{source}_{name}", _AUTO if value is None else "%g" % value)
    os.makedirs(folder(), exist_ok=True)
    with open(_cam_cfg_path(), "w") as f:
        cfg.write(f)


def picture_controls_for(index: int) -> dict:
    """The picture controls for the device at `index`, {} if it is no tuned camera."""
    for source in TUNED_SOURCES:
        if load_camera_config(source)[0] == index:
            return load_picture_controls(source)
    return {}


# ── Sizes each device gives ─────────────────────────────────────────────────
# Finding them means opening the device, which the camera set up can't be
# while its preview runs, so a scan's are kept for the Configure window.

def save_device_sizes(index: int, sizes):
    """Keep the frame sizes [(w, h)] a scan found device `index` gives."""
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    if not cfg.has_section("SIZES"):
        cfg.add_section("SIZES")
    cfg.set("SIZES", f"camera_{int(index)}", ",".join("%dx%d" % tuple(s) for s in sizes))
    os.makedirs(folder(), exist_ok=True)
    with open(_cam_cfg_path(), "w") as f:
        cfg.write(f)


def load_device_sizes(index: int) -> list:
    """The frame sizes [(w, h)] last found for device `index`, [] if none."""
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    sizes = []
    for part in cfg.get("SIZES", f"camera_{int(index)}", fallback="").split(","):
        try:
            w, h = (int(v) for v in part.split("x"))
        except ValueError:
            continue
        sizes.append(fit_size(w, h))
    return sorted(set(sizes), key=lambda s: s[0] * s[1])


# ── Zoomed picture ──────────────────────────────────────────────────────────
# Zoomed in on a picture to draw ROIs, each camera pixel shows as a square
# unless smoothed. Only the picture on screen changes: the checks read the
# frame as the camera gave it.

def load_view_smooth() -> bool:
    """Whether zoomed pictures are drawn smoothed; True unless turned off."""
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    return cfg.getboolean("VIEW", "smooth", fallback=True)


def save_view_smooth(smooth: bool):
    cfg = configparser.ConfigParser()
    if os.path.exists(_cam_cfg_path()):
        cfg.read(_cam_cfg_path())
    if not cfg.has_section("VIEW"):
        cfg.add_section("VIEW")
    cfg.set("VIEW", "smooth", "yes" if smooth else "no")
    os.makedirs(folder(), exist_ok=True)
    with open(_cam_cfg_path(), "w") as f:
        cfg.write(f)
