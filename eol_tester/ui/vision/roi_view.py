"""A picture on which a box or two points can be drawn, moved and zoomed in on."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import cv2
import numpy as np
from PIL import Image

from ...vision.config import load_view_smooth, save_view_smooth
from ...vision.enhance import enhance
from ..widgets import frame_photo
from . import style as ui
from .widgets import FONT, LINE, MONO, OK_GREEN, PANEL, TXT, TXT_FAINT, VIEW_BG


def smooth_check(parent, view):
    """A "Smooth" box for a zoom bar: zoomed in, `view` draws the picture
    smoothed rather than each camera pixel as a square."""
    var = tk.BooleanVar(value=RoiView.smooth())
    box = ttk.Checkbutton(parent, text="Smooth", variable=var, style="Page.TCheckbutton",
                          command=lambda: view.set_smooth(var.get()))
    box.variable = var      # Tk forgets a variable nobody refers to
    return box


class RoiView(tk.Canvas):
    """Image view with a draggable, resizable region-of-interest marker.

    The marker lives as canvas items on top of the image instead of being burnt
    into the pixel buffer, so it stays sharp at any display scale and can be
    nudged or resized after it is drawn.

    Interaction:
      drag on empty space  -> draw a new box
      drag inside the box  -> move it
      drag a handle        -> resize from that edge or corner
      Delete / Escape      -> clear

    With a locked size (see lock_size) the handles disappear and a click drops a
    box of that exact size where you point, so a box drawn on one image can be
    repositioned onto the part in the next without changing what it crops.

    With `enhanced`, the picture is shown with its light evened out, as the
    vision checks see it when teaching; get_image() still returns it as given.
    """

    HANDLE = 4          # handle half-size, screen px
    GRAB = 7            # grab tolerance around an edge, screen px
    MIN_ROI = 10        # smallest useful template, image px

    _CURSORS = {
        "nw": "size_nw_se", "se": "size_nw_se",
        "ne": "size_ne_sw", "sw": "size_ne_sw",
        "n": "sb_v_double_arrow", "s": "sb_v_double_arrow",
        "w": "sb_h_double_arrow", "e": "sb_h_double_arrow",
        "move": "fleur",
    }

    MAX_ZOOM = 16.0
    ZOOM_STEP = 1.25

    # Zoomed in, the picture smoothed rather than each camera pixel drawn as
    # a square (see smooth_check()); one setting for every view, kept
    _smooth = None

    @classmethod
    def smooth(cls) -> bool:
        if cls._smooth is None:
            cls._smooth = load_view_smooth()
        return cls._smooth

    def set_smooth(self, smooth: bool):
        RoiView._smooth = bool(smooth)
        try:
            save_view_smooth(RoiView._smooth)
        except OSError:
            pass
        self._redraw()

    def __init__(self, parent, on_change=None, editable=True, zoomable=False,
                 on_zoom=None, enhanced=False, **kw):
        super().__init__(parent, bg=VIEW_BG, highlightthickness=0,
                         bd=0, cursor="crosshair", **kw)
        self._on_change = on_change
        self._editable = editable
        self._image = None          # BGR ndarray
        self._shown = None          # _image enhanced whole, made when zoomed in
        self._pic = None            # _shown scaled for the view (see _draw_picture)
        self._enhanced = enhanced
        self._roi = None            # {"x","y","width","height"} in image coords
        self._view = None           # (scale, ox, oy, dw, dh)
        self._photo = None
        self._drag = None
        self._placeholder = "No image"
        self._hint = None
        self._accent = OK_GREEN
        self._locked_size = None    # (w, h) in image px, or None for free drawing
        # Shapes drawn over the image, as point lists in image coordinates
        self._outlines = []
        self._outline_color = ui.ACCENT_FILL
        # Labelled boxes that are shown but not edited: (roi, colour, label)
        self._frames = []
        # Zoom: 1 fits the whole image. `_centre` is the image point shown at
        # the middle of the view, or None for the middle of the image.
        self._zoomable = zoomable
        self._on_zoom = on_zoom
        self._zoom = 1.0
        self._centre = None
        self._pan = None
        # Two-point mode (set_points_mode): up to two points in image
        # coordinates are clicked and dragged instead of a box
        self._points_mode = False
        self._points = []
        self._on_points = None
        self._point_last = None         # the point the arrow keys move

        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Motion>", self._on_hover)
        self.bind("<Leave>", lambda e: self.config(cursor="crosshair"))
        self.bind("<Delete>", self.clear_roi)
        self.bind("<Escape>", self.clear_roi)
        for name, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            self.bind("<%s>" % name, lambda e, x=dx, y=dy: self._nudge(x, y))
            self.bind("<Shift-%s>" % name, lambda e, x=dx, y=dy: self._nudge(x / 10.0, y / 10.0))
        if zoomable:
            # Wheel zooms; the right or middle button drags the picture, so
            # the left button stays free for drawing the box
            self.bind("<MouseWheel>", self._on_wheel)
            for button in (2, 3):
                self.bind("<ButtonPress-%d>" % button, self._on_pan_start)
                self.bind("<B%d-Motion>" % button, self._on_pan)
                self.bind("<ButtonRelease-%d>" % button, self._on_pan_end)

    # -- public API ---------------------------------------------------------

    def set_image(self, img, keep_roi=True):
        prev_shape = None if self._image is None else self._image.shape[:2]
        self._image = img
        # Enhancing a 4K frame takes about 150 ms, so it is done to what is
        # drawn (see _draw_picture), and to the whole frame only when zoomed in
        self._shown = None
        self._pic = None
        if img is not None:
            if not keep_roi:
                self._roi = None
            elif prev_shape and prev_shape != img.shape[:2]:
                self._roi = None        # a box means nothing at a new resolution
            if prev_shape != img.shape[:2]:
                # The same zoom on a frame of the same size, so a live view
                # stays where it was zoomed to
                self._set_zoom(1.0, None)
        self._redraw()

    # -- zoom ---------------------------------------------------------------

    def get_zoom(self):
        return self._zoom

    def zoom_by(self, factor):
        """Zoom about the middle of the view."""
        if self._view is None:
            return
        self._zoom_at(factor, self.winfo_width() / 2, self.winfo_height() / 2)

    def zoom_fit(self):
        self._set_zoom(1.0, None)
        self._redraw()

    def _set_zoom(self, zoom, centre):
        zoom = min(max(zoom, 1.0), self.MAX_ZOOM)
        changed = abs(zoom - self._zoom) > 1e-6
        self._zoom = zoom
        self._centre = centre if zoom > 1.0 else None
        if changed and self._on_zoom:
            self._on_zoom(zoom)

    def _zoom_at(self, factor, sx, sy):
        """Zoom by `factor`, keeping the image point under (sx, sy) in place."""
        s, ox, oy, _, _ = self._view
        ix, iy = (sx - ox) / s, (sy - oy) / s
        new = min(max(self._zoom * factor, 1.0), self.MAX_ZOOM)
        s2 = s * new / self._zoom
        # Put the centre where it keeps (ix, iy) under the pointer
        cx = (self.winfo_width() / 2 - (sx - ix * s2)) / s2
        cy = (self.winfo_height() / 2 - (sy - iy * s2)) / s2
        self._set_zoom(new, (cx, cy))
        self._redraw()

    def _on_wheel(self, event):
        if self._view is not None and self._drag is None:
            self._zoom_at(self.ZOOM_STEP if event.delta > 0 else 1 / self.ZOOM_STEP,
                          event.x, event.y)
        return "break"      # the page's scroll area must not scroll as well

    def _on_pan_start(self, event):
        if self._view is None or self._zoom <= 1.0:
            return
        s, ox, oy, _, _ = self._view
        self._pan = (event.x, event.y, ((self.winfo_width() / 2 - ox) / s,
                                        (self.winfo_height() / 2 - oy) / s))
        self.config(cursor="fleur")

    def _on_pan(self, event):
        if self._pan is None or self._view is None:
            return
        x0, y0, (cx, cy) = self._pan
        s = self._view[0]
        self._centre = (cx - (event.x - x0) / s, cy - (event.y - y0) / s)
        self._redraw()

    def _on_pan_end(self, event):
        self._pan = None
        self.config(cursor="crosshair" if self._editable else "arrow")

    def get_image(self):
        return self._image

    def set_placeholder(self, text):
        self._placeholder = text
        if self._image is None:
            self._redraw()

    def set_hint(self, text):
        """Caption drawn along the bottom of the view."""
        self._hint = text
        self._redraw()

    def set_editable(self, editable):
        self._editable = editable
        self.config(cursor="crosshair" if editable else "arrow")
        self._redraw()

    def set_accent(self, color):
        self._accent = color
        self._redraw()

    def set_outlines(self, outlines, color=None):
        """Draw these shapes over the image, as lines that stay thin at any zoom."""
        self._outlines = [list(map(tuple, o)) for o in (outlines or [])]
        if color:
            self._outline_color = color
        self._redraw()

    def set_frames(self, frames):
        """Draw these boxes over the image, dashed and labelled, without
        making them editable. `frames` lists (roi, colour, label)."""
        self._frames = [(dict(r), c, t) for r, c, t in (frames or []) if r]
        self._redraw()

    def set_points_mode(self, on, on_points=None):
        """Click two points instead of drawing a box. `on_points(points,
        final)` hears of each change, with the points as (x, y) in image
        coordinates."""
        self._points_mode = bool(on)
        self._on_points = on_points
        self._drag = None
        self._redraw()

    def get_points(self):
        return [tuple(p) for p in self._points]

    def set_points(self, points, notify=True):
        self._points = [tuple(map(float, p)) for p in (points or [])][:2]
        self._point_last = None
        self._redraw()
        if notify and self._on_points:
            self._on_points(self.get_points(), True)

    def _to_image_f(self, sx, sy):
        """_to_image, to a tenth of a pixel: a point is placed zoomed in."""
        s, ox, oy, _, _ = self._view
        ih, iw = self._image.shape[:2]
        return (round(min(max((sx - ox) / s, 0), iw - 1), 1),
                round(min(max((sy - oy) / s, 0), ih - 1), 1))

    def _point_at(self, sx, sy):
        """Index of the point under (sx, sy) on screen, or None."""
        for i, (px, py) in enumerate(self._points):
            qx, qy = self._to_screen(px, py)
            if abs(sx - qx) <= self.GRAB + 3 and abs(sy - qy) <= self.GRAB + 3:
                return i
        return None

    def _nudge(self, dx, dy):
        """Move the point clicked last by (dx, dy) image pixels."""
        i = self._point_last
        if not (self._points_mode and self._editable) or self._image is None \
                or i is None or i >= len(self._points):
            return
        ih, iw = self._image.shape[:2]
        x, y = self._points[i]
        self._points[i] = (round(min(max(x + dx, 0), iw - 1), 1),
                           round(min(max(y + dy, 0), ih - 1), 1))
        self._redraw()
        if self._on_points:
            self._on_points(self.get_points(), True)

    def _draw_points(self):
        pts = [self._to_screen(*p) for p in self._points]
        if len(pts) == 2:
            self.create_line(*pts[0], *pts[1], fill=self._accent, width=2, dash=(6, 3))
            (ax, ay), (bx, by) = self._points
            length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            mx, my = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
            tid = self.create_text(mx, my - 14, text="%.1f px" % length,
                                   fill=ui.readable_on(self._accent), font=(MONO, 11, "bold"))
            bx0, by0, bx1, by1 = self.bbox(tid)
            rid = self.create_rectangle(bx0 - 4, by0 - 2, bx1 + 4, by1 + 2,
                                        fill=self._accent, outline="")
            self.tag_raise(tid, rid)
        arm = 14
        for n, (x, y) in enumerate(pts, start=1):
            # A cross with a gap at its centre, so the point itself stays visible
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.create_line(x + 3 * dx, y + 3 * dy, x + arm * dx, y + arm * dy,
                                 fill=self._accent, width=2)
            self.create_oval(x - 1, y - 1, x + 1, y + 1, outline=self._accent)
            tid = self.create_text(x + 9, y + 9, text=str(n), anchor="nw",
                                   fill=ui.readable_on(self._accent), font=(MONO, 10, "bold"))
            bx0, by0, bx1, by1 = self.bbox(tid)
            rid = self.create_rectangle(bx0 - 3, by0 - 1, bx1 + 3, by1 + 1,
                                        fill=self._accent, outline="")
            self.tag_raise(tid, rid)

    def lock_size(self, wh):
        """Pin the box to (w, h), or pass None to allow free drawing again."""
        self._locked_size = tuple(wh) if wh else None
        self._redraw()

    def _place_locked(self, cx, cy):
        """A locked-size box centred on (cx, cy), kept inside the image."""
        w, h = self._locked_size
        ih, iw = self._image.shape[:2]
        w, h = min(w, iw), min(h, ih)
        x = min(max(cx - w // 2, 0), iw - w)
        y = min(max(cy - h // 2, 0), ih - h)
        return {"x": int(x), "y": int(y), "width": int(w), "height": int(h)}

    def get_roi(self):
        return dict(self._roi) if self._roi else None

    def set_roi(self, roi, notify=True):
        self._roi = dict(roi) if roi else None
        self._redraw()
        if notify:
            self._notify()

    def clear_roi(self, event=None):
        if not self._editable:
            return
        if self._points_mode:
            self.set_points([])
            return
        self._roi = None
        self._redraw()
        self._notify()

    # -- coordinate mapping -------------------------------------------------

    def _compute_view(self):
        if self._image is None:
            self._view = None
            return
        cw, ch = self.winfo_width(), self.winfo_height()
        if cw < 5 or ch < 5:
            self._view = None
            return
        ih, iw = self._image.shape[:2]
        scale = min(cw / iw, ch / ih) * self._zoom
        dw, dh = max(1, int(iw * scale)), max(1, int(ih * scale))
        if self._centre is None:
            ox, oy = (cw - dw) // 2, (ch - dh) // 2
        else:
            # Centre on the chosen point, but never scroll past an edge of
            # the image while it is bigger than the view
            ox = cw / 2 - self._centre[0] * scale
            oy = ch / 2 - self._centre[1] * scale
            ox = (cw - dw) / 2 if dw <= cw else min(0, max(cw - dw, ox))
            oy = (ch - dh) / 2 if dh <= ch else min(0, max(ch - dh, oy))
            self._centre = ((cw / 2 - ox) / scale, (ch / 2 - oy) / scale)
        self._view = (scale, ox, oy, dw, dh)

    def _to_screen(self, ix, iy):
        s, ox, oy, _, _ = self._view
        return ox + ix * s, oy + iy * s

    def _to_image(self, sx, sy):
        s, ox, oy, _, _ = self._view
        ih, iw = self._image.shape[:2]
        ix = min(max((sx - ox) / s, 0), iw)
        iy = min(max((sy - oy) / s, 0), ih)
        return int(round(ix)), int(round(iy))

    def _roi_screen(self):
        r = self._roi
        x0, y0 = self._to_screen(r["x"], r["y"])
        x1, y1 = self._to_screen(r["x"] + r["width"], r["y"] + r["height"])
        return x0, y0, x1, y1

    # -- drawing ------------------------------------------------------------

    def _redraw(self):
        self.delete("all")
        self._compute_view()
        cw, ch = max(self.winfo_width(), 1), max(self.winfo_height(), 1)

        if self._view is None:
            self.create_text(cw // 2, ch // 2, text=self._placeholder,
                             fill=TXT_FAINT, font=(FONT, 13), justify="center")
            return

        s, ox, oy, dw, dh = self._view
        self._draw_picture(s, ox, oy, dw, dh, cw, ch)
        self.create_rectangle(ox, oy, ox + dw, oy + dh, outline=LINE)

        for shape in self._outlines:
            pts = [c for x, y in shape for c in self._to_screen(x, y)]
            self.create_polygon(*pts, outline=self._outline_color, fill="", width=2)

        for r, colour, label in self._frames:
            x0, y0 = self._to_screen(r["x"], r["y"])
            x1, y1 = self._to_screen(r["x"] + r["width"], r["y"] + r["height"])
            self.create_rectangle(x0, y0, x1, y1, outline=colour, width=2, dash=(6, 3))
            if label:
                tid = self.create_text(x0 + 3, y0 + 3, text=label, anchor="nw",
                                       fill=ui.readable_on(colour), font=(MONO, 10, "bold"))
                bx0, by0, bx1, by1 = self.bbox(tid)
                rid = self.create_rectangle(bx0 - 3, by0 - 1, bx1 + 3, by1 + 1,
                                            fill=colour, outline="")
                self.tag_raise(tid, rid)

        if self._points_mode:
            self._draw_points()
        elif self._roi:
            self._draw_marker()
        elif self._drag and self._drag["mode"] == "new":
            x0, y0 = self._to_screen(*self._drag["anchor"])
            x1, y1 = self._to_screen(*self._drag["cursor"])
            self.create_rectangle(x0, y0, x1, y1, outline=ui.ACCENT_FILL, width=2,
                                  dash=(4, 3))

        if self._hint:
            tid = self.create_text(cw // 2, ch - 12, text=self._hint, fill=TXT,
                                   font=(FONT, 11))
            bx0, by0, bx1, by1 = self.bbox(tid)
            rid = self.create_rectangle(bx0 - 6, by0 - 2, bx1 + 6, by1 + 2,
                                        fill=PANEL, outline=LINE)
            self.tag_raise(tid, rid)

    # How bright the picture stays outside the ROI being drawn
    DIM = 0.45

    def _draw_picture(self, s, ox, oy, dw, dh, cw, ch):
        """Draw the picture, outside the ROI darkened evenly so the ROI reads at
        a glance while every pixel stays as the camera saw it.

        A picture drawn once, such as a live view's frame, is darkened and
        scaled in one go. Drawn again in the same view, as on every mouse move
        of a drag, it is drawn from the scaled picture kept, bright and
        darkened, and only the bright patch inside the ROI is built anew.
        """
        img = self._image
        whole = self._zoom <= 1.0
        if self._enhanced and not whole:
            # Zoomed in, the real pixels show: enhance the frame itself, once
            if self._shown is None:
                self._shown = enhance(img)
            img = self._shown
        key = (s, ox, oy, dw, dh, cw, ch, RoiView.smooth(), whole)
        pic = self._pic
        fresh = pic is None or pic["img"] is not img or pic["key"] != key
        if fresh:
            pic = self._pic = self._view_patch(
                img, s, ox, oy, dw, dh, cw, ch, key,
                enhance if self._enhanced and whole else None)
        if pic is None:
            return
        # The ROI, cut to the part of the picture drawn, in that part's pixels
        if self._roi:
            x0, y0, x1, y1 = pic["region"]
            roi = (min(max(int(self._roi["x"]), x0), x1) - x0,
                   min(max(int(self._roi["y"]), y0), y1) - y0,
                   min(max(int(self._roi["x"] + self._roi["width"]), x0), x1) - x0,
                   min(max(int(self._roi["y"] + self._roi["height"]), y0), y1) - y0)
        if fresh:
            rgb = pic["rgb"]
            if self._roi:
                # The region's pixels in rgb's, which is smaller when shrunk
                x0, y0, x1, y1 = pic["region"]
                kx, ky = rgb.shape[1] / (x1 - x0), rgb.shape[0] / (y1 - y0)
                rx0, ry0 = int(roi[0] * kx), int(roi[1] * ky)
                rx1, ry1 = int(round(roi[2] * kx)), int(round(roi[3] * ky))
                out = (rgb * self.DIM).astype(rgb.dtype)
                out[ry0:ry1, rx0:rx1] = rgb[ry0:ry1, rx0:rx1]
                rgb = out
            self._photo = frame_photo(self, Image.fromarray(rgb).resize(pic["size"], pic["resample"]))
            self.create_image(*pic["at"], image=self._photo, anchor="nw")
            return
        if pic["bright"] is None:
            pic["bright"] = Image.fromarray(pic["rgb"]).resize(pic["size"], pic["resample"])
        if not self._roi:
            if pic["bright_photo"] is None:
                pic["bright_photo"] = frame_photo(self, pic["bright"])
            self.create_image(*pic["at"], image=pic["bright_photo"], anchor="nw")
            return
        if pic["dim_photo"] is None:
            pic["dim_photo"] = frame_photo(
                self, Image.fromarray((np.asarray(pic["bright"]) * self.DIM).astype(np.uint8)))
        self.create_image(*pic["at"], image=pic["dim_photo"], anchor="nw")
        x0, y0, x1, y1 = pic["region"]
        fx, fy = pic["size"][0] / (x1 - x0), pic["size"][1] / (y1 - y0)
        box = (round(roi[0] * fx), round(roi[1] * fy), round(roi[2] * fx), round(roi[3] * fy))
        if box[2] > box[0] and box[3] > box[1]:
            self._photo = frame_photo(self, pic["bright"].crop(box))
            self.create_image(pic["at"][0] + box[0], pic["at"][1] + box[1],
                              image=self._photo, anchor="nw")

    @staticmethod
    def _view_patch(img, s, ox, oy, dw, dh, cw, ch, key, prepare=None):
        """The part of `img` the view shows, and how it is scaled: all of it
        fitted into (dw, dh), or when zoomed in just the part in view --
        scaling the whole frame at 16x would build an image hundreds of
        megapixels big."""
        ih, iw = img.shape[:2]
        if key[-1]:                             # not zoomed in
            x0, y0, x1, y1 = 0, 0, iw, ih
            fit = min(dw / iw, dh / ih)
            w, h = max(1, int(iw * fit)), max(1, int(ih * fit))
            at = (ox, oy)
            resample = Image.Resampling.BILINEAR
        else:
            x0, y0 = max(0, int(-ox / s)), max(0, int(-oy / s))
            x1, y1 = min(iw, int((cw - ox) / s) + 2), min(ih, int((ch - oy) / s) + 2)
            if x1 <= x0 or y1 <= y0:
                return None
            w, h = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))
            at = (ox + x0 * s, oy + y0 * s)
            # Close in, the real pixels as squares show a stripe's edge where
            # the camera saw it, but look pixelated: smoothed unless turned off
            if s < 2:
                resample = Image.Resampling.BILINEAR
            elif key[-2]:
                resample = Image.Resampling.BICUBIC
            else:
                resample = Image.Resampling.NEAREST
        patch = img[y0:y1, x0:x1]
        if w < patch.shape[1] and h < patch.shape[0]:
            # Drawn smaller than it is: shrink it first, so the colours are
            # converted and the picture scaled on a few hundred thousand
            # pixels rather than on a 4K frame's eight million
            patch = cv2.resize(patch, (w, h), interpolation=cv2.INTER_AREA)
        if prepare is not None:
            patch = prepare(patch)
        rgb = cv2.cvtColor(patch, cv2.COLOR_GRAY2RGB if patch.ndim == 2 else cv2.COLOR_BGR2RGB)
        return {"img": img, "key": key, "at": at, "region": (x0, y0, x1, y1), "rgb": rgb,
                "size": (w, h), "resample": resample,
                "bright": None, "bright_photo": None, "dim_photo": None}

    def _draw_marker(self):
        s, ox, oy, dw, dh = self._view
        x0, y0, x1, y1 = self._roi_screen()

        self.create_rectangle(x0, y0, x1, y1, outline=self._accent, width=2)

        # Corner arms read as a machine-vision reticle rather than a plain box.
        arm = min(18, max(6, int((x1 - x0) // 4)), max(6, int((y1 - y0) // 4)))
        for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1),
                               (x0, y1, 1, -1), (x1, y1, -1, -1)):
            self.create_line(cx, cy, cx + arm * sx, cy, fill=self._accent, width=4)
            self.create_line(cx, cy, cx, cy + arm * sy, fill=self._accent, width=4)

        if self._editable and self._locked_size is None:
            for _, hx, hy in self._handles(x0, y0, x1, y1):
                self.create_rectangle(hx - self.HANDLE, hy - self.HANDLE,
                                      hx + self.HANDLE, hy + self.HANDLE,
                                      fill=self._accent, outline=PANEL)

        label = "%d x %d px" % (self._roi["width"], self._roi["height"])
        ly = y0 - 11 if y0 - 11 > oy + 8 else y1 + 12
        tid = self.create_text(x0 + 2, ly, text=label,
                               fill=ui.readable_on(self._accent), anchor="w",
                               font=(MONO, 11, "bold"))
        bx0, by0, bx1, by1 = self.bbox(tid)
        rid = self.create_rectangle(bx0 - 4, by0 - 2, bx1 + 4, by1 + 2,
                                    fill=self._accent, outline="")
        self.tag_raise(tid, rid)

    @staticmethod
    def _handles(x0, y0, x1, y1):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return (("nw", x0, y0), ("n", mx, y0), ("ne", x1, y0),
                ("w", x0, my), ("e", x1, my),
                ("sw", x0, y1), ("s", mx, y1), ("se", x1, y1))

    # -- hit testing --------------------------------------------------------

    def _hit(self, sx, sy):
        """'nw'..'se' for a handle, 'move' inside the box, or None."""
        if not self._roi or self._view is None:
            return None
        x0, y0, x1, y1 = self._roi_screen()
        if self._locked_size is None:
            for name, hx, hy in self._handles(x0, y0, x1, y1):
                if abs(sx - hx) <= self.GRAB and abs(sy - hy) <= self.GRAB:
                    return name
        if x0 <= sx <= x1 and y0 <= sy <= y1:
            return "move"
        return None

    def _on_hover(self, event):
        if not self._editable or self._drag:
            return
        if self._points_mode:
            near = self._view is not None and self._point_at(event.x, event.y) is not None
            self.config(cursor="fleur" if near else "crosshair")
            return
        self.config(cursor=self._CURSORS.get(self._hit(event.x, event.y), "crosshair"))

    # -- interaction --------------------------------------------------------

    def _on_press(self, event):
        if not self._editable or self._view is None:
            return
        self.focus_set()
        if self._points_mode:
            # A point under the pointer is moved; else the next one is placed
            # (the second moves on a third click), and the same press drags it
            i = self._point_at(event.x, event.y)
            pt = self._to_image_f(event.x, event.y)
            if i is None:
                if len(self._points) < 2:
                    self._points.append(pt)
                    i = len(self._points) - 1
                else:
                    i = 1
                    self._points[1] = pt
            self._drag = {"mode": "point", "index": i}
            self._point_last = i
            self._redraw()
            if self._on_points:
                self._on_points(self.get_points(), False)
            return
        hit = self._hit(event.x, event.y)
        if hit:
            self._drag = {"mode": hit, "roi0": dict(self._roi),
                          "origin": self._to_image(event.x, event.y)}
        elif self._locked_size is not None:
            # Locked: drop the box where they pointed and let the same gesture
            # nudge it, rather than making them draw a box that cannot resize.
            pt = self._to_image(event.x, event.y)
            self._roi = self._place_locked(*pt)
            self._drag = {"mode": "move", "roi0": dict(self._roi), "origin": pt}
            self._redraw()
            self._notify()
        else:
            anchor = self._to_image(event.x, event.y)
            self._drag = {"mode": "new", "anchor": anchor, "cursor": anchor}
            self._roi = None
            self._redraw()

    def _on_drag(self, event):
        if not self._drag:
            return
        if self._drag["mode"] == "point":
            self._points[self._drag["index"]] = self._to_image_f(event.x, event.y)
            self._redraw()
            if self._on_points:
                self._on_points(self.get_points(), False)
            return
        pt = self._to_image(event.x, event.y)
        mode = self._drag["mode"]

        if mode == "new":
            self._drag["cursor"] = pt
        elif mode == "move":
            r0 = self._drag["roi0"]
            ox_, oy_ = self._drag["origin"]
            ih, iw = self._image.shape[:2]
            nx = min(max(r0["x"] + pt[0] - ox_, 0), iw - r0["width"])
            ny = min(max(r0["y"] + pt[1] - oy_, 0), ih - r0["height"])
            self._roi = {"x": nx, "y": ny,
                         "width": r0["width"], "height": r0["height"]}
        else:
            self._roi = self._resized(self._drag["roi0"], mode, pt)

        self._redraw()
        if mode != "new":
            self._notify(final=False)

    def _resized(self, r0, mode, pt):
        left, top = r0["x"], r0["y"]
        right, bottom = r0["x"] + r0["width"], r0["y"] + r0["height"]
        px, py = pt
        if "n" in mode:
            top = min(py, bottom - self.MIN_ROI)
        if "s" in mode:
            bottom = max(py, top + self.MIN_ROI)
        if "w" in mode:
            left = min(px, right - self.MIN_ROI)
        if "e" in mode:
            right = max(px, left + self.MIN_ROI)
        return {"x": int(left), "y": int(top),
                "width": int(right - left), "height": int(bottom - top)}

    def _on_release(self, event):
        if not self._drag:
            return
        if self._drag["mode"] == "point":
            self._drag = None
            self._redraw()
            if self._on_points:
                self._on_points(self.get_points(), True)
            return
        if self._drag["mode"] == "new":
            (ax, ay), (bx, by) = self._drag["anchor"], self._drag["cursor"]
            x, y = min(ax, bx), min(ay, by)
            w, h = abs(bx - ax), abs(by - ay)
            self._roi = ({"x": x, "y": y, "width": w, "height": h}
                         if w >= self.MIN_ROI and h >= self.MIN_ROI else None)
        self._drag = None
        self._redraw()
        self._notify()

    def _notify(self, final=True):
        """`final` is False for the intermediate states of a drag, so listeners
        can keep cheap readouts live but defer expensive redraws to the release."""
        if self._on_change:
            self._on_change(self.get_roi(), final)
