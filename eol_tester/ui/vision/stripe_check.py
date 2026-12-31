"""Teaching and testing the stripe check."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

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
    OK_GREEN,
    PANEL,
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


def open_stripe_teach(parent, check, part_number=None):
    """Teach or re-teach one part's stripes on `check`'s camera (a
    stripe_check.StripeCheck). Returns the saved part number, or None."""
    from ...vision import camera
    from ...vision.stripes import stripe_check

    cam = load_camera(check.source)
    existing_parts = set(check.taught_parts())
    reteach = part_number is not None
    previous = check.load_model(part_number) if reteach else None
    cam_name = check.name.lower()       # "camera 2"

    def _as_box(rect):
        # A saved group's boxes are (x, y, w, h)
        return None if rect is None else dict(zip(("x", "y", "width", "height"), rect))

    win = open_dialog(parent, "Teach Stripes", 1120, 720)
    dialog_header(
        win,
        "Re-teach stripes — “%s”" % part_number if reteach else "Teach Stripes",
        "Capture a good part on %s, then draw each group's cable ROI and stripes ROI."
        % cam_name)

    alive = {"v": True}
    live = {"on": False}
    stream = {"s": None}
    # The frame being taught from
    state = {"frame": None, "label": "", "loading": False}

    def _new_group(roi=None, area=None, body=None, colour=None, count=None):
        # "area" is the cable ROI and "roi" the stripes ROI inside it;
        # "body", "colour" and "count" are what the check will expect, kept
        # when an ROI is redrawn. The colours are only ever the operator's
        # choice, never filled in from what the camera sees. "model" and
        # "outlines" are what was read from the ROIs
        return {"roi": roi, "area": area, "body": body, "colour": colour,
                "count": count, "model": None, "outlines": [], "error": None}

    groups = [_new_group()]
    # The group being filled in, or None when none is
    active = {"i": 0}
    # What dragging on the picture draws for that group: "area" (the cable
    # ROI) or "box" (the stripes ROI)
    draw = {"mode": "area"}
    result = {"saved": None}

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

    # ── Left: image view + view toolbar ────────────────────────────────────
    left = tk.Frame(body, bg=BG)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    left.rowconfigure(0, weight=1)
    left.columnconfigure(0, weight=1)

    view_wrap = tk.Frame(left, bg=LINE)
    view_wrap.grid(row=0, column=0, sticky="nsew")
    # Zoomable: stripes are often only a few pixels wide in the frame, too
    # small to box accurately at the size that fits the whole picture
    # Shown as captured: the stripes are judged on the colours as they are
    view = RoiView(view_wrap, on_change=lambda r, final: _roi_changed(r, final),
                   zoomable=True, on_zoom=lambda z: _paint_zoom())
    # What to do next, in words, right above where it is done
    banner = tk.Label(view_wrap, text="", bg=ui.SUBTLE, fg=TXT, anchor="w",
                      font=(FONT, 13, "bold"), padx=12, pady=8)
    banner.pack(fill="x", padx=1, pady=(1, 0))
    view.pack(fill="both", expand=True, padx=1, pady=1)

    view_bar = tk.Frame(left, bg=BG)
    view_bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
    btn_capture = make_button(view_bar, "Capture Frame", BTN_SUCCESS)
    btn_live = make_button(view_bar, "Live View", BTN_NEUTRAL)
    btn_import = make_button(view_bar, "Import Image…", BTN_NEUTRAL)

    zoom_bar = tk.Frame(left, bg=BG)
    zoom_bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))
    tk.Label(zoom_bar, text="Zoom", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(side="left")
    btn_zoom_out = make_button(zoom_bar, "−", BTN_NEUTRAL, width=3, pady=2,
                        command=lambda: view.zoom_by(1 / RoiView.ZOOM_STEP))
    btn_zoom_out.pack(side="left", padx=(8, 0))
    zoom_lbl = tk.Label(zoom_bar, text="1.0×", bg=BG, fg=TXT, width=6,
                        font=(MONO, 11, "bold"))
    zoom_lbl.pack(side="left", padx=4)
    btn_zoom_in = make_button(zoom_bar, "+", BTN_NEUTRAL, width=3, pady=2,
                       command=lambda: view.zoom_by(RoiView.ZOOM_STEP))
    btn_zoom_in.pack(side="left")
    btn_zoom_fit = make_button(zoom_bar, "Fit", BTN_NEUTRAL, pady=2, command=lambda: view.zoom_fit())
    btn_zoom_fit.pack(side="left", padx=(8, 0))
    smooth_check(zoom_bar, view).pack(side="left", padx=(12, 0))
    frame_lbl = tk.Label(zoom_bar, text="", bg=BG, fg=TXT_DIM, font=(MONO, 11))
    frame_lbl.pack(side="right")

    def _paint_zoom():
        z = view.get_zoom()
        # Relative to the whole picture fitted in the view, not camera pixels
        zoom_lbl.config(text="%.1f×" % z)
        enable_button(btn_zoom_out, z > 1.0)
        enable_button(btn_zoom_in, z < RoiView.MAX_ZOOM)
        enable_button(btn_zoom_fit, z > 1.0)

    # ── Right: steps ───────────────────────────────────────────────────────
    # Scrolls, so the colour and count stay reachable on a short screen
    rail_scroll = ui.scrollable(body, bg=BG)
    rail_scroll.configure(width=340)
    rail_scroll.grid(row=0, column=1, sticky="ns")
    rail_scroll.grid_propagate(False)
    rail = rail_scroll.body

    def _note(parent_, text, fg=TXT_FAINT):
        lbl = tk.Label(parent_, text=text, bg=BG, fg=fg, font=(FONT, 10),
                       wraplength=270, justify="left", anchor="w")
        lbl.pack(fill="x")
        return lbl

    s1, b1 = add_step(rail, 1, "Part number")
    # Fetched on a thread: it can take as long as the database's connect
    # timeout, and the window would not answer meanwhile
    ent_pno = PartNumberField(s1, None, loading=True)
    ent_pno.pack(fill="x", ipady=5)
    pno_note = _note(s1, "")
    master_note = _note(s1, "Loading part numbers from the part list…")

    def _master_loaded(master_parts):
        if not alive["v"]:
            return
        if master_parts is None:
            master_note.config(text="Could not reach the part list — a typed value "
                                    "won't be checked against it.", fg=WARN)
        else:
            master_note.pack_forget()
        _refresh_gates()

    if reteach:
        ent_pno.set(part_number)
        ent_pno.lock()
        pno_note.config(text="Saving replaces this part's stripe check.", fg=WARN)
    else:
        ent_pno.focus_set()

    s2, b2 = add_step(rail, 2, "Good part")
    _note(s2, "Put a good part in the fixture and capture it, or import a photo "
              "taken by %s." % cam_name)
    frame_note = tk.Label(s2, text="", bg=BG, fg=TXT_DIM, font=(FONT, 11, "bold"),
                          anchor="w", justify="left", wraplength=270)
    frame_note.pack(fill="x", pady=(4, 0))

    s3, b3 = add_step(rail, 3, "Stripe groups")
    _note(s3, "A group is one band of stripes of one colour, such as 3 yellow. "
              "Add a group for each band on the part and fill each one in. The "
              "cable must lie in the same place on every part, give or take a little.")
    group_rows = tk.Frame(s3, bg=BG)
    group_rows.pack(fill="x", pady=(6, 0))
    btn_add_grp = make_button(s3, "+ Add Group", BTN_NEUTRAL, pady=3,
                       command=lambda: _add_group())
    btn_add_grp.pack(anchor="w", pady=(6, 0))

    s4, b4 = add_step(rail, 4, "Group")
    # add_step doesn't hand back its title; it is the second thing in its head
    s4_title = s4.master.winfo_children()[0].winfo_children()[1]
    idle_note = _note(s4, "")

    editor = tk.Frame(s4, bg=BG)

    def _sub_head(text):
        tk.Label(editor, text=text, bg=BG, fg=TXT, font=(FONT, 11, "bold"),
                 anchor="w").pack(fill="x", pady=(8, 2))

    _sub_head("A   Cable ROI")
    area_note = _note(editor, "")
    btn_area = make_button(editor, "Redraw Cable ROI", BTN_NEUTRAL, pady=3,
                    command=lambda: _set_mode("area"))
    btn_area.pack(anchor="w", pady=(4, 0))

    _sub_head("B   Stripes ROI")
    box_note = _note(editor, "")
    btn_box = make_button(editor, "Redraw Stripes ROI", BTN_NEUTRAL, pady=3,
                   command=lambda: _set_mode("box"))
    btn_box.pack(anchor="w", pady=(4, 0))

    _sub_head("C   What the check expects")
    found_lbl = tk.Label(editor, text="—", bg=BG, fg=TXT_DIM, font=(FONT, 18, "bold"),
                         anchor="w")
    found_lbl.pack(fill="x")

    def _pick_row(label):
        row = tk.Frame(editor, bg=BG)
        row.pack(fill="x", pady=(4, 0))
        tk.Label(row, text=label, bg=BG, fg=TXT_DIM, font=(FONT, 11),
                 width=7, anchor="w").pack(side="left")
        return row

    body_var = tk.StringVar()
    cmb_body = ttk.Combobox(_pick_row("Cable"), textvariable=body_var, state="readonly",
                            values=list(stripe_check.CABLE_COLOURS), width=12,
                            font=(FONT, 11))
    cmb_body.pack(side="left")
    pick_row = _pick_row("Stripes")
    colour_var = tk.StringVar()
    cmb_colour = ttk.Combobox(pick_row, textvariable=colour_var, state="readonly",
                              values=list(stripe_check.COLOURS), width=12,
                              font=(FONT, 11))
    cmb_colour.pack(side="left")
    tk.Label(pick_row, text="×", bg=BG, fg=TXT_DIM, font=(FONT, 11)).pack(
        side="left", padx=(8, 6))
    count_var = tk.StringVar()
    spn_count = ttk.Spinbox(pick_row, from_=1, to=9, width=4, textvariable=count_var,
                            font=(FONT, 11), state="readonly")
    spn_count.pack(side="left")
    count_note = _note(editor, "")
    found_note = _note(editor, "")

    btn_done = make_button(editor, "Done With This Group", BTN_PRIMARY, pady=5,
                    command=lambda: _done_group())
    btn_done.pack(fill="x", pady=(14, 0))

    # ── Behaviour ──────────────────────────────────────────────────────────

    BOX_INK = ui.ACCENT_FILL
    AREA_INK = "#1E78C8"

    def _group():
        i = active["i"]
        return groups[i] if i is not None else None

    def _ready(g):
        return (g["model"] is not None and g["count"] == g["model"]["count"]
                and bool(g["body"]) and bool(g["colour"]))

    def _what(g):
        return "%s × %d on %s" % (g["colour"] or "?", g["count"] or g["model"]["count"],
                                  g["body"] or "?")

    def _seen(g):
        """What the part shows, e.g. "yellow × 3 on grey"."""
        m = g["model"]
        return "%s × %d on %s" % (m["seen_colour"], m["count"], m["seen_body"])

    def _differs(g):
        """The colours chosen that the part doesn't show, as
        [(what, chosen, seen)], e.g. [("stripes", "black", "yellow")]."""
        m = g["model"]
        return [(what, g[key], m["seen_" + key])
                for what, key in (("cable", "body"), ("stripes", "colour"))
                if g[key] and g[key] != m["seen_" + key]]

    def _status(g):
        """(text, colour) saying how far a group has got."""
        if g["area"] is None:
            return "cable ROI not drawn yet", WARN
        if g["roi"] is None:
            return "stripes ROI not drawn yet", WARN
        if g["model"] is None:
            return g["error"] or "no stripes read", WARN
        if not g["body"] or not g["colour"]:
            return _what(g) + "  ·  choose the colours", WARN
        if not _ready(g):
            return _what(g) + "  ·  count doesn't match", WARN
        if _differs(g):
            return _what(g) + "  ·  the part shows " + _seen(g), WARN
        return _what(g), OK_GREEN

    def _count():
        try:
            return int(count_var.get())
        except ValueError:
            return None

    def _gates():
        return {
            "Part number": bool(ent_pno.get().strip()),
            "Good part": state["frame"] is not None,
            "ROIs": all(g["roi"] is not None and g["area"] is not None for g in groups),
            "Groups ready": all(_ready(g) for g in groups),
        }

    def _refresh_gates(*_a):
        gates = _gates()
        checklist.config(text="   ".join(
            ("✓ " if ok else "○ ") + name for name, ok in gates.items()))
        enable_button(btn_save, all(gates.values()))
        for badge, ok in zip((b1, b2, b3, b4), gates.values()):
            badge.config(bg=OK_GREEN if ok else ui.SUBTLE,
                         fg=ui.TEXT_ON_DARK if ok else TXT)
        if not reteach:
            pno = ent_pno.get().strip()
            if pno and pno in existing_parts:
                pno_note.config(text="“%s” already has a stripe check — saving "
                                     "replaces it." % pno, fg=WARN)
            else:
                pno_note.config(text="", fg=TXT_FAINT)

    def _paint_groups():
        for w_ in group_rows.winfo_children():
            w_.destroy()
        for n, g in enumerate(groups, start=1):
            editing = n - 1 == active["i"]
            row = tk.Frame(group_rows, bg=PANEL if editing else BG,
                           highlightthickness=1,
                           highlightbackground=ui.ACCENT_FILL if editing else LINE)
            row.pack(fill="x", pady=(0, 4))
            text_col = tk.Frame(row, bg=row["bg"])
            text_col.pack(side="left", fill="x", expand=True, padx=8, pady=4)
            tk.Label(text_col, text="Group %d%s" % (n, "  (editing)" if editing else ""),
                     bg=row["bg"], fg=TXT, font=(FONT, 11, "bold"),
                     anchor="w").pack(fill="x")
            status, ink = _status(g)
            tk.Label(text_col, text=("✓ " if _ready(g) else "") + status, bg=row["bg"],
                     fg=ink, font=(FONT, 10), anchor="w", justify="left",
                     wraplength=170).pack(fill="x")
            if len(groups) > 1:
                make_button(row, "Remove", BTN_NEUTRAL, pady=2,
                     command=lambda i=n - 1: _remove_group(i)).pack(side="right", padx=(0, 6))
            if not editing:
                make_button(row, "Edit", BTN_NEUTRAL, pady=2,
                     command=lambda i=n - 1: _edit_group(i)).pack(side="right", padx=(0, 4))

    def _paint_editor():
        g = _group()
        if g is None:
            editor.pack_forget()
            s4_title.config(text="Group")
            idle_note.pack(fill="x")
            idle_note.config(
                text="Every group is ready. Save, or add another group." if
                all(_ready(x) for x in groups) else
                "Click Edit on a group that isn't ready.",
                fg=OK_GREEN if all(_ready(x) for x in groups) else WARN)
            return
        idle_note.pack_forget()
        editor.pack(fill="x")
        s4_title.config(text="Group %d" % (active["i"] + 1))

        if g["area"] is None:
            area_note.config(text="Drag a box along the cable over everywhere this group's "
                                  "stripes can be, clear of clamps, with some of the bench "
                                  "above and below it. The cable must run along its long "
                                  "side.", fg=TXT_FAINT)
        else:
            area_note.config(text="Cable ROI %d × %d px. Only the cable inside it is "
                                  "looked at. Drag its edges on the picture to adjust it."
                                  % (g["area"]["width"], g["area"]["height"]),
                             fg=TXT_FAINT)
        if g["roi"] is None:
            box_note.config(text="Inside the cable ROI, drag a box round this group's "
                                 "stripes, with a little cable either side.", fg=TXT_FAINT)
        else:
            box_note.config(text="Stripes ROI %d × %d px. The box widens if the end stripes "
                                 "need more plain cable. Drag its edges to adjust it."
                                 % (g["roi"]["width"], g["roi"]["height"]),
                            fg=TXT_FAINT)

        model = g["model"]
        state["loading"] = True
        body_var.set(g["body"] or "")
        colour_var.set(g["colour"] or "")
        if model is not None:
            count_var.set(str(g["count"] or model["count"]))
            differs = _differs(g)
            found_lbl.config(text="%s × %d" % (g["colour"] or "?", model["count"]),
                             fg=WARN if differs else OK_GREEN)
            unchosen = [what for what, key in (("cable", "body"), ("stripe", "colour"))
                        if not g[key]]
            if differs:
                found_note.config(
                    text=" ".join("The %s look%s %s, not %s." % (
                        what, "" if what == "stripes" else "s", seen, chosen)
                        for what, chosen, seen in differs) +
                    " Check the colour chosen; the check keeps it.", fg=WARN)
            elif unchosen:
                found_note.config(
                    text="Choose the %s colour. The camera sees %s; the check is "
                         "taught the shade this part shows."
                         % (" and ".join(unchosen), _seen(g)), fg=WARN)
            else:
                found_note.config(
                    text="Each stripe is about %.0f px wide; the group is %.0f px long. "
                         "If a colour is named wrongly, correct it here."
                         % (model["stripe_width"], model["span"]), fg=TXT_FAINT)
        else:
            count_var.set("")
            found_lbl.config(text="—", fg=TXT_DIM)
            found_note.config(text=g["error"] or "", fg=WARN)
        state["loading"] = False
        _check_count()

        enable_button(btn_area, draw["mode"] != "area")
        enable_button(btn_box, g["area"] is not None and draw["mode"] != "box")
        enable_button(btn_done, _ready(g))

    def _paint_banner():
        g = _group()
        n = (active["i"] or 0) + 1
        if capturing["on"]:
            text, fill = "Capturing the good part…", ui.SUBTLE
        elif live["on"]:
            text, fill = "Live view — put a good part in the fixture and press Capture Frame", ui.SUBTLE
        elif state["frame"] is None:
            text, fill = "Capture a good part, or import a photo of one", ui.SUBTLE
        elif reading["on"]:
            text, fill = "Reading the stripes…", ui.SUBTLE
        elif g is None:
            if all(_ready(x) for x in groups):
                text, fill = "Every group is ready — press Save", ui.SUCCESS_SOFT
            else:
                text, fill = "Click Edit on the group that isn't ready", ui.WARNING_SOFT
        elif draw["mode"] == "area" and g["area"] is None:
            text, fill = "GROUP %d — draw the cable ROI along the cable" % n, ui.WARNING_SOFT
        elif draw["mode"] == "box" and g["roi"] is None:
            text, fill = "GROUP %d — draw the stripes ROI round its stripes" % n, ui.WARNING_SOFT
        elif g["model"] is None:
            text, fill = "GROUP %d — %s" % (n, g["error"] or "no stripes found"), ui.DANGER_SOFT
        elif not g["body"] or not g["colour"]:
            text, fill = "GROUP %d — %d stripes found. Choose the colours (C)." % (
                n, g["model"]["count"]), ui.WARNING_SOFT
        elif not _ready(g):
            text, fill = "GROUP %d — %d stripes found, %s expected" % (
                n, g["model"]["count"], g["count"]), ui.DANGER_SOFT
        elif _differs(g):
            text, fill = ("GROUP %d — %s found, but %s is chosen. Check the colours (C)."
                          % (n, _seen(g), _what(g)), ui.DANGER_SOFT)
        else:
            text, fill = ("GROUP %d — %s found. Press Done, or adjust the %s ROI."
                          % (n, _seen(g), "stripes" if draw["mode"] == "box" else "cable"),
                          ui.SUCCESS_SOFT)
        banner.config(text=text, bg=fill)

    def _show_frame():
        """The taught frame: the ROI being drawn, everything else dashed and
        labelled, and every group's stripes outlined."""
        if state["frame"] is None or live["on"]:
            return
        view.set_image(state["frame"])
        g = _group()
        editing_key = "roi" if draw["mode"] == "box" else "area"
        view.set_editable(g is not None)
        view.set_accent(BOX_INK if draw["mode"] == "box" else AREA_INK)
        view.set_roi(g[editing_key] if g is not None else None, notify=False)
        frames = []
        for n, other in enumerate(groups, start=1):
            for key, ink, name in (("area", AREA_INK, "cable ROI"),
                                   ("roi", BOX_INK, "stripes ROI")):
                if other[key] and not (other is g and key == editing_key):
                    frames.append((other[key], ink, "G%d %s" % (n, name)))
        view.set_frames(frames)
        view.set_outlines([o for other in groups for o in other["outlines"]])
        view.set_hint("Scroll to zoom  ·  right-drag to move")

    def _read(frame, g):
        """What reading group `g` inside its ROIs gives, as saving would:
        {"model", "outlines", "error", "count"}. Touches no widget, so it
        can run on a thread."""
        out = {"model": None, "outlines": [], "error": None, "count": g["count"]}
        if frame is None or g["roi"] is None or g["area"] is None:
            return out
        try:
            out["model"], out["outlines"] = check.read_group(
                frame, g["roi"], g["area"], body=g["body"], colour=g["colour"])
        except ValueError as e:
            out["error"] = str(e)
            return out
        # The colours are left to the operator; only the count is filled in
        out["roi"] = out["model"]["roi"]
        out["count"] = g["count"] or out["model"]["count"]
        return out

    # Reading stripes on a 4K frame takes over a second a group, so it is
    # done on a thread and the window keeps answering. A newer read
    # supersedes one still running.
    reading = {"on": False, "gen": 0}

    def _analyse_async(targets, then=None):
        """Read `targets`, groups, afresh from the frame, then call `then`."""
        reading["gen"] += 1
        gen = reading["gen"]
        frame = state["frame"]
        jobs = [(g, dict(g)) for g in targets]
        for g in targets:
            # Not ready, so Save stays off, until read from this frame
            g["model"], g["outlines"], g["error"] = None, [], None
        out = {}

        def _work():
            try:
                out["res"] = [_read(frame, snap) for _g, snap in jobs]
            except Exception as e:
                out["res"] = [{"model": None, "outlines": [], "count": snap["count"],
                               "error": "%s: %s" % (type(e).__name__, e)}
                              for _g, snap in jobs]

        def _wait():
            if not alive["v"] or reading["gen"] != gen:
                return
            if "res" not in out:
                win.after(50, _wait)
                return
            reading["on"] = False
            win.config(cursor="")
            for (g, _snap), res in zip(jobs, out["res"]):
                g.update(res)
            if then is not None:
                then()
            _refresh_all()

        reading["on"] = True
        win.config(cursor="watch")
        threading.Thread(target=_work, daemon=True).start()
        _refresh_all()
        win.after(50, _wait)

    def _refresh_all():
        _paint_groups()
        _paint_editor()
        _paint_banner()
        _show_frame()
        _refresh_gates()

    def _check_count(*_a):
        g = _group()
        if g is None:
            return
        model = g["model"]
        n = _count()
        if not state["loading"] and model is not None and n is not None and n != g["count"]:
            g["count"] = n
            enable_button(btn_done, _ready(g))
            _paint_groups()
            _paint_banner()
            _refresh_gates()
        if model is not None and n is not None and n != model["count"]:
            count_note.config(
                text="%d were found, but the check would expect %d, so every good part "
                     "would fail. Check the ROIs and the lighting; stripes that touch "
                     "can't be told apart." % (model["count"], n),
                fg=WARN)
        else:
            count_note.config(text="", fg=TXT_FAINT)

    def _roi_changed(roi, final=True):
        g = _group()
        if g is None:
            return
        g["roi" if draw["mode"] == "box" else "area"] = roi
        if final:
            # Cable ROI drawn: on to the stripes ROI inside it
            if draw["mode"] == "area" and roi is not None and g["roi"] is None:
                draw["mode"] = "box"
            # Counted afresh from the new ROIs
            g["count"] = None
            _analyse_async([g])

    def _set_mode(mode):
        draw["mode"] = mode
        _refresh_all()

    def _scroll_to(step_body):
        """Scroll the rail so a step's heading is at the top of it."""
        canvas = rail_scroll.winfo_children()[0]
        win.update_idletasks()
        height = rail.winfo_height()
        if height > 0:
            top = step_body.master.winfo_rooty() - rail.winfo_rooty()
            canvas.yview_moveto(max(0.0, top - 4) / height)

    def _first_unready():
        for i, g in enumerate(groups):
            if not _ready(g):
                return i
        return None

    def _start_mode(g):
        """The cable ROI first, then the stripes ROI."""
        return "area" if g is None or g["area"] is None else "box"

    def _edit_group(i):
        active["i"] = i
        draw["mode"] = _start_mode(groups[i])
        _refresh_all()
        # The group's controls, not the steps already done
        _scroll_to(s4)

    def _done_group():
        active["i"] = _first_unready()
        draw["mode"] = _start_mode(_group())
        _refresh_all()
        # Back to the list of groups, with Add Group and the next to do
        _scroll_to(s3 if active["i"] is None else s4)

    def _add_group():
        groups.append(_new_group())
        _edit_group(len(groups) - 1)

    def _remove_group(i):
        if len(groups) > 1 and messagebox.askyesno(
                "Remove Group", "Remove group %d?" % (i + 1), parent=win):
            groups.pop(i)
            if active["i"] is not None:
                active["i"] = None if active["i"] == i else \
                    active["i"] - (1 if active["i"] > i else 0)
            _refresh_all()

    def _on_colour(event=None):
        g = _group()
        if g is None:
            return
        for key, var in (("body", body_var), ("colour", colour_var)):
            g[key] = var.get() or None
        _refresh_all()

    def _set_live(on):
        live["on"] = on and stream["s"] is not None
        if live["on"]:
            view.set_editable(False)
            view.set_hint("")
            # They belong to the captured frame
            view.set_outlines([])
            view.set_frames([])
            view.set_roi(None, notify=False)
            frame_lbl.config(text="LIVE  ·  camera %d" % cam["index"])
        _refresh_all()
        _paint_buttons()

    def _paint_buttons():
        has_cam = stream["s"] is not None
        for b in (btn_capture, btn_live, btn_import):
            b.pack_forget()
        if has_cam:
            btn_capture.pack(side="left")
            btn_live.pack(side="left", padx=(8, 0))
            enable_button(btn_live, not live["on"])
            btn_import.pack(side="left", padx=(8, 0))
        else:
            btn_import.pack(side="left")

    def _use_frame(img, label, frames=None):
        # `frames` are all the pictures taken for this capture; the ROIs are
        # drawn on the first, and every one of them is taught from
        size_was = None if state["frame"] is None else state["frame"].shape[:2]
        state["frame"], state["label"] = img, label
        state["frames"] = frames or [img]
        live["on"] = False
        # Keep the boxes across captures of the same size; on a re-teach
        # start from the groups the part was taught with
        if size_was is not None and size_was != img.shape[:2]:
            groups[:] = [_new_group()]
        reloaded = False
        if (all(g["roi"] is None for g in groups) and previous
                and previous.get("frame_size") == [img.shape[1], img.shape[0]]):
            # The colours are not carried over: the operator chooses them
            # again, so a colour named wrongly before is not taught again
            groups[:] = [_new_group(_as_box(g.get("inspection_region")), _as_box(g.get("roi")),
                                    count=g.get("stripe_count"))
                         for g in stripe_check.groups_of(previous)] or [_new_group()]
            reloaded = True
        # A re-teach opens on group 1, so its ROIs can be checked against the
        # new picture; otherwise on to the first group still to do, once read
        active["i"] = 0
        draw["mode"] = _start_mode(_group())

        def _read_done():
            if not reloaded:
                active["i"] = _first_unready()
                draw["mode"] = _start_mode(_group())
        _analyse_async(groups, _read_done)
        view.set_image(img, keep_roi=False)
        short = label if len(label) <= 24 else label[:21] + "…"
        frame_lbl.config(text="%s  ·  %d x %d" % (short, img.shape[1], img.shape[0]))
        frame_note.config(text="Captured (%s)" % short, fg=OK_GREEN)
        _set_live(False)
        _scroll_to(s3)

    capturing = {"on": False}

    def _capture():
        s = stream["s"]
        if s is None or capturing["on"]:
            return
        # Several frames in a row, as the marker app teaches from several
        # auto samples; waited for on a thread, so the window keeps answering
        got = {}

        def _work():
            try:
                got["frames"] = stripe_check.capture_frames(s)
            except Exception:
                got["frames"] = []

        def _wait():
            if not alive["v"]:
                return
            if "frames" not in got:
                win.after(50, _wait)
                return
            capturing["on"] = False
            win.config(cursor="")
            enable_button(btn_capture, True)
            frames = got["frames"]
            if not frames:
                _paint_banner()
                messagebox.showwarning("Capture", "No frame from %s yet." % cam_name,
                                       parent=win)
                return
            _use_frame(frames[0], "camera %d" % cam["index"], frames)

        capturing["on"] = True
        win.config(cursor="watch")
        enable_button(btn_capture, False)
        _paint_banner()
        threading.Thread(target=_work, daemon=True).start()
        win.after(50, _wait)

    def _import():
        path = filedialog.askopenfilename(
            parent=win, title="Select Image of a Good Part",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")])
        if not path:
            return
        img = read_image(path)
        if img is None:
            messagebox.showerror("Import", "Could not read that image file.", parent=win)
            return
        _use_frame(img, os.path.basename(path))

    def _save():
        pno = ent_pno.get().strip()
        if saving["on"] or not all(_gates().values()):
            return
        if not reteach and pno in existing_parts and not messagebox.askyesno(
                "Replace Stripe Check",
                "“%s” already has a stripe check.\n\nReplace it?" % pno, parent=win):
            return
        fh, fw = state["frame"].shape[:2]
        if cam["enabled"] and (fw, fh) != (cam["width"], cam["height"]):
            if not messagebox.askyesno(
                    "Resolution Mismatch",
                    f"This image is {fw}×{fh} but {cam_name} is set to "
                    f"{cam['width']}×{cam['height']}.\n\n"
                    "The check will refuse frames of a different size. Match the camera "
                    "size or re-teach the part before testing.\n\nSave anyway?", parent=win):
                return
        # Teaching on 4K frames takes seconds: done on a thread, so the
        # window keeps answering rather than Windows calling it not responding
        frames = state["frames"]
        recipe = [{"roi": g["roi"], "area": g["area"], "body": g["body"],
                   "colour": g["colour"], "count": g["count"]} for g in groups]
        outcome = {}

        def _work():
            try:
                check.teach(pno, frames, recipe)
                outcome["ok"] = True
            except (ValueError, OSError) as e:
                outcome["error"] = str(e)
            except Exception as e:
                outcome["error"] = "%s: %s" % (type(e).__name__, e)

        def _wait():
            if not outcome:
                win.after(100, _wait)
                return
            saving["on"] = False
            win.config(cursor="")
            if "error" in outcome:
                enable_button(btn_cancel, True)
                _refresh_all()
                messagebox.showerror("Save Failed", outcome["error"], parent=win)
                return
            result["saved"] = pno
            _close()

        saving["on"] = True
        enable_button(btn_save, False)
        enable_button(btn_cancel, False)
        win.config(cursor="watch")
        banner.config(text="Saving — teaching %d group(s) from %d frame(s)…"
                           % (len(groups), len(frames)), bg=ui.SUBTLE)
        threading.Thread(target=_work, daemon=True).start()
        win.after(100, _wait)

    saving = {"on": False}

    def _close():
        if saving["on"]:
            return      # the teach still running would save after a cancel
        alive["v"] = False
        if stream["s"] is not None:
            try:
                stream["s"].release()
            except Exception:
                pass
            stream["s"] = None
        try:
            win.grab_release()
        except Exception:
            pass
        # Hidden now, destroyed once the button pressed has finished its
        # click: the line PC crashed inside Tk destroying the window from
        # within Save's own click
        win.withdraw()
        win.after_idle(win.destroy)

    btn_capture.configure(command=_capture)
    btn_import.configure(command=_import)
    btn_live.configure(command=lambda: _set_live(True))
    btn_save.configure(command=_save)
    btn_cancel.configure(command=_close)
    cmb_body.bind("<<ComboboxSelected>>", _on_colour)
    cmb_colour.bind("<<ComboboxSelected>>", _on_colour)
    count_var.trace_add("write", _check_count)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    ent_pno.bind("<KeyRelease>", _refresh_gates)

    # ── Camera bring-up ────────────────────────────────────────────────────
    if cam["enabled"]:
        stream["s"] = camera.acquire(cam["index"], cam["width"], cam["height"])
        view.set_placeholder("Starting camera %d…" % cam["index"])
        _set_live(True)
    else:
        view.set_placeholder("%s is not configured\n\n"
                             "Import a photo of a good part, or set %s up first."
                             % (check.name, cam_name))
        _set_live(False)

    drawn = {}      # which frame the live view drew last (see new_frame)
    def _tick():
        if not alive["v"]:
            return
        s = stream["s"]
        if live["on"] and s is not None:
            frame = new_frame(s, drawn)
            if frame is not None:
                view.set_image(frame)
            elif not s.is_alive():
                live["on"] = False
                view.set_image(None)
                view.set_placeholder("Camera %d stopped responding" % cam["index"])
                frame_lbl.config(text="CAMERA UNAVAILABLE")
        try:
            win.after(60, _tick)
        except Exception:
            pass

    _paint_buttons()
    _paint_zoom()
    _refresh_all()
    _tick()
    ent_pno.load_in_background(win, _master_loaded)

    parent.wait_window(win)
    return result["saved"]


def open_stripe_test(parent, check, part_number):
    """Run the production stripe check on `check`'s camera, or on a still image."""
    from ...vision.stripes import stripe_check

    win = open_dialog(parent, "Stripe Test", 900, 660)
    dialog_header(win, "Stripe Test — %s" % part_number,
                   "Runs the same check the test cycle uses — on %s, or a "
                   "still image you supply." % check.name.lower())

    foot_in = dialog_footer(win)

    verdict = tk.Frame(win, bg=ui.SUBTLE, height=54)
    verdict.pack(fill="x")
    verdict.pack_propagate(False)
    verdict_lbl = tk.Label(verdict, text="RUNNING…", bg=ui.SUBTLE, fg=TXT_DIM,
                           font=(FONT, 22, "bold"))
    verdict_lbl.pack(side="left", padx=18)
    verdict_note = tk.Label(verdict, text="", bg=ui.SUBTLE, fg=TXT_DIM,
                            font=(FONT, 11), anchor="e", justify="right")
    verdict_note.pack(side="right", padx=18)

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=14, pady=12)
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)

    view_wrap = tk.Frame(body, bg=LINE)
    view_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    view = RoiView(view_wrap, editable=False)
    view.pack(fill="both", expand=True, padx=1, pady=1)
    view.set_placeholder("Capturing…")

    rail = tk.Frame(body, bg=BG, width=300)
    rail.grid(row=0, column=1, sticky="ns")
    rail.pack_propagate(False)

    metrics = make_card(rail, "Result")
    metrics.pack(fill="x")
    mb = metrics.body
    m_source = value_row(mb, "Source", check.name)
    m_expected = value_row(mb, "Expected", "—", mono=True)
    m_found = value_row(mb, "Found", "—", mono=True)
    # Several groups make these long, so they wrap rather than run off the card
    for value in (m_expected, m_found):
        value.config(wraplength=140, justify="left")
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
        # A good part reads PASS, as on the Test screen
        verdict_lbl.config(text="PASS" if result.judgement == "OK" else result.judgement,
                           fg=color)
        verdict_note.config(text=result.error or "Stripes match", fg=color)

        m_source.config(text=check.name if source["kind"] == "camera" else source["label"])
        model = check.load_model(part_number)
        # One group to a line
        m_expected.config(text=stripe_check.describe(model).replace(" + ", " +\n")
                          if model else "—", fg=TXT)
        m_found.config(text=result.seen.replace(" x", " × ").replace(" + ", " +\n")
                       if result.seen else "—", fg=color)
        m_time.config(text="%d ms" % result.processing_time_ms, fg=TXT)

        if result.frame is not None:
            view.set_image(result.frame)
            view.set_outlines(result.stripe_boxes)
            view.set_accent(color)
            view.set_roi(None, notify=False)
            # Each group's cable ROI, in its own verdict's colour
            several = len(result.groups) > 1
            view.set_frames([
                ({"x": g.region[0], "y": g.region[1], "width": g.region[2],
                  "height": g.region[3]},
                 VERDICT_INK[g.judgement],
                 ("G%d " % n if several else "") + g.seen.replace(" x", " × "))
                for n, g in enumerate(result.groups, start=1) if g.region])
            view.set_hint("Each group was judged in its own cable ROI")
        else:
            view.set_frames([])
            view.set_image(None)
            view.set_placeholder(result.error or "No frame captured")

        if result.judgement == "NG":
            hint.config(
                text="If this part is good, check the lighting and that %s sees "
                     "it from the same distance as when it was taught, then re-teach it "
                     "if it still fails." % check.name.lower(),
                fg=WARN)
        elif result.no_cable:
            hint.config(text="No cable was found in the fixture — place one and run again.",
                        fg=WARN)
        elif result.judgement == "ERROR":
            hint.config(text="The picture couldn't be judged reliably — fix the cause "
                             "above and run again. A part taught with the earlier stripe "
                             "check must be re-taught.",
                        fg=WARN)
        else:
            hint.config(text="", fg=TXT_DIM)

    def _pick_image():
        if source["kind"] == "image":
            # Already testing an image — the button toggles back to the camera.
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
