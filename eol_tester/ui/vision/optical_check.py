"""Calibrating, teaching and testing the optical measurement."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np

from ..widgets import confirm
from . import style as ui
from .roi_view import RoiView, smooth_check
from .widgets import (
    BG,
    BTN_NEUTRAL,
    BTN_PRIMARY,
    BTN_SUCCESS,
    Checklist,
    FONT,
    LINE,
    MONO,
    NG_RED,
    OK_GREEN,
    PartNumberField,
    TXT,
    TXT_DIM,
    TXT_FAINT,
    VERDICT_FILL,
    VERDICT_INK,
    WARN,
    add_step,
    dialog_footer,
    dialog_header,
    enable_button,
    load_camera,
    make_button,
    make_card,
    new_frame,
    open_dialog,
    read_image,
    value_row,
)


class FrameSource:
    """A dialog's picture: camera live view, Capture and Import.

    `on_frame(frames, label)` gets each picture taken: `frames` captured one
    after another (one for an imported image), the first of them shown.
    """

    def __init__(self, win, view, bar, frame_lbl, cam, cam_name, on_frame, frames=1):
        from ...vision import camera
        from ...vision.optical import optical_check
        self._capture_frames = optical_check.capture_frames
        self.win, self.view, self.frame_lbl = win, view, frame_lbl
        self.cam, self.cam_name, self.on_frame, self.n = cam, cam_name, on_frame, frames
        self.alive = True
        self.live = False
        self.capturing = False
        self.stream = None
        self._drawn = {}    # which frame the live view drew last (see new_frame)
        self.btn_capture = make_button(bar, "Capture Frame", BTN_SUCCESS,
                                command=self.capture)
        self.btn_live = make_button(bar, "Live View", BTN_NEUTRAL,
                             command=lambda: self.set_live(True))
        self.btn_import = make_button(bar, "Import Image…", BTN_NEUTRAL,
                               command=self.import_image)
        if cam["enabled"]:
            self.stream = camera.acquire(cam["index"], cam["width"], cam["height"])
            view.set_placeholder("Starting camera %d…" % cam["index"])
        else:
            view.set_placeholder("%s is not configured\n\nImport a photo it took, or set "
                                 "it up first." % cam_name.capitalize())
        self.set_live(self.stream is not None)
        self._tick()

    def set_live(self, on):
        self.live = on and self.stream is not None
        if self.live:
            self.view.set_editable(False)
            self.view.set_hint("")
            self.frame_lbl.config(text="LIVE  ·  camera %d" % self.cam["index"])
        for b in (self.btn_capture, self.btn_live, self.btn_import):
            b.pack_forget()
        if self.stream is not None:
            self.btn_capture.pack(side="left")
            self.btn_live.pack(side="left", padx=(8, 0))
            enable_button(self.btn_live, not self.live)
            self.btn_import.pack(side="left", padx=(8, 0))
        else:
            self.btn_import.pack(side="left")

    def _use(self, frames, label):
        self.set_live(False)
        img = frames[0]
        self.view.set_image(img)
        self.view.set_editable(True)
        short = label if len(label) <= 24 else label[:21] + "…"
        self.frame_lbl.config(text="%s  ·  %d x %d" % (short, img.shape[1], img.shape[0]))
        self.on_frame(frames, label)

    def capture(self):
        """Take the frames on a worker thread: a camera just opened waits for
        its exposure to settle first, and the live view keeps running meanwhile."""
        if self.stream is None or self.capturing:
            return
        self.capturing = True
        stream, result = self.stream, {}
        worker = threading.Thread(
            target=lambda: result.update(frames=self._capture_frames(stream, self.n)),
            daemon=True)
        worker.start()
        self.win.config(cursor="watch")
        self.btn_capture.configure(text="Capturing…")
        for b in (self.btn_capture, self.btn_live, self.btn_import):
            enable_button(b, False)

        def _wait():
            if not self.alive:
                return
            if worker.is_alive():
                self.win.after(30, _wait)
                return
            self.capturing = False
            self.win.config(cursor="")
            self.btn_capture.configure(text="Capture Frame")
            enable_button(self.btn_capture, True)
            enable_button(self.btn_import, True)
            self.set_live(self.live)
            frames = result.get("frames")
            if not frames:
                messagebox.showwarning("Capture", "No frame from %s yet." % self.cam_name,
                                       parent=self.win)
                return
            self._use(frames, "camera %d" % self.cam["index"])

        _wait()

    def import_image(self):
        path = filedialog.askopenfilename(
            parent=self.win, title="Select Image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")])
        if not path:
            return
        img = read_image(path)
        if img is None:
            messagebox.showerror("Import", "Could not read that image file.", parent=self.win)
            return
        self._use([img], os.path.basename(path))

    def _tick(self):
        if not self.alive:
            return
        s = self.stream
        if self.live and s is not None:
            frame = new_frame(s, self._drawn)
            if frame is not None:
                self.view.set_image(frame)
            elif not s.is_alive():
                self.live = False
                self.view.set_image(None)
                self.view.set_placeholder("Camera %d stopped responding" % self.cam["index"])
                self.frame_lbl.config(text="CAMERA UNAVAILABLE")
        try:
            self.win.after(60, self._tick)
        except Exception:
            pass

    def close(self):
        self.alive = False
        if self.stream is not None:
            try:
                self.stream.release()
            except Exception:
                pass
            self.stream = None


def zoomable_view(left, on_change):
    """A zoomable RoiView with a banner above it, a bar for the picture's
    buttons and a zoom bar below. Returns (view, banner, bar, frame_lbl)."""
    left.rowconfigure(0, weight=1)
    left.columnconfigure(0, weight=1)
    view_wrap = tk.Frame(left, bg=LINE)
    view_wrap.grid(row=0, column=0, sticky="nsew")
    view = RoiView(view_wrap, on_change=on_change, zoomable=True,
                   on_zoom=lambda z: _paint_zoom())
    banner = tk.Label(view_wrap, text="", bg=ui.SUBTLE, fg=TXT, anchor="w",
                      font=(FONT, 13, "bold"), padx=12, pady=8)
    banner.pack(fill="x", padx=1, pady=(1, 0))
    view.pack(fill="both", expand=True, padx=1, pady=1)

    bar = tk.Frame(left, bg=BG)
    bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
    zoom_bar = tk.Frame(left, bg=BG)
    zoom_bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))
    tk.Label(zoom_bar, text="Zoom", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
    btn_out = make_button(zoom_bar, "−", BTN_NEUTRAL, width=3, pady=2,
                   command=lambda: view.zoom_by(1 / RoiView.ZOOM_STEP))
    btn_out.pack(side="left", padx=(8, 0))
    zoom_lbl = tk.Label(zoom_bar, text="1.0×", bg=BG, fg=TXT, width=6,
                        font=(MONO, 11, "bold"))
    zoom_lbl.pack(side="left", padx=4)
    btn_in = make_button(zoom_bar, "+", BTN_NEUTRAL, width=3, pady=2,
                  command=lambda: view.zoom_by(RoiView.ZOOM_STEP))
    btn_in.pack(side="left")
    btn_fit = make_button(zoom_bar, "Fit", BTN_NEUTRAL, pady=2, command=lambda: view.zoom_fit())
    btn_fit.pack(side="left", padx=(8, 0))
    smooth_check(zoom_bar, view).pack(side="left", padx=(12, 0))
    frame_lbl = tk.Label(zoom_bar, text="", bg=BG, fg=TXT_DIM, font=(MONO, 11))
    frame_lbl.pack(side="right")

    def _paint_zoom():
        z = view.get_zoom()
        zoom_lbl.config(text="%.1f×" % z)
        enable_button(btn_out, z > 1.0)
        enable_button(btn_in, z < RoiView.MAX_ZOOM)
        enable_button(btn_fit, z > 1.0)

    _paint_zoom()
    return view, banner, bar, frame_lbl


def rail_note(parent_, text, fg=TXT_FAINT):
    lbl = tk.Label(parent_, text=text, bg=BG, fg=fg, font=(FONT, 10),
                   wraplength=270, justify="left", anchor="w")
    lbl.pack(fill="x")
    return lbl


def size_mismatch_ok(win, cam, cam_name, frame):
    """True unless the picture's size differs from the camera's and the
    operator declines to go on."""
    fh, fw = frame.shape[:2]
    if not cam["enabled"] or (fw, fh) == (cam["width"], cam["height"]):
        return True
    return confirm(
        "Resolution Mismatch",
        "This image is %d×%d but %s is set to %d×%d.\n\nThe measurement will refuse "
        "frames of a different size until this is done again at %d×%d.\n\nSave anyway?"
        % (fw, fh, cam_name, cam["width"], cam["height"], cam["width"], cam["height"]),
        parent=win)


_OPTICAL_BOXES = {"area": ("Inspection area", "AREA", OK_GREEN),
                  "cap": ("Cap", "CAP", ui.ACCENT_FILL),
                  "foam": ("Foam", "FOAM", WARN)}
# The order they are drawn in, and what each one's button says
_OPTICAL_BOX_ORDER = ("area", "cap", "foam")
_OPTICAL_BOX_NAMES = {"area": "inspection area", "cap": "cap box", "foam": "foam box"}


def open_optical_scale(parent, check):
    """Calibrate `check`'s camera (an optical_check.OpticalCheck) from two
    points a known distance apart. Returns True if it was saved."""
    from ...vision.optical import optical_check

    cam = load_camera(check.source)
    cam_name = check.name.lower()
    previous = check.load_scale()

    win = open_dialog(parent, "Calibrate Optical Measurement", 1120, 720)
    dialog_header(win, "Calibrate Optical Measurement — %s" % check.name,
                   "Click two points at the cable's height, and type how far apart they are.")
    state = {"frame": None, "points": [], "found": None, "why": None}
    result = {"saved": False}

    foot_in = dialog_footer(win)
    checklist = Checklist(foot_in)
    checklist.pack(side="left")
    btn_save = make_button(foot_in, "Save", BTN_SUCCESS, pady=8)
    btn_save.pack(side="right")
    btn_cancel = make_button(foot_in, "Cancel", BTN_NEUTRAL, pady=8)
    btn_cancel.pack(side="right", padx=(0, 8))

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=14, pady=12)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)
    left = tk.Frame(body, bg=BG)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    view, banner, bar, frame_lbl = zoomable_view(left, lambda r, final: None)

    rail_scroll = ui.scrollable(body, bg=BG)
    rail_scroll.configure(width=340)
    rail_scroll.grid(row=0, column=1, sticky="ns")
    rail_scroll.grid_propagate(False)
    rail = rail_scroll.body

    s1, b1 = add_step(rail, 1, "Capture")
    rail_note(s1, "Have two points in view whose distance apart you know, such as the centres "
                   "of two holes of the fixture, or two marks of a ruler laid beside the cable. "
                   "They must be at the cable's height: points higher or lower than the cable "
                   "give a wrong scale.")
    s2, b2 = add_step(rail, 2, "Click the two points")
    rail_note(s2, "Zoom in with the mouse wheel to place each exactly. Drag a point to move it, "
                   "or press the arrow keys: a pixel at a time, a tenth with Shift. The farther "
                   "apart, the better.")
    px_lbl = tk.Label(s2, text="—", bg=BG, fg=TXT_DIM, font=(MONO, 12, "bold"), anchor="w")
    px_lbl.pack(fill="x", pady=(6, 0))
    s3, b3 = add_step(rail, 3, "Millimetres")
    row = tk.Frame(s3, bg=BG)
    row.pack(fill="x")
    tk.Label(row, text="The points are", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
    mm_var = tk.StringVar(value=("%g" % previous["value_mm"]) if previous else "100")
    ttk.Entry(row, textvariable=mm_var, width=8, font=(FONT, 12)).pack(side="left", padx=6)
    tk.Label(row, text="mm apart", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
    scale_lbl = tk.Label(s3, text="—", bg=BG, fg=TXT, font=(FONT, 16, "bold"), anchor="w")
    scale_lbl.pack(fill="x", pady=(8, 0))
    scale_note = rail_note(s3, "")
    if previous:
        rail_note(s3, "Now %.4f mm per pixel, set at %d x %d. Parts taught already keep "
                       "their limits; check them with Run Test afterwards."
                   % ((previous["mm_per_px"],) + tuple(previous["frame_size"])), WARN)

    def _mm():
        try:
            v = float(mm_var.get().replace(",", "."))
        except ValueError:
            return None
        return v if v > 0 else None

    def _compute():
        """Work out the scale from the points, as Save will."""
        state["found"], state["why"] = None, None
        if state["frame"] is None or not _marked() or _mm() is None:
            return
        try:
            state["found"] = optical_check.compute_scale(state["points"], _mm())
        except ValueError as e:
            state["why"] = str(e)

    def _marked():
        return len(state["points"]) == 2

    def _refresh(*_a):
        pts, mm, found = state["points"], _mm(), state["found"]
        px_lbl.config(text="%.1f px apart" % float(np.hypot(pts[1][0] - pts[0][0],
                                                            pts[1][1] - pts[0][1]))
                      if len(pts) == 2 else "%d of 2 points" % len(pts))
        if found:
            off = found["mm_per_100"]
            scale_lbl.config(text="%.4f mm / px" % found["mm_per_px"], fg=TXT)
            scale_note.config(text="A point placed 1 px off makes a length of 100 mm read "
                                   "%.2f mm wrong.%s" % (off, " Choose points farther apart."
                                                         if off > 0.3 else ""),
                              fg=WARN if off > 0.3 else TXT_FAINT)
        else:
            scale_lbl.config(text="—", fg=TXT)
            scale_note.config(text=state["why"] or "", fg=WARN)
        gates = {"Picture": state["frame"] is not None, "Two points": _marked(),
                 "Millimetres": mm is not None, "Scale": found is not None}
        checklist.config(text="   ".join(("✓ " if ok else "○ ") + n for n, ok in gates.items()))
        enable_button(btn_save, all(gates.values()))
        for badge, ok in zip((b1, b2, b3), (gates["Picture"], gates["Two points"],
                                            gates["Millimetres"] and gates["Scale"])):
            badge.config(bg=OK_GREEN if ok else ui.SUBTLE, fg=ui.TEXT_ON_DARK if ok else TXT)
        if state["frame"] is None:
            banner.config(text="Capture the two points beside the cable")
        elif not _marked():
            banner.config(text="Click point %d" % (len(pts) + 1))
        elif mm is None:
            banner.config(text="Type how many millimetres apart the points are")
        elif found is None:
            banner.config(text="No scale from these points — see the note on the right")
        else:
            banner.config(text="Check the two points, then Save")

    def _update(*_a):
        _compute()
        _refresh()

    def _points_changed(pts, final=True):
        state["points"] = pts
        _update()

    def _on_frame(frames, label):
        state["frame"] = frames[0]
        h, w = frames[0].shape[:2]
        if (previous and tuple(previous["frame_size"]) == (w, h) and not state["points"]
                and previous.get("points")):
            state["points"] = [tuple(p) for p in previous["points"]]
            view.set_points(state["points"], notify=False)
        _update()

    source = FrameSource(win, view, bar, frame_lbl, cam, cam_name, _on_frame)

    def _save():
        if state["frame"] is None or not _marked() or _mm() is None or not state["found"]:
            return
        if not size_mismatch_ok(win, cam, cam_name, state["frame"]):
            return
        if check.load_scale() is not None and not confirm(
                "Replace Calibration",
                "%s is already calibrated.\n\nA new calibration changes every length it "
                "measures, for all parts. Replace it?" % check.name, parent=win):
            return
        try:
            check.save_scale(state["frame"], state["points"], _mm())
        except (ValueError, OSError) as e:
            messagebox.showerror("Save Failed", str(e), parent=win)
            return
        result["saved"] = True
        _close()

    def _close():
        source.close()
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()

    mm_var.trace_add("write", _update)
    btn_save.configure(command=_save)
    btn_cancel.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    view.set_points_mode(True, _points_changed)
    _refresh()
    parent.wait_window(win)
    return result["saved"]


def open_optical_teach(parent, check, part_number=None):
    """Teach or re-teach one part's optical measurement on `check`'s camera
    (an optical_check.OpticalCheck). Returns the saved part number, or None."""
    from ...vision.optical import optical_check
    if check.load_scale() is None:
        messagebox.showinfo("Teach Optical Measurement",
                            "%s is not calibrated yet.\n\nCalibrate it first, by two "
                            "points a known distance apart." % check.name, parent=parent)
        return None

    cam = load_camera(check.source)
    cam_name = check.name.lower()
    existing_parts = set(check.taught_parts())
    reteach = part_number is not None
    previous = check.load_model(part_number) if reteach else None

    win = open_dialog(parent, "Teach Optical Measurement", 1180, 800)
    dialog_header(
        win, "Re-teach optical measurement — “%s”" % part_number if reteach
        else "Teach Optical Measurement",
        "Capture a good part on %s, draw its inspection area and its cap, and type the "
        "limits from the drawing." % cam_name)

    alive = {"v": True}
    # The frames being taught from, the two boxes, which is being drawn, and
    # the last measurement
    state = {"frames": None, "area": None, "cap": None, "foam": None, "mode": "area", "result": None,
             "why": None, "busy": False, "seq": 0, "running": False, "saving": False}
    out = {"saved": None}

    foot_in = dialog_footer(win)
    checklist = Checklist(foot_in)
    checklist.pack(side="left")
    btn_save = make_button(foot_in, "Save", BTN_SUCCESS, pady=8)
    btn_save.pack(side="right")
    btn_cancel = make_button(foot_in, "Cancel", BTN_NEUTRAL, pady=8)
    btn_cancel.pack(side="right", padx=(0, 8))

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=14, pady=12)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)
    left = tk.Frame(body, bg=BG)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    view, banner, bar, frame_lbl = zoomable_view(left, lambda r, final: _box_changed(r, final))

    rail_scroll = ui.scrollable(body, bg=BG)
    rail_scroll.configure(width=360)
    rail_scroll.grid(row=0, column=1, sticky="ns")
    rail_scroll.grid_propagate(False)
    rail = rail_scroll.body

    s1, b1 = add_step(rail, 1, "Part number")
    # The part list is fetched while the dialog is already open (see the end)
    ent_pno = PartNumberField(s1, None, loading=True)
    ent_pno.pack(fill="x", ipady=5)
    pno_note = rail_note(s1, "")
    master_note = rail_note(s1, "Loading part numbers from the part list…")
    if reteach:
        ent_pno.set(part_number)
        ent_pno.lock()
        pno_note.config(text="Saving replaces this part's optical measurement.", fg=WARN)
    else:
        ent_pno.focus_set()

    def _master_loaded(master_parts):
        if not alive["v"]:
            return
        if master_parts is None:
            master_note.config(text="Could not reach the part list — a typed value "
                                    "won't be checked against it.", fg=WARN)
        else:
            master_note.pack_forget()
        _refresh()

    s2, b2 = add_step(rail, 2, "Good part")
    rail_note(s2, "Put a good part in the fixture and capture it, or import a photo "
                   "taken by %s." % cam_name)

    s3, b3 = add_step(rail, 3, "Inspection area")
    rail_note(s3, "Draw a box around the whole cable, from before the cap to well past "
                   "the foam, with the conduit visible after the foam. Leave out what "
                   "isn't the cable where you can.")
    btn_area = make_button(s3, "Draw the inspection area", BTN_NEUTRAL, pady=4,
                    command=lambda: _set_mode("area"))
    btn_area.pack(anchor="w", pady=(6, 0))

    s4, b4 = add_step(rail, 4, "Cap")
    rail_note(s4, "Draw a box tightly around the cap, starting exactly at its tip and "
                   "ending where the cap ends. Zoom in with the mouse wheel to place it.")
    btn_cap = make_button(s4, "Draw the cap box", BTN_NEUTRAL, pady=4,
                   command=lambda: _set_mode("cap"))
    btn_cap.pack(anchor="w", pady=(6, 0))
    side_row = tk.Frame(s4, bg=BG)
    side_row.pack(fill="x", pady=(8, 0))
    tk.Label(side_row, text="Cap at the", bg=BG, fg=TXT_DIM,
             font=(FONT, 11)).pack(side="left")
    side_var = tk.StringVar(value=previous["cap_side"] if previous else "left")
    ttk.Combobox(side_row, textvariable=side_var, state="readonly",
                 values=list(optical_check.SIDES), width=8,
                 font=(FONT, 11)).pack(side="left", padx=6)
    tk.Label(side_row, text="end", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
    cap_note = rail_note(s4, "")

    s5, b5 = add_step(rail, 5, "Foam")
    rail_note(s5, "Draw a box around the foam, a little past both its ends. It tells "
                   "the foam from what else looks thick along the cable (a fitting, the "
                   "hoses behind it); P2 and P3 are still found on the foam itself.")
    btn_foam = make_button(s5, "Draw the foam box", BTN_NEUTRAL, pady=4,
                    command=lambda: _set_mode("foam"))
    btn_foam.pack(anchor="w", pady=(6, 0))
    foam_note = rail_note(s5, "")

    s6, b6 = add_step(rail, 6, "Limits (mm)")
    rail_note(s6, "From the part's drawing, not from what the camera measures.")
    grid = tk.Frame(s6, bg=BG)
    grid.pack(fill="x", pady=(6, 0))
    for c, text in enumerate(("", "Minimum", "Maximum")):
        tk.Label(grid, text=text, bg=BG, fg=TXT_DIM, font=(FONT, 10)).grid(
            row=0, column=c, sticky="w", padx=(0, 6))
    lim_vars = {}
    prev_lim = previous["limits"] if previous else {}
    for r, (key, label) in enumerate((("a", "A  cap"), ("b", "B  foam")), start=1):
        tk.Label(grid, text=label, bg=BG, fg=TXT, font=(FONT, 12, "bold")).grid(
            row=r, column=0, sticky="w", padx=(0, 6), pady=2)
        for c, end in enumerate(("min", "max"), start=1):
            k = "%s_%s" % (key, end)
            var = tk.StringVar(value=("%g" % prev_lim[k]) if k in prev_lim else "")
            ttk.Entry(grid, textvariable=var, width=8, font=(FONT, 11)).grid(
                row=r, column=c, sticky="w", padx=(0, 6), pady=2)
            lim_vars[k] = var
    lim_note = rail_note(s6, "")

    s7, b7 = add_step(rail, 7, "Measured on this part")
    meas_a = tk.Label(s7, text="A  —", bg=BG, fg=TXT_DIM, font=(MONO, 16, "bold"), anchor="w")
    meas_a.pack(fill="x")
    meas_b = tk.Label(s7, text="B  —", bg=BG, fg=TXT_DIM, font=(MONO, 16, "bold"), anchor="w")
    meas_b.pack(fill="x")
    meas_note = rail_note(s7, "")

    # ── Behaviour ──────────────────────────────────────────────────────────

    def _limits():
        """The limits typed, as a dict of floats, or None if any is missing or
        they don't make sense (see lim_note)."""
        vals = {}
        for k, var in lim_vars.items():
            try:
                vals[k] = float(var.get().replace(",", "."))
            except ValueError:
                return None
        return None if optical_check.check_limits(vals) else vals

    def _limits_why():
        if any(not v.get().strip() for v in lim_vars.values()):
            return ""
        vals = {}
        for k, var in lim_vars.items():
            try:
                vals[k] = float(var.get().replace(",", "."))
            except ValueError:
                return "Type the limits as numbers."
        return optical_check.check_limits(vals) or ""

    def _side_of_cap():
        """The end of the inspection area the cap box is at, or None: a wide
        area's left or right end, a tall one's top or bottom."""
        area, cap = state["area"], state["cap"]
        if area is None or cap is None:
            return None
        cx, cy = cap["x"] + cap["width"] / 2, cap["y"] + cap["height"] / 2
        if area["width"] >= area["height"]:
            return "left" if cx < area["x"] + area["width"] / 2 else "right"
        return "top" if cy < area["y"] + area["height"] / 2 else "bottom"

    def _cap_inside():
        return (state["area"] is not None and state["cap"] is not None
                and optical_check.box_inside(state["cap"], state["area"]))

    def _foam_inside():
        return (state["area"] is not None and state["foam"] is not None
                and optical_check.box_inside(state["foam"], state["area"]))

    def _set_mode(mode):
        """Edit one box; the others are shown dashed."""
        state["mode"] = mode
        view.set_frames([(state[m], _OPTICAL_BOXES[m][2], _OPTICAL_BOXES[m][1])
                         for m in _OPTICAL_BOX_ORDER if m != mode and state[m]])
        view.set_accent(_OPTICAL_BOXES[mode][2])
        view.set_roi(state[mode], notify=False)
        for b, m in ((btn_area, "area"), (btn_cap, "cap"), (btn_foam, "foam")):
            b.configure(text=("●  Drawing the %s" if m == mode else "Draw the %s")
                        % _OPTICAL_BOX_NAMES[m])
        _refresh()

    def _within(value, lo, hi):
        return lo <= value <= hi

    def _paint_measured():
        res = state["result"]
        lim = _limits()
        if state["busy"]:
            meas_note.config(text="Measuring…", fg=TXT_DIM)
            return
        if res is None:
            for lbl, n in ((meas_a, "A"), (meas_b, "B")):
                lbl.config(text="%s  —" % n, fg=TXT_DIM)
            meas_note.config(text=state["why"] or
                             "Measured as soon as the inspection area, the cap and the foam are drawn.",
                             fg=WARN if state["why"] else TXT_FAINT)
            return
        if res.judgement == "ERROR":
            for lbl, n in ((meas_a, "A"), (meas_b, "B")):
                lbl.config(text="%s  —" % n, fg=WARN)
            meas_note.config(text=res.error or "Could not measure", fg=WARN)
            return
        bad = []
        for lbl, n, value in ((meas_a, "A", res.a_mm), (meas_b, "B", res.b_mm)):
            k = n.lower()
            ok = None if lim is None else _within(value, lim[k + "_min"], lim[k + "_max"])
            lbl.config(text="%s  %.2f mm" % (n, value),
                       fg=TXT if ok is None else OK_GREEN if ok else NG_RED)
            if ok is False:
                bad.append(n)
        if lim is None:
            meas_note.config(text="Type the limits to judge it.", fg=TXT_FAINT)
        elif bad:
            meas_note.config(text="%s outside the limits: this good part would fail. Check "
                                  "the cap box, the cap's end and the calibration."
                                  % " and ".join(bad), fg=NG_RED)
        else:
            meas_note.config(text="Within the limits (%d ms)." % res.processing_time_ms,
                             fg=OK_GREEN)

    def _gates():
        res = state["result"]
        return {
            "Part number": bool(ent_pno.get().strip()),
            "Good part": state["frames"] is not None,
            "Area": state["area"] is not None,
            "Cap": _cap_inside(),
            "Foam": _foam_inside(),
            "Limits": _limits() is not None,
            "Measured": res is not None and res.judgement != "ERROR" and not state["busy"],
        }

    def _refresh(*_a):
        if not alive["v"]:
            return
        gates = _gates()
        checklist.config(text="  ".join(("✓ " if ok else "○ ") + n for n, ok in gates.items()))
        enable_button(btn_save, all(gates.values()) and not state["saving"])
        for badge, ok in zip((b1, b2, b3, b4, b5, b6, b7), gates.values()):
            badge.config(bg=OK_GREEN if ok else ui.SUBTLE, fg=ui.TEXT_ON_DARK if ok else TXT)
        if not reteach:
            pno = ent_pno.get().strip()
            if pno and pno in existing_parts:
                pno_note.config(text="“%s” already has an optical measurement — saving "
                                     "replaces it." % pno, fg=WARN)
            else:
                pno_note.config(text="", fg=TXT_FAINT)
        if state["cap"] is not None and state["area"] is not None and not _cap_inside():
            cap_note.config(text="The cap box must lie inside the inspection area.", fg=WARN)
        elif _side_of_cap() not in (None, side_var.get()):
            cap_note.config(text="The cap box is at the %s end of the inspection area, but "
                                 "“Cap at the” says %s." % (_side_of_cap(), side_var.get()),
                            fg=WARN)
        else:
            cap_note.config(text="", fg=TXT_FAINT)
        foam_note.config(text="The foam box must lie inside the inspection area."
                         if state["foam"] is not None and state["area"] is not None
                         and not _foam_inside() else "", fg=WARN)
        lim_note.config(text=_limits_why(), fg=WARN)
        if state["frames"] is None:
            banner.config(text="Capture a good part")
        elif state["mode"] == "area" and state["area"] is None:
            banner.config(text="Draw the inspection area around the whole cable")
        elif state["mode"] == "cap" and state["cap"] is None:
            banner.config(text="Draw the cap box: tightly around the cap, from its tip")
        elif state["mode"] == "foam" and state["foam"] is None:
            banner.config(text="Draw the foam box: around the foam, a little past both ends")
        elif not gates["Area"] or not gates["Cap"] or not gates["Foam"]:
            banner.config(text="Draw the %s too" % (
                "inspection area" if not gates["Area"] else
                "cap box inside the inspection area" if not gates["Cap"] else
                "foam box inside the inspection area"))
        elif not gates["Limits"]:
            banner.config(text="Type A's and B's minimum and maximum")
        elif not gates["Measured"]:
            banner.config(text="Measuring…" if state["busy"] else
                          "Not measured — adjust the boxes or the cap's end")
        else:
            banner.config(text="Check P1, P2 and P3 on the picture, then Save")
        _paint_measured()

    def _show_measured(result):
        state["result"] = result
        frame = state["frames"][0] if state["frames"] else None
        if frame is not None:
            drawn = result.draw() if result is not None else None
            view.set_image(drawn if drawn is not None else frame)
        _refresh()

    def _measure():
        """Measure the frames with the boxes drawn, on a worker thread. One
        worker at a time: a change made while one runs (a limit being typed)
        is measured when it ends, rather than starting another beside it."""
        state["seq"] += 1
        state["why"] = None
        if state["frames"] is None or not _cap_inside() or not _foam_inside():
            state["busy"] = False
            _show_measured(None)
            return
        state["busy"] = True
        state["result"] = None
        if state["running"]:
            _refresh()
            return      # measured again when the running one ends
        state["running"] = True
        seq = state["seq"]
        frames, area, cap_box = state["frames"], dict(state["area"]), dict(state["cap"])
        foam = {"box": dict(state["foam"])}
        side, limits = side_var.get(), _limits()
        res = {}

        def _work():
            try:
                cap = check.cap_entry(frames, cap_box)
            except ValueError as e:
                res["why"] = str(e)
                return
            res["r"] = check.measure(frames, area, side, cap, limits, foam=foam)

        worker = threading.Thread(target=_work, daemon=True)
        worker.start()

        def _wait():
            if not alive["v"]:
                return
            if worker.is_alive():
                win.after(60, _wait)
                return
            state["running"] = False
            if seq != state["seq"]:
                _measure()  # changed meanwhile: measure what is drawn now
                return
            state["busy"] = False
            state["why"] = res.get("why")
            _show_measured(res.get("r"))

        _refresh()
        _wait()

    def _box_changed(roi, final=True):
        mode = state["mode"]
        state[mode] = roi
        if final:
            if mode == "area" and roi is not None and state["cap"] is None:
                _set_mode("cap")        # the cap is drawn next
            elif mode == "cap" and roi is not None and state["foam"] is None:
                _set_mode("foam")       # and then the foam
            side = _side_of_cap() if mode == "cap" else None
            if side is not None and side != side_var.get():
                side_var.set(side)      # measures again, through its trace
            _measure()

    def _on_frame(frames, label):
        state["frames"] = frames
        h, w = frames[0].shape[:2]
        if (state["area"] is None and state["cap"] is None and previous
                and tuple(previous["frame_size"]) == (w, h)):
            state["area"], state["cap"] = dict(previous["roi"]), dict(previous["cap_box"])
            if previous.get("foam_box"):
                state["foam"] = dict(previous["foam_box"])
            # A part taught before the foam box was asked for: it is drawn next
            _set_mode(state["mode"] if state["foam"] else "foam")
        _measure()

    source = FrameSource(win, view, bar, frame_lbl, cam, cam_name, _on_frame,
                          frames=optical_check.FRAMES)

    def _save():
        if not all(_gates().values()):
            return
        pno = ent_pno.get().strip()
        if not reteach and pno in existing_parts and not confirm(
                "Replace Optical Measurement",
                "“%s” already has an optical measurement.\n\nReplace it?" % pno, parent=win):
            return
        lim = _limits()
        res = state["result"]
        out_of = [n for n, v in (("A", res.a_mm), ("B", res.b_mm))
                  if not _within(v, lim[n.lower() + "_min"], lim[n.lower() + "_max"])]
        if out_of and not confirm(
                "Outside Limits",
                "This good part measures %s outside the limits typed.\n\nEvery part like it "
                "will fail on the line. Save anyway?" % " and ".join(out_of), parent=win):
            return
        if not size_mismatch_ok(win, cam, cam_name, state["frames"][0]):
            return
        # Measured again and saved on a worker thread, so the window keeps
        # drawing; Save and Cancel wait for it
        state["saving"] = True
        enable_button(btn_save, False)
        enable_button(btn_cancel, False)
        win.config(cursor="watch")
        args = (pno, state["frames"], dict(state["area"]), dict(state["cap"]),
                side_var.get(), lim, dict(state["foam"]))
        done = {}

        def _work():
            try:
                check.teach(*args)
            except (ValueError, OSError) as e:
                done["why"] = str(e)
            except Exception as e:      # shown, not lost with the thread
                done["why"] = "Could not save: %s" % e

        worker = threading.Thread(target=_work, daemon=True)
        worker.start()

        def _wait():
            if worker.is_alive():
                win.after(60, _wait)
                return
            state["saving"] = False
            if "why" in done:
                win.config(cursor="")
                enable_button(btn_cancel, True)
                _refresh()
                messagebox.showerror("Save Failed", done["why"], parent=win)
                return
            out["saved"] = pno
            _close()

        _wait()

    def _close():
        if state["saving"]:
            return      # closed when the save ends
        alive["v"] = False
        source.close()
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()

    for var in lim_vars.values():
        var.trace_add("write", lambda *_a: _measure())
    side_var.trace_add("write", lambda *_a: _measure())
    ent_pno.bind("<KeyRelease>", _refresh)
    btn_save.configure(command=_save)
    btn_cancel.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    _set_mode("area")
    ent_pno.load_in_background(win, _master_loaded)
    parent.wait_window(win)
    return out["saved"]


