"""The picture on the main menu: the one chosen in App Settings, or else the original."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from ..config import Config
from .app import ASSETS

FILE_NAME = "home_picture.jpg"  # beside config.ini, and not in Git: every station has its own
LARGEST = 1920, 1200
SMALLEST = 100


def _file(config: Config) -> Path:
    return config.path.parent / FILE_NAME


def version(config: Config) -> int:
    """Another number each time another picture is chosen. 0 for the original."""
    try:
        return _file(config).stat().st_mtime_ns
    except OSError:
        return 0


def load(config: Config) -> Image.Image:
    try:
        return _opened(_file(config))
    except (OSError, ValueError):  # none was chosen, or its file is damaged
        return _opened(ASSETS / "welcome.jpg")


def choose(config: Config, source: Path) -> None:
    """Keep a copy of this picture, so that the file itself can be moved or deleted.

    Raises ValueError if it is not a picture, and OSError if the copy cannot be written.
    """
    try:
        picture = _opened(source)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError(f"{source.name} cannot be read as a picture.") from error
    if min(picture.size) < SMALLEST:
        raise ValueError(f"{source.name} is too small: it needs at least {SMALLEST} x {SMALLEST} pixels.")
    picture.thumbnail(LARGEST)
    file = _file(config)
    temporary = file.with_suffix(".tmp")
    try:
        picture.save(temporary, "JPEG", quality=92, subsampling=0)
        temporary.replace(file)
    finally:
        temporary.unlink(missing_ok=True)


def use_original(config: Config) -> None:
    _file(config).unlink(missing_ok=True)


def _opened(path: Path) -> Image.Image:
    """The way up it was taken, and on white where it is transparent."""
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        if not image.has_transparency_data:
            return image.convert("RGB")
        image = image.convert("RGBA")
    white = Image.new("RGBA", image.size, "#ffffff")
    return Image.alpha_composite(white, image).convert("RGB")
