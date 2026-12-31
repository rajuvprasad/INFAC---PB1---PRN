"""Choosing the device of a camera, its size and its picture settings."""

from __future__ import annotations

import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import cv2

from ...vision.config import (
    BASE_HEIGHT,
    BASE_WIDTH,
    TUNED_SOURCES,
    folder,
    load_camera_config,
    load_device_sizes,
    load_picture_controls,
    save_device_sizes,
    save_picture_controls,
)
from ..widgets import confirm
from . import style as ui
from .roi_view import RoiView
from .widgets import (
    ACCENT,
    BG,
    BTN_NEUTRAL,
    BTN_PRIMARY,
    FONT,
    LINE,
    MONO,
    NG_RED,
    PANEL,
    TXT_DIM,
    TXT_FAINT,
    WARN,
    dialog_footer,
    dialog_header,
    enable_button,
    load_camera,
    make_button,
    make_card,
    new_frame,
    open_dialog,
    save_camera,
)


def find_cameras(max_index: int = 6, skip: int = -1):
    """Indices that open *and* deliver a frame, with the sizes they deliver.

    A device that opens but never yields a frame is worse than no device at all —
    it looks configured and then fails mid-cycle — so opening is not enough to
    call a camera present. Each has "sizes", smallest first, and "width" and
    "height", its largest. Index `skip` is left out, for a camera in use.
    """
    found = []
    from ...vision import camera
    log = ["Camera scan %s, OpenCV %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), cv2.__version__),
           "Cameras Windows lists: %s" % (", ".join(_windows_cameras()) or "none")]
    for i in range(max_index):
        if i == skip:
            log.append("camera %d: skipped, in use by this dialog" % i)
            continue
        try:
            cam = camera.probe(i, log=log)
        except Exception as e:
            log.append("camera %d: failed - %s" % (i, e))
            cam = None
        if cam:
            cam["width"], cam["height"] = max(cam["sizes"], key=lambda s: s[0] * s[1])
            found.append(cam)
            try:
                save_device_sizes(i, cam["sizes"])
            except OSError:
                pass
    _write_scan_log(log)
    return found