def open_optical_test(parent, check, part_number):
    """Run the production optical measurement on `check`'s camera, or on a still image."""
    win = open_dialog(parent, "Optical Measurement Test", 900, 660)
    dialog_header(win, "Optical Measurement Test — %s" % part_number,
                   "Runs the same optical measurement the test cycle uses — on %s, or a "
                   "still image you supply." % check.name.lower())
    foot_in = dialog_footer(win)

    verdict = tk.Frame(win, bg=ui.SUBTLE, height=54)
    verdict.pack(fill="x")
    verdict.pack_propagate(False)
    verdict_lbl = tk.Label(verdict, text="RUNNING…", bg=ui.SUBTLE, fg=TXT_DIM,
                           font=(FONT, 22, "bold"))
    verdict_lbl.pack(side="left", padx=18)
    verdict_note = tk.Label(verdict, text="", bg=ui.SUBTLE, fg=TXT_DIM,
                            font=(FONT, 11), anchor="e", justify="right", wraplength=520)
    verdict_note.pack(side="right", padx=18)

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=14, pady=12)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)
    view_wrap = tk.Frame(body, bg=LINE)
    view_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    view = RoiView(view_wrap, editable=False, zoomable=True)
    view.pack(fill="both", expand=True, padx=1, pady=1)
    view.set_placeholder("Capturing…")

    rail = tk.Frame(body, bg=BG, width=300)
    rail.grid(row=0, column=1, sticky="ns")
    rail.pack_propagate(False)
    metrics = make_card(rail, "Result")
    metrics.pack(fill="x")
    mb = metrics.body
    m_source = value_row(mb, "Source", check.name)
    m_a = value_row(mb, "A  cap", "—", mono=True)
    m_a_lim = value_row(mb, "A limits", "—", mono=True)
    m_b = value_row(mb, "B  foam", "—", mono=True)
    m_b_lim = value_row(mb, "B limits", "—", mono=True)
    m_colour = value_row(mb, "Cap colour", "—")
    m_time = value_row(mb, "Time", "—", mono=True)
    hint = tk.Label(rail, text="", bg=BG, fg=TXT_DIM, font=(FONT, 10),
                    wraplength=240, justify="left", anchor="w")
    hint.pack(fill="x", pady=(12, 0))

    btn_close = make_button(foot_in, "Close", BTN_NEUTRAL, pady=8)
    btn_close.pack(side="right")
    btn_rerun = make_button(foot_in, "Run Again", BTN_PRIMARY, pady=8)
    btn_rerun.pack(side="right", padx=(0, 8))
    btn_source = make_button(foot_in, "Test Image…", BTN_NEUTRAL, pady=8)
    btn_source.pack(side="right", padx=(0, 8))

    alive = {"v": True}
    source = {"kind": "camera", "image": None, "label": None}
    busy = {"v": False}
    pending = {"v": False}

    def _paint_verdict(fill):
        verdict.config(bg=fill)
        for w_ in (verdict_lbl, verdict_note):
            w_.config(bg=fill)

    def _run():
        if not alive["v"]:
            return
        if busy["v"]:
            pending["v"] = True
            return
        busy["v"] = True
        verdict_lbl.config(text="RUNNING…", fg=TXT_DIM)
        verdict_note.config(text="")
        _paint_verdict(ui.SUBTLE)
        enable_button(btn_rerun, False)
        frame = source["image"] if source["kind"] == "image" else None
        out = {}

        def _work():
            try:
                out["result"] = check.inspect(part_number, frame=frame)
            except Exception as e:
                out["error"] = e

        worker = threading.Thread(target=_work, daemon=True)
        worker.start()

        def _wait():
            if not alive["v"]:
                return
            if worker.is_alive():
                win.after(80, _wait)
                return
            busy["v"] = False
            if pending["v"]:
                pending["v"] = False
                _run()
                return
            enable_button(btn_rerun, True)
            if "error" in out:
                verdict_lbl.config(text="ERROR", fg=WARN)
                verdict_note.config(text=str(out["error"]), fg=WARN)
                _paint_verdict(ui.WARNING_SOFT)
                return
            _show(out["result"])

        _wait()

    def _show(result):
        color = VERDICT_INK.get(result.judgement, TXT_DIM)
        _paint_verdict(VERDICT_FILL.get(result.judgement, ui.SUBTLE))
        verdict_lbl.config(text="PASS" if result.judgement == "OK" else result.judgement,
                           fg=color)
        verdict_note.config(text=result.error or "A and B within their limits, cap colour as taught",
                            fg=color)
        m_source.config(text=check.name if source["kind"] == "camera" else source["label"])
        for lbl, value, ok in ((m_a, result.a_mm, result.a_ok), (m_b, result.b_mm, result.b_ok)):
            lbl.config(text="—" if value is None else "%.2f mm" % value,
                       fg=TXT if ok is None else OK_GREEN if ok else NG_RED)
        m_colour.config(text="—" if result.colour_ok is None else
                        result.colour_taught.capitalize() if result.colour_ok else
                        "%s, not %s" % (result.colour.capitalize(), result.colour_taught)
                        if result.colour != result.colour_taught else "Another shade",
                        fg=TXT if result.colour_ok is None else
                        OK_GREEN if result.colour_ok else NG_RED)
        for lbl, lim in ((m_a_lim, result.a_limits), (m_b_lim, result.b_limits)):
            lbl.config(text="—" if lim is None else "%.2f – %.2f" % lim, fg=TXT)
        m_time.config(text="%d ms" % result.processing_time_ms, fg=TXT)
        drawn = result.draw_full()
        if drawn is not None:
            view.set_image(drawn)
            view.set_hint("A: cap tip to foam start  ·  B: foam length")
        else:
            view.set_image(None)
            view.set_placeholder(result.error or "No frame captured")
        if result.judgement == "NG":
            hint.config(text="If this part is good, check that it lies where it was taught "
                             "and that the camera hasn't moved, then calibrate again or "
                             "re-teach it.", fg=WARN)
        elif result.colour_ok is False:
            hint.config(text="The cap isn't the colour it was taught with. If it is the "
                             "right cap, check the light and the exposure, or re-teach "
                             "the part.", fg=WARN)
        elif result.judgement == "ERROR":
            hint.config(text="The cable couldn't be measured — check it lies inside its "
                             "inspection area with the cap at the taught end, that the cap "
                             "is the taught design, and that the light shows the foam "
                             "clearly.", fg=WARN)
        else:
            hint.config(text="", fg=TXT_DIM)

    def _pick_image():
        if source["kind"] == "image":
            source["kind"], source["image"], source["label"] = "camera", None, None
            btn_source.configure(text="Test Image…")
            _run()
            return
        path = filedialog.askopenfilename(
            parent=win, title="Select Test Image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")])
        if not path:
            return
        img = read_image(path)
        if img is None:
            messagebox.showerror("Test Image", "Could not read that image file.", parent=win)
            return
        source["kind"], source["image"], source["label"] = "image", img, os.path.basename(path)
        btn_source.configure(text="Use " + check.name)
        _run()

    def _close():
        alive["v"] = False
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()

    btn_rerun.configure(command=_run)
    btn_source.configure(command=_pick_image)
    btn_close.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    _run()
    parent.wait_window(win)
