"""Makes a change of page one step to the eye.

Tk draws a page piece by piece, and replaces the whole window to show or hide its borders. On Windows the
borders of the same window are switched here, behind a picture of the old page. Elsewhere Tk does it all.
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"

WM_SETREDRAW = 0x000B
WHOLE_CONTENT = 2  # PrintWindow: also what the desktop draws, such as the title bar
OPAQUE = 4  # UpdateLayeredWindow
REDRAW_ALL = 0x0001 | 0x0004 | 0x0080  # invalidate, erase, all children
POPUP = 0x80000000
# In front of all, never active, without a button in the taskbar, and drawn from a picture
IN_FRONT = 0x00000008 | 0x08000000 | 0x00000080 | 0x00080000
SHOW_NOT_ACTIVE = 4
STYLE = -16  # GetWindowLong
BORDERS = 0x00C40000  # title bar and frame
NEW_FRAME = 0x0020 | 0x0010 | 0x0004  # SetWindowPos: the borders have changed; not active, not to the front
NEAREST_MONITOR = 2
RESCUE_MS = 500
FRAME_WIDTHS = (32, 92)  # GetSystemMetrics: together what a maximized window has outside of the screen


class _Monitor(ctypes.Structure):
    _fields_ = [("bytes", wintypes.DWORD), ("all", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


if IS_WINDOWS:
    _user32, _gdi32, _dwm = (ctypes.WinDLL(name) for name in ("user32", "gdi32", "dwmapi"))
    _handle, _int, _uint = wintypes.HANDLE, ctypes.c_int, wintypes.UINT
    _point, _size, _rect = (ctypes.POINTER(t) for t in (wintypes.POINT, wintypes.SIZE, wintypes.RECT))
    for _function, _result, *_arguments in (
        (_user32.GetDC, _handle, _handle),
        (_user32.ReleaseDC, _int, _handle, _handle),
        (_user32.GetWindowRect, _int, _handle, _rect),
        (_user32.GetClientRect, _int, _handle, _rect),
        (_user32.ClientToScreen, _int, _handle, _point),
        (_user32.PrintWindow, _int, _handle, _handle, _uint),
        (_user32.SendMessageW, ctypes.c_ssize_t, _handle, _uint, ctypes.c_size_t, ctypes.c_ssize_t),
        (_user32.RedrawWindow, _int, _handle, ctypes.c_void_p, _handle, _uint),
        (_user32.ShowWindow, _int, _handle, _int),
        (_user32.DestroyWindow, _int, _handle),
        (_user32.IsZoomed, _int, _handle),
        (_user32.GetWindowLongW, wintypes.LONG, _handle, _int),
        (_user32.SetWindowLongW, wintypes.LONG, _handle, _int, wintypes.LONG),
        (_user32.SetWindowPos, _int, _handle, _handle, _int, _int, _int, _int, _uint),
        (_user32.MonitorFromWindow, _handle, _handle, wintypes.DWORD),
        (_user32.GetMonitorInfoW, _int, _handle, ctypes.POINTER(_Monitor)),
        (_user32.CreateWindowExW, _handle, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
         _int, _int, _int, _int, _handle, _handle, _handle, ctypes.c_void_p),
        (_user32.UpdateLayeredWindow, _int, _handle, _handle, _point, _size, _handle, _point, wintypes.DWORD,
         ctypes.c_void_p, wintypes.DWORD),
        (_gdi32.CreateCompatibleDC, _handle, _handle),
        (_gdi32.CreateCompatibleBitmap, _handle, _handle, _int, _int),
        (_gdi32.SelectObject, _handle, _handle, _handle),
        (_gdi32.DeleteObject, _int, _handle),
        (_gdi32.DeleteDC, _int, _handle),
    ):  # fmt: skip
        _function.restype, _function.argtypes = _result, _arguments


class Borders:
    """Those of the window. Without them it fills the screen."""

    def __init__(self, app: tk.Tk):
        self._app = app
        self._place = wintypes.RECT()  # of the window with borders

    @property
    def are_shown(self) -> bool:
        if not IS_WINDOWS:
            return not self._app.attributes("-fullscreen")
        return bool(_user32.GetWindowLongW(self._window, STYLE) & BORDERS)

    @property
    def _window(self) -> int:
        return int(self._app.wm_frame(), 16)

    def show(self, are_shown: bool) -> None:
        if are_shown == self.are_shown:
            return
        if not IS_WINDOWS:
            self._app.attributes("-fullscreen", not are_shown)
            return
        window, monitor = self._window, _Monitor(ctypes.sizeof(_Monitor))
        _user32.GetMonitorInfoW(_user32.MonitorFromWindow(window, NEAREST_MONITOR), ctypes.byref(monitor))
        style = _user32.GetWindowLongW(window, STYLE)
        if not are_shown:
            _user32.GetWindowRect(window, ctypes.byref(self._place))
            place, style = monitor.all, style & ~BORDERS
        elif _user32.IsZoomed(window):
            frame = sum(_user32.GetSystemMetrics(width) for width in FRAME_WIDTHS)
            work, style = monitor.work, style | BORDERS
            place = wintypes.RECT(work.left - frame, work.top - frame, work.right + frame, work.bottom + frame)
        else:
            place, style = self._place, style | BORDERS
        _user32.SetWindowLongW(window, STYLE, style)
        width, height = place.right - place.left, place.bottom - place.top
        _user32.SetWindowPos(window, None, place.left, place.top, width, height, NEW_FRAME)


class Curtain:
    """A picture of the old page, in front of the window until the next page is finished."""

    def __init__(self, app: tk.Tk, stage: tk.Misc):
        self._app = app
        self._stage = stage  # what the pages are in
        self._window: int | None = None  # with the picture of the old page
        self._is_frozen = False

    def close(self) -> None:
        """Hold what is in view until the application waits for something: the next event, a login or an answer.

        A page is built without a break. So the first timer that runs means that somebody has to see it.
        """
        if not IS_WINDOWS or not self._app.winfo_viewable():
            return
        if self._window is None:
            self._window = _picture_in_front(int(self._app.wm_frame(), 16))
        if not self._is_frozen:
            self._is_frozen = True
            _user32.SendMessageW(self._stage.winfo_id(), WM_SETREDRAW, 0, 0)
        self._app.after(1, self._open)

    def _open(self) -> None:
        if not self._is_frozen:
            return
        self._app.update_idletasks()  # everything gets its place, which takes longer when it is in view
        self._is_frozen = False
        stage = self._stage.winfo_id()
        _user32.SendMessageW(stage, WM_SETREDRAW, 1, 0)
        _user32.RedrawWindow(stage, None, None, REDRAW_ALL)
        # A click in the meantime may lead to a message, which must not stay behind the picture.
        rescue = self._app.after(RESCUE_MS, self.remove)
        try:
            self._app.update()  # draws the page
            self._app.after_cancel(rescue)
        finally:
            if not self._is_frozen:  # else that page has already led to another one
                self.remove()

    def remove(self) -> None:
        if self._window is not None:
            _dwm.DwmFlush()  # the page behind it is on the screen
            _user32.DestroyWindow(self._window)
            self._window = None


def _picture_in_front(window: int) -> int | None:
    """A picture of the window, exactly in front of it."""
    outer, inner, corner = wintypes.RECT(), wintypes.RECT(), wintypes.POINT()
    _user32.GetWindowRect(window, ctypes.byref(outer))
    _user32.GetClientRect(window, ctypes.byref(inner))
    _user32.ClientToScreen(window, ctypes.byref(corner))
    # The title bar belongs to it, but not the invisible borders on the other sides.
    size = wintypes.SIZE(inner.right, corner.y - outer.top + inner.bottom)
    screen = _user32.GetDC(None)
    memory = _gdi32.CreateCompatibleDC(screen)
    bitmap = _gdi32.CreateCompatibleBitmap(screen, outer.right - outer.left, outer.bottom - outer.top)
    before = _gdi32.SelectObject(memory, bitmap)
    front = None
    try:
        if _user32.PrintWindow(window, memory, WHOLE_CONTENT):
            front = _user32.CreateWindowExW(IN_FRONT, "STATIC", None, POPUP, 0, 0, 0, 0, None, None, None, None)
        if front:
            place, start = wintypes.POINT(corner.x, outer.top), wintypes.POINT(corner.x - outer.left, 0)
            _user32.UpdateLayeredWindow(
                front, screen, ctypes.byref(place), ctypes.byref(size), memory, ctypes.byref(start), 0, None, OPAQUE
            )
            _user32.ShowWindow(front, SHOW_NOT_ACTIVE)
            _dwm.DwmFlush()
    finally:
        _gdi32.SelectObject(memory, before)
        _gdi32.DeleteObject(bitmap)
        _gdi32.DeleteDC(memory)
        _user32.ReleaseDC(None, screen)
    return front