def _windows_cameras():
    """The names of the cameras Windows has connected now, or [] if it can't say."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-PnpDevice -PresentOnly -Class Camera,Image -ErrorAction SilentlyContinue"
             " | ForEach-Object { $_.Status + ' ' + $_.FriendlyName }"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def _write_scan_log(lines):
    """Describe the last scan in logs/camera_scan.log, so a camera that isn't found on a
    machine can be looked into from what was tried there."""
    path = os.path.join(folder(), "logs", "camera_scan.log")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _cam_label(cam: dict) -> str:
    """How a found camera reads in the list of devices."""
    if cam.get("saved"):
        return "Camera %d  (set up, %dx%d)" % (cam["index"], cam["width"], cam["height"])
    return "Camera %d  (up to %dx%d)" % (cam["index"], cam["width"], cam["height"])


def open_camera_dialog(parent, source, title, picture=False):
    """Pick and verify a camera. Returns True if the config changed.

    `source` names the camera, "cam1" or "cam2". With `picture`, a camera that has picture
    controls gets them here, and the Test console's cameras open with them.
    """
    from ...vision import camera

    cam = load_camera(source)

    win = open_dialog(parent, "Camera Configuration", 820, 580)
    dialog_header(win, title, "The preview is the exact feed inspection will use.")

    alive = {"v": True}
    stream = {"s": None, "index": None}
    found = {"cams": []}
    changed = {"v": False}

    foot_in = dialog_footer(win)
    btn_save = make_button(foot_in, "Save", BTN_PRIMARY, pady=8)
    btn_save.pack(side="right")
    btn_cancel = make_button(foot_in, "Cancel", BTN_NEUTRAL, pady=8)
    btn_cancel.pack(side="right", padx=(0, 8))

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=14, pady=12)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)

    prev_wrap = tk.Frame(body, bg=LINE)
    prev_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    preview = RoiView(prev_wrap, editable=False)
    preview.pack(fill="both", expand=True, padx=1, pady=1)
    preview.set_placeholder("Scanning for cameras…")

    rail_scroll = ui.scrollable(body, bg=BG)
    rail_scroll.configure(width=290)
    rail_scroll.grid(row=0, column=1, sticky="ns")
    rail_scroll.grid_propagate(False)
    rail = rail_scroll.body

    card = make_card(rail, "Device")
    card.pack(fill="x")
    cb_body = card.body

    tk.Label(cb_body, text="Camera", bg=PANEL, fg=TXT_DIM, font=(FONT, 11),
             anchor="w").pack(fill="x")
    dev_var = tk.StringVar()
    cmb_dev = ttk.Combobox(cb_body, textvariable=dev_var, state="readonly",
                           values=["Scanning…"], font=(FONT, 11))
    cmb_dev.pack(fill="x", pady=(3, 10))

    tk.Label(cb_body, text="Resolution", bg=PANEL, fg=TXT_DIM, font=(FONT, 11),
             anchor="w").pack(fill="x")
    res_var = tk.StringVar()
    # The sizes the chosen camera delivers, once the scan has found them
    cmb_res = ttk.Combobox(cb_body, textvariable=res_var, state="readonly",
                           values=["%dx%d" % (cam["width"], cam["height"])],
                           font=(FONT, 11))
    cmb_res.pack(fill="x", pady=(3, 10))
    res_var.set("%dx%d" % (cam["width"], cam["height"]))

    tk.Label(cb_body, text="Reference images are captured at this resolution and "
                           "must keep matching it, so changing it later means "
                           "re-teaching every part.",
             bg=PANEL, fg=TXT_FAINT, font=(FONT, 10), wraplength=215,
             justify="left", anchor="w").pack(fill="x")
    # Past full HD the line PC's i3 slows down (see vision/config.py)
    res_warn = tk.Label(cb_body, text="", bg=PANEL, fg=WARN, font=(FONT, 10),
                        wraplength=215, justify="left", anchor="w")
    res_warn.pack(fill="x", pady=(4, 0))

    def _warn_size(*_a):
        try:
            w, h = [int(v) for v in res_var.get().split("x")]
        except ValueError:
            w = h = 0
        res_warn.config(text="" if w * h <= BASE_WIDTH * BASE_HEIGHT else
                        "Larger than 1920x1080: the camera runs at 15 fps and "
                        "each frame takes the line PC longer to judge, so a "
                        "stripe check can take several times as long. Noise "
                        "reduction is off at this size. Try a part on the "
                        "line before relying on it.")

    res_var.trace_add("write", _warn_size)
    _warn_size()

    btn_rescan = make_button(cb_body, "Re-scan", BTN_NEUTRAL, pady=5)
    btn_rescan.pack(fill="x", pady=(10, 0))

    # The camera's own saturation, exposure and white balance (see
    # vision/config.py), tried out on the live preview. The device
    # keeps what is set after it closes, so a cancel puts the old ones back.
    tuned = picture and source in TUNED_SOURCES
    saved_controls = load_picture_controls(source) if tuned else {}
    # "shown" once the sliders start from what the camera has; "kept" on Save
    pic = {"touched": False, "shown": False, "kept": False, "ranged": None}
    sat_var = tk.DoubleVar(value=saved_controls.get("saturation") or 128)
    sharp_var = tk.DoubleVar(value=saved_controls.get("sharpness") or 50)
    # Frames averaged against noise, from the slider's steps
    nr_levels = (None, 2, 4, 8)
    nr_names = ("Off", "Low", "Medium", "High")
    nr_saved = saved_controls.get("noise_reduction")
    nr_var = tk.DoubleVar(value=min(range(len(nr_levels)), key=lambda i: abs(
        (nr_levels[i] or 1) - (nr_saved or 1))))
    exp_auto = tk.BooleanVar(value=saved_controls.get("exposure") is None)
    exp_var = tk.DoubleVar(value=saved_controls.get("exposure") or -6)
    wb_auto = tk.BooleanVar(value=saved_controls.get("white_balance") is None)
    wb_var = tk.DoubleVar(value=saved_controls.get("white_balance") or 4600)
    focus_auto = tk.BooleanVar(value=saved_controls.get("focus") is None)
    focus_var = tk.DoubleVar(value=saved_controls.get("focus") or 0)
    pic_rows = {}

    def _controls_now():
        return {"saturation": round(sat_var.get()) if pic["shown"] else None,
                "sharpness": round(sharp_var.get()) if pic["shown"] else None,
                "noise_reduction": nr_levels[round(nr_var.get())],
                "exposure": None if exp_auto.get() else round(exp_var.get()),
                "white_balance": None if wb_auto.get() else round(wb_var.get() / 100) * 100,
                "focus": None if focus_auto.get() else round(focus_var.get())}

    def _show_controls():
        c = _controls_now()
        pic_rows["saturation"][0].config(text="%d" % round(sat_var.get()))
        pic_rows["sharpness"][0].config(text="%d" % round(sharp_var.get()))
        pic_rows["noise_reduction"][0].config(text=nr_names[round(nr_var.get())])
        e = c["exposure"]
        pic_rows["exposure"][0].config(
            text="Auto" if e is None else ("1/%d s" % 2 ** -e if e < 0 else "%d s" % 2 ** e))
        wb = c["white_balance"]
        pic_rows["white_balance"][0].config(text="Auto" if wb is None else "%d K" % wb)
        f = c["focus"]
        pic_rows["focus"][0].config(text="Auto" if f is None else "%d" % f)
        for name, auto in (("exposure", exp_auto), ("white_balance", wb_auto),
                           ("focus", focus_auto)):
            pic_rows[name][1].state(["disabled" if auto.get() else "!disabled"])

    def _on_picture(*_a):
        pic["touched"] = True
        _show_controls()
        if stream["s"] is not None:
            stream["s"].set_controls(_controls_now())

    ranged_vars = (("saturation", sat_var), ("sharpness", sharp_var))

    def _fit_ranges(s):
        """Fit the saturation and sharpness sliders to the camera's ranges,
        once found: a camera refuses a value past its top and keeps the one
        it had, so a 0-255 slider on a 0-100 camera did nothing past 100."""
        if pic["ranged"] is not s:
            pic["ranged"] = s
            for name, _var in ranged_vars:
                s.find_range(name)
            return
        for name, var in ranged_vars:
            rng = s.control_range(name)
            if rng is None or float(pic_rows[name][1].cget("to")) == rng[1]:
                continue
            pic_rows[name][1].config(from_=rng[0], to=rng[1])
            var.set(min(max(var.get(), rng[0]), rng[1]))
            _show_controls()

    def _picture_from_camera(s):
        """Start the sliders from what the camera has, unless saved ones are."""
        seen = s.controls()
        if pic["shown"] or pic["touched"] or not seen:
            return
        pic["shown"] = True
        for name, var in ranged_vars:
            if saved_controls.get(name) is None and seen.get(name) is not None:
                var.set(seen[name])
        if saved_controls.get("exposure") is None and -13 <= seen.get("exposure", 1) <= 0:
            exp_var.set(seen["exposure"])
        if saved_controls.get("white_balance") is None and \
                2800 <= seen.get("white_balance", 0) <= 6500:
            wb_var.set(seen["white_balance"])
        if saved_controls.get("focus") is None and seen.get("focus", -1) >= 0:
            # Cameras count focus steps differently: most to 255, some further
            if seen["focus"] > 255:
                pic_rows["focus"][1].config(to=1023)
            focus_var.set(seen["focus"])
        _show_controls()

    if tuned:
        pc = make_card(rail, "Picture")
        pc.pack(fill="x", pady=(12, 0))
        pb = pc.body

        def _slider(name, label, var, lo, hi, auto_var=None):
            head = tk.Frame(pb, bg=PANEL)
            head.pack(fill="x")
            tk.Label(head, text=label, bg=PANEL, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
            value = tk.Label(head, text="", bg=PANEL, fg=ACCENT, font=(MONO, 11, "bold"))
            value.pack(side="right")
            if auto_var is not None:
                ttk.Checkbutton(head, text="Auto", variable=auto_var, command=_on_picture,
                                style="Card.TCheckbutton").pack(side="right", padx=(0, 8))
            scale = ttk.Scale(pb, style="Card.TScale", from_=lo, to=hi, orient="horizontal", variable=var,
                              command=_on_picture)
            scale.pack(fill="x", pady=(3, 10))
            pic_rows[name] = (value, scale)

        _slider("saturation", "Saturation", sat_var, 0, 255)
        _slider("sharpness", "Sharpness", sharp_var, 0, 255)
        _slider("noise_reduction", "Noise reduction", nr_var, 0, len(nr_levels) - 1)
        _slider("exposure", "Exposure", exp_var, -13, 0, exp_auto)
        _slider("white_balance", "White balance", wb_var, 2800, 6500, wb_auto)
        _slider("focus", "Focus", focus_var, 0, 255, focus_auto)
        _show_controls()
        tk.Label(pb, text="Raise saturation until the stripes look clearly coloured, "
                          "not further. Lower sharpness if edges have bright "
                          "halos or the picture looks grainy; raise noise "
                          "reduction if it still crawls with grain. Fix "
                          "exposure and white balance so the picture "
                          "doesn't change from part to part. If the picture is "
                          "blurred, set focus by hand on a part in the fixture, "
                          "zoomed in on its edges. Changes show in the "
                          "preview at once and are kept on Save; re-teach the parts "
                          "after changing them.",
                 bg=PANEL, fg=TXT_FAINT, font=(FONT, 10), wraplength=215,
                 justify="left", anchor="w").pack(fill="x")
        pic_seen = tk.Label(pb, text="", bg=PANEL, fg=TXT_DIM, font=(MONO, 9),
                            wraplength=215, justify="left", anchor="w")
        pic_seen.pack(fill="x", pady=(8, 0))

    status = tk.Label(rail, text="", bg=BG, fg=TXT_DIM, font=(FONT, 11),
                      wraplength=250, justify="left", anchor="w")
    status.pack(fill="x", pady=(12, 0))

    DISABLED = "Disabled (no vision capture)"

    def _stop_stream():
        if stream["s"] is not None:
            if pic["touched"] and not pic["kept"]:
                s = stream["s"]
                if s.index == cam["index"] and saved_controls:
                    s.set_controls({"focus": None, "noise_reduction": None,
                                    "sharpness": s.controls_at_open().get("sharpness"),
                                    **saved_controls})
                else:
                    at_open = s.controls_at_open()
                    s.set_controls({"saturation": at_open.get("saturation"),
                                    "sharpness": at_open.get("sharpness"),
                                    "exposure": None, "white_balance": None,
                                    "focus": None, "noise_reduction": None})
            try:
                stream["s"].release()
            except Exception:
                pass
            stream["s"] = None
            stream["index"] = None

    def _selected_index():
        label = dev_var.get()
        for c in found["cams"]:
            if label == _cam_label(c):
                return c["index"]
        return -1

    def _fit_sizes():
        """Offer the chosen camera's own sizes. The camera already set up
        keeps its size, as its parts were taught at it; another starts at
        1920x1080 where it offers it, else at its largest up to that."""
        idx = _selected_index()
        c = next((c for c in found["cams"] if c["index"] == idx), None)
        if c is None:
            return
        sizes = ["%dx%d" % s for s in c["sizes"]]
        saved = "%dx%d" % (cam["width"], cam["height"])
        cmb_res.config(values=sizes)
        if idx == cam["index"] and cam["enabled"] and saved in sizes:
            res_var.set(saved)
        else:
            base = [sz for sz in c["sizes"] if sz[0] * sz[1] <= BASE_WIDTH * BASE_HEIGHT]
            area = lambda sz: sz[0] * sz[1]
            res_var.set("%dx%d" % (max(base, key=area) if base else min(c["sizes"], key=area)))

    def _on_device_pick(*_a):
        _fit_sizes()
        _on_res_change()

    def _first_free(cams):
        """The first of `cams` no other camera is set up on, else the first."""
        mine = source
        taken = {load_camera_config(other)[0] for other in ("cam1", "cam2") if other != mine}
        return next((c for c in cams if c["index"] not in taken), cams[0])

    def _on_device_change(*_a):
        idx = _selected_index()
        _stop_stream()
        preview.set_image(None)
        if idx < 0:
            # Disabled picked: say so, and that cameras are there to choose
            n = len(found["cams"])
            if n:
                preview.set_placeholder("Camera disabled — vision will not run.\n\n"
                                        "%d camera(s) found: choose one in the Camera "
                                        "list." % n)
                status.config(text="%d camera(s) detected. Choose one in the Camera list, "
                                   "then Save." % n, fg=WARN)
            else:
                preview.set_placeholder("No camera detected.\n\n"
                                        "Check the USB connection and re-scan.")
            return
        w, h = [int(v) for v in res_var.get().split("x")]
        preview.set_placeholder("Opening camera %d…" % idx)
        status.config(text="", fg=TXT_DIM)
        stream["s"] = camera.acquire(idx, w, h)
        stream["index"] = idx
        if pic["touched"]:
            stream["s"].set_controls(_controls_now())

    def _on_res_change(*_a):
        _on_device_change()

    cmb_dev.bind("<<ComboboxSelected>>", _on_device_pick)
    cmb_res.bind("<<ComboboxSelected>>", _on_res_change)

    def _scan(keep_saved=False):
        """Look for the cameras and list them.

        Finding a camera's sizes takes up to 20 s, as each size it refuses
        means opening it afresh. With `keep_saved` the camera already set up
        is listed and shown at once, at its saved size, and only the other
        devices are looked for; Re-scan finds its other sizes as well.
        """
        saved = []
        if keep_saved:
            size = (cam["width"], cam["height"])
            # Its sizes from the last scan: it can't be scanned while its
            # preview runs
            sizes = load_device_sizes(cam["index"])
            if size not in sizes:
                sizes = sorted(sizes + [size], key=lambda s: s[0] * s[1])
            saved = [{"index": cam["index"], "sizes": sizes, "width": size[0],
                      "height": size[1], "saved": True}]
            found["cams"] = saved
            cmb_dev.config(values=[DISABLED, _cam_label(saved[0])], state="disabled")
            dev_var.set(_cam_label(saved[0]))
            _on_device_pick()
            status.config(text="Looking for other cameras…", fg=TXT_DIM)
        else:
            _stop_stream()
            preview.set_image(None)
            preview.set_placeholder("Scanning for cameras…")
            cmb_dev.config(values=["Scanning…"], state="disabled")
            dev_var.set("Scanning…")
        enable_button(btn_rescan, False)

        scan = {}

        def _work():
            others = []
            try:
                others = find_cameras(skip=cam["index"] if keep_saved else -1)
            finally:
                scan["cams"] = sorted(saved + others, key=lambda c: c["index"])

        def _wait():
            if not alive["v"]:
                return
            if "cams" not in scan:
                win.after(100, _wait)
                return
            _apply(scan["cams"])

        def _apply(cams):
            found["cams"] = cams
            labels = [DISABLED] + [_cam_label(c) for c in cams]
            cmb_dev.config(values=labels, state="readonly")
            pick = DISABLED
            for lab, c in zip(labels[1:], cams):
                if c["index"] == cam["index"] and cam["enabled"]:
                    pick = lab
            if pick == DISABLED and not cam["enabled"] and cams:
                # None set up yet: show a camera found, rather than leave
                # it hidden in the list; nothing is kept until Save
                pick = labels[1 + cams.index(_first_free(cams))]
            dev_var.set(pick)
            enable_button(btn_rescan, True)
            if not cams:
                preview.set_placeholder("No camera detected.\n\n"
                                        "Check the USB connection and re-scan.")
                status.config(text="Nothing responded on indexes 0–5. What was tried "
                                   "is in vision_data/logs/camera_scan.log.", fg=NG_RED)
            if keep_saved:
                status.config(
                    text="%d camera(s) detected." % len(cams)
                    + ("" if len(saved[0]["sizes"]) > 1 else
                       " Only the saved size is listed for camera %d: press "
                       "Re-scan to find every size it offers." % cam["index"]),
                    fg=TXT_DIM if len(saved[0]["sizes"]) > 1 else WARN)
                # The camera set up is still the one picked, and showing
                return
            _on_device_pick()
            if cams and _selected_index() >= 0:
                status.config(
                    text="%d camera(s) detected. Camera %d is shown%s." % (
                        len(cams), _selected_index(),
                        "" if cam["enabled"] else " — Save to use it"),
                    fg=TXT_DIM)

        threading.Thread(target=_work, daemon=True).start()
        _wait()

    btn_rescan.configure(command=_scan)

    drawn = {}      # which frame the live view drew last (see new_frame)
    def _tick():
        if not alive["v"]:
            return
        s = stream["s"]
        if s is not None:
            frame = new_frame(s, drawn)
            if frame is not None:
                preview.set_image(frame)
                preview.set_hint("%d x %d" % (frame.shape[1], frame.shape[0]))
                if tuned:
                    _picture_from_camera(s)
                    _fit_ranges(s)
                    # A camera may refuse or round a setting
                    seen = s.controls()
                    ranges = "".join(
                        "; %s range %d-%d" % ((name,) + s.control_range(name))
                        for name, _var in ranged_vars
                        if s.control_range(name) is not None)
                    pic_seen.config(text="Camera reports: " + ", ".join(
                        "%s %g" % (name.replace("_", " "), v) for name, v in seen.items())
                        + ranges)
            elif not s.is_alive():
                preview.set_image(None)
                preview.set_placeholder("Camera %d is not delivering frames."
                                        % stream["index"])
                status.config(text="The device opened but produced no video. It may be "
                                   "in use by another program.", fg=NG_RED)
                _stop_stream()
        try:
            win.after(60, _tick)
        except Exception:
            pass

    def _save():
        idx = _selected_index()
        w, h = [int(v) for v in res_var.get().split("x")]
        if idx >= 0 and stream["s"] is not None and stream["s"].latest() is None:
            if not confirm(
                    "No Preview",
                    "No frames have arrived from camera %d yet.\n\nSave anyway?" % idx,
                    parent=win):
                return
        try:
            save_camera(idx, w, h, idx >= 0, source)
            if tuned and idx >= 0 and pic["touched"]:
                save_picture_controls(source, _controls_now())
                pic["kept"] = True
        except OSError as e:
            messagebox.showerror("Camera", "Could not save the camera:\n\n%s" % e,
                                 parent=win)
            return
        changed["v"] = True
        _close()

    def _close():
        alive["v"] = False
        _stop_stream()
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()

    btn_save.configure(command=_save)
    btn_cancel.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())

    _scan(keep_saved=cam["enabled"])
    _tick()
    parent.wait_window(win)
    return changed["v"]
