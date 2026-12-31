"""Teaching and testing the object check: is the right part in the fixture?"""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2

from ...vision.enhance import enhance
from . import style as ui
from .roi_view import RoiView
from .widgets import (
    ACCENT,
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
    VIEW_BG,
    WARN,
    add_step,
    dialog_footer,
    dialog_header,
    enable_button,
    fetch_master_parts,
    load_camera,
    make_button,
    make_card,
    new_frame,
    open_dialog,
    read_image,
    threshold_caption,
    to_photo,
    value_row,
)


MIN_REFS = 3
MAX_REFS = 12


def open_object_teach(parent, ctrl, part_number=None):
    """Teach or re-teach one part on ctrl's camera. Returns the saved part number, or None."""
    from ...vision import camera

    cam = load_camera(ctrl.source)
    existing_parts = set(ctrl.get_mapped_parts())
    reteach = part_number is not None
    # Re-teaching keeps whatever threshold the part was tuned to; only a brand
    # new part inherits the page default.
    info = ctrl.model_info(part_number) if reteach else None
    threshold = (info or {}).get("threshold", ctrl.default_threshold)

    win = open_dialog(parent, "Teach Part", 1120, 720)
    dialog_header(
        win,
        "Re-teach “%s”" % part_number if reteach else "Teach New Part",
        "Capture the good part a few times, then box it on every reference.")

    alive = {"v": True}
    refs = []                       # [{"img", "shown", "label", "thumb", "roi"}]
    sel = {"i": None}
    live = {"on": False}
    stream = {"s": None}
    ref_size = {"wh": None}

    # ── Footer: checklist + actions ────────────────────────────────────────
    # Packed before the body: the packer serves slaves in packing order, so a
    # body packed first claims the height it wants and leaves the footer with
    # the remainder — which collapsed these buttons to a sliver as soon as the
    # reference strip grew. Claiming the footer's space up front keeps them
    # whole no matter how many references are loaded.
    foot_in = dialog_footer(win)

    checklist = Checklist(foot_in)
    checklist.pack(side="left")

    btn_save = make_button(foot_in, "Save Dataset", BTN_SUCCESS, pady=8)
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
    view = RoiView(view_wrap, on_change=lambda r, final: _roi_changed(r, final),
                   enhanced=True)
    view.pack(fill="both", expand=True, padx=1, pady=1)

    view_bar = tk.Frame(left, bg=BG)
    view_bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
    frame_lbl = tk.Label(view_bar, text="", bg=BG, fg=TXT_DIM, font=(MONO, 11))
    frame_lbl.pack(side="right")
    btn_live = make_button(view_bar, "Live View", BTN_NEUTRAL)
    btn_capture = make_button(view_bar, "Capture Frame", BTN_SUCCESS)
    btn_import = make_button(view_bar, "Import Files…", BTN_NEUTRAL)

    # ── Right: steps ───────────────────────────────────────────────────────
    # Scrollable: at a full dozen references the thumbnail and crop strips are
    # taller than the window, and the crops are the one place an operator can
    # see that a box missed the part — they have to stay reachable.
    # 356 = the 34px step indent + a 4-wide thumbnail strip (304px) + the
    # scrollbar, so the fourth column isn't sliced off.
    rail_scroll = ui.scrollable(body, bg=BG)
    rail_scroll.configure(width=356)
    rail_scroll.grid(row=0, column=1, sticky="ns")
    rail_scroll.grid_propagate(False)
    rail = rail_scroll.body

    s1, b1 = add_step(rail, 1, "Part number")
    # Fetched on a thread: it can take as long as the database's connect
    # timeout, and the window would not answer meanwhile
    ent_pno = PartNumberField(s1, None, loading=True)
    ent_pno.pack(fill="x", ipady=5)
    pno_note = tk.Label(s1, text="", bg=BG, fg=TXT_FAINT, font=(FONT, 10),
                        anchor="w", wraplength=270, justify="left")
    pno_note.pack(fill="x", pady=(4, 0))
    master_note = tk.Label(s1, text="Loading part numbers from the part list…",
                           bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=270,
                           justify="left", anchor="w")
    master_note.pack(fill="x", pady=(2, 0))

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
        pno_note.config(text="Saving replaces the existing dataset for this part.",
                        fg=WARN)
    else:
        ent_pno.focus_set()

    s2, b2 = add_step(rail, 2, "Reference images")
    tk.Label(s2, text="Capture the same good part %d+ times — vary position and "
                      "lighting slightly, the way the line will." % MIN_REFS,
             bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=270,
             justify="left", anchor="w").pack(fill="x", pady=(0, 8))
    refs_count = tk.Label(s2, text="", bg=BG, fg=TXT_DIM, font=(FONT, 11, "bold"),
                          anchor="w")
    refs_count.pack(fill="x")
    thumbs = tk.Frame(s2, bg=BG)
    thumbs.pack(fill="x", pady=(6, 0))

    s3, b3 = add_step(rail, 3, "Target box")
    tk.Label(s3, text="Box the part on every reference. The box carries over to the "
                      "next image — click to drop it on the part there.",
             bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=270,
             justify="left", anchor="w").pack(fill="x", pady=(0, 8))
    roi_row = tk.Frame(s3, bg=BG)
    roi_row.pack(fill="x")
    roi_lbl = tk.Label(roi_row, text="Not drawn", bg=BG, fg=WARN,
                       font=(MONO, 12, "bold"), anchor="w")
    roi_lbl.pack(side="left")
    btn_clear_roi = make_button(roi_row, "Clear", BTN_NEUTRAL, pady=3,
                         command=lambda: view.clear_roi())
    btn_clear_roi.pack(side="right")

    lock_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(s3, text="Same size on every reference", variable=lock_var, style="Page.TCheckbutton",
                    command=lambda: _apply_lock()).pack(fill="x", pady=(8, 0))
    tk.Label(s3, text="Matching is not scale-invariant, so crops of different sizes "
                      "are not directly comparable. Unlock only if the part changes "
                      "size between references.",
             bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=270,
             justify="left", anchor="w").pack(fill="x", pady=(2, 0))

    tk.Label(s3, text="TEMPLATES", bg=BG, fg=TXT_DIM,
             font=(FONT, 10, "bold"), anchor="w").pack(fill="x", pady=(10, 2))
    tk.Label(s3, text="The actual pixels each reference contributes — a crop showing "
                      "background means that box missed the part.",
             bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=270,
             justify="left", anchor="w").pack(fill="x", pady=(0, 6))
    crops = tk.Frame(s3, bg=BG)
    crops.pack(fill="x")

    result = {"saved": None}

    # ── Behaviour ──────────────────────────────────────────────────────────

    def _boxed():
        return [r for r in refs if r["roi"]]

    def _gates():
        pno = ent_pno.get().strip()
        return {
            "Part number": bool(pno),
            "%d+ references" % MIN_REFS: len(refs) >= MIN_REFS,
            "Box on every reference": bool(refs) and len(_boxed()) == len(refs),
        }

    def _refresh_gates(*_a):
        gates = _gates()
        checklist.config(text="   ".join(
            ("✓ " if ok else "○ ") + name for name, ok in gates.items()))
        enable_button(btn_save, all(gates.values()))

        for badge, ok in zip((b1, b2, b3), gates.values()):
            badge.config(bg=OK_GREEN if ok else ui.SUBTLE,
                         fg=ui.TEXT_ON_DARK if ok else TXT)

        n = len(refs)
        refs_count.config(
            text="%d captured%s" % (n, "" if n >= MIN_REFS
                                    else "  ·  %d more needed" % (MIN_REFS - n)),
            fg=OK_GREEN if n >= MIN_REFS else WARN)

        if not reteach:
            pno = ent_pno.get().strip()
            if pno and pno in existing_parts:
                pno_note.config(text="“%s” is already taught — saving replaces it."
                                     % pno, fg=WARN)
            else:
                pno_note.config(text="", fg=TXT_FAINT)

    def _apply_lock():
        """Pin the box size to the first box drawn, unless the operator opts out."""
        first = next((r["roi"] for r in refs if r["roi"]), None)
        if lock_var.get() and first:
            view.lock_size((first["width"], first["height"]))
        else:
            view.lock_size(None)

    def _roi_changed(roi, final=True):
        i = sel["i"]
        if i is not None and 0 <= i < len(refs):
            refs[i]["roi"] = roi
        if roi:
            roi_lbl.config(text="%d × %d px" % (roi["width"], roi["height"]),
                           fg=OK_GREEN)
        else:
            roi_lbl.config(text="Not drawn", fg=WARN)
        enable_button(btn_clear_roi, roi is not None)
        if not final:
            return          # mid-drag: the readout is live, the strips are not
        _apply_lock()
        _paint_thumbs()
        _paint_crops()
        _refresh_gates()

    def _set_live(on):
        live["on"] = on and stream["s"] is not None
        if live["on"]:
            sel["i"] = None
            view.set_roi(None, notify=False)
            view.set_editable(False)
            view.set_hint("Live view — capture a frame to draw the target box")
            frame_lbl.config(text="LIVE  ·  camera %d" % cam["index"])
        else:
            view.set_editable(True)
            view.set_hint("Drag to box the part")
        _paint_buttons()

    def _show_ref(i):
        if not (0 <= i < len(refs)):
            return
        live["on"] = False
        sel["i"] = i
        # Seed from the nearest reference that already has a box, in either
        # direction, so the operator nudges an existing box onto the part instead
        # of redrawing it — whatever order they work through the images in.
        if refs[i]["roi"] is None:
            near = min((j for j in range(len(refs)) if refs[j]["roi"]),
                       key=lambda j: abs(j - i), default=None)
            if near is not None:
                refs[i]["roi"] = dict(refs[near]["roi"])
        view.set_image(refs[i]["img"])
        _apply_lock()
        view.set_roi(refs[i]["roi"], notify=False)
        view.set_editable(True)
        view.set_hint("Click to place the box on the part"
                      if view._locked_size else "Drag to box the part")
        frame_lbl.config(text="REFERENCE %d of %d  ·  %s"
                              % (i + 1, len(refs), refs[i]["label"]))
        _roi_changed(refs[i]["roi"])
        _paint_thumbs()
        _paint_buttons()

    def _paint_buttons():
        has_cam = stream["s"] is not None
        btn_live.pack_forget(); btn_capture.pack_forget(); btn_import.pack_forget()
        if has_cam:
            btn_capture.pack(side="left")
            btn_live.pack(side="left", padx=(8, 0))
            enable_button(btn_live, not live["on"])
            btn_import.pack(side="left", padx=(8, 0))
        else:
            btn_import.pack(side="left")

    def _paint_thumbs():
        for w in thumbs.winfo_children():
            w.destroy()
        for i, ref in enumerate(refs):
            r, c = divmod(i, 4)
            selected = (i == sel["i"])
            # An unboxed reference is the one thing that blocks saving, so it is
            # marked on the strip rather than only in the checklist.
            edge = OK_GREEN if selected else (LINE if ref["roi"] else ui.WARNING)
            cell = tk.Frame(thumbs, bg=edge, cursor="hand2")
            cell.grid(row=r, column=c, padx=(0, 6), pady=(0, 6))
            holder = tk.Frame(cell, bg=VIEW_BG)
            holder.pack(padx=2, pady=2)
            lbl = tk.Label(holder, image=ref["thumb"], bd=0, bg=VIEW_BG, cursor="hand2")
            lbl.pack()
            for w in (cell, holder, lbl):
                w.bind("<Button-1>", lambda e, i=i: _show_ref(i))
            x = tk.Label(cell, text="✕", bg=edge, fg=ui.readable_on(edge),
                         font=(FONT, 9, "bold"), cursor="hand2")
            x.place(relx=1.0, rely=0.0, anchor="ne")
            x.bind("<Button-1>", lambda e, i=i: _remove_ref(i))

    def _crop(ref):
        r = ref["roi"]
        if not r:
            return None
        return ref["shown"][r["y"]:r["y"] + r["height"], r["x"]:r["x"] + r["width"]]

    def _paint_crops():
        for w in crops.winfo_children():
            w.destroy()
        drawn = 0
        for i, ref in enumerate(refs):
            patch = _crop(ref)
            if patch is None or patch.size == 0:
                continue
            r, c = divmod(drawn, 4)
            drawn += 1
            cell = tk.Frame(crops, bg=OK_GREEN if i == sel["i"] else LINE,
                            cursor="hand2")
            cell.grid(row=r, column=c, padx=(0, 6), pady=(0, 6))
            holder = tk.Frame(cell, bg=VIEW_BG, width=66, height=50)
            holder.pack_propagate(False)
            holder.pack(padx=2, pady=2)
            photo = to_photo(patch, 62, 46)
            ref["crop_photo"] = photo          # keep a reference alive
            lbl = tk.Label(holder, image=photo, bd=0, bg=VIEW_BG, cursor="hand2")
            lbl.pack(expand=True)
            for w in (cell, holder, lbl):
                w.bind("<Button-1>", lambda e, i=i: _show_ref(i))

    def _add_ref(img, label):
        if len(refs) >= MAX_REFS:
            messagebox.showinfo("References",
                                "%d reference images is the maximum." % MAX_REFS,
                                parent=win)
            return False
        h, w = img.shape[:2]
        if ref_size["wh"] is None:
            ref_size["wh"] = (w, h)
        elif (w, h) != ref_size["wh"]:
            return False
        # Shown as the template will be cut from it
        shown = enhance(img)
        thumb = to_photo(shown, 66, 50)
        refs.append({"img": img, "shown": shown, "label": label, "thumb": thumb,
                     "roi": None})
        return True

    def _remove_ref(i):
        if not (0 <= i < len(refs)):
            return
        refs.pop(i)
        if not refs:
            ref_size["wh"] = None
            view.lock_size(None)
            view.set_image(None)
            view.set_placeholder("No reference images yet")
            sel["i"] = None
            _set_live(stream["s"] is not None)
            _roi_changed(None)
        else:
            _show_ref(min(i, len(refs) - 1))
        _paint_thumbs()
        _paint_crops()
        _refresh_gates()

    def _capture():
        s = stream["s"]
        if s is None:
            return
        frame = s.latest() if live["on"] else s.read(timeout=3.0)
        if frame is None:
            messagebox.showwarning("Capture", "No frame from the camera yet.",
                                   parent=win)
            return
        if not _add_ref(frame.copy(), "live"):
            messagebox.showwarning(
                "Capture",
                "The camera changed resolution mid-session.\n\n"
                "Remove the existing references and start again.", parent=win)
            return
        _show_ref(len(refs) - 1)
        _refresh_gates()

    def _import():
        paths = filedialog.askopenfilenames(
            parent=win, title="Select Reference Images",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp"), ("All files", "*.*")])
        if not paths:
            return
        skipped = []
        for p in paths:
            img = read_image(p)
            if img is None:
                skipped.append((os.path.basename(p), "unreadable"))
                continue
            if not _add_ref(img, os.path.basename(p)):
                skipped.append((os.path.basename(p),
                                "%d×%d" % (img.shape[1], img.shape[0])))
        if refs:
            # Land on the first reference still needing a box, so the operator
            # works forward through them rather than starting at the end.
            _show_ref(next((i for i, r in enumerate(refs) if not r["roi"]), 0))
        _refresh_gates()
        if skipped:
            need = "%d×%d" % ref_size["wh"] if ref_size["wh"] else "the camera resolution"
            messagebox.showwarning(
                "Some files skipped",
                "Every reference must be %s so one template fits every frame:\n\n%s"
                % (need, "\n".join("  •  %s  (%s)" % s for s in skipped)),
                parent=win)

    btn_capture.configure(command=_capture)
    btn_import.configure(command=_import)
    btn_live.configure(command=lambda: _set_live(True))

    def _odd_crops():
        """Indices of crops that don't look like the others.

        A box left behind on background still produces a valid template, and
        max-of-N scoring means one background template is enough to pass an empty
        fixture. Correlating every crop against the first one catches that before
        it reaches the line.
        """
        patches = [_crop(r) for r in refs]
        if any(p is None or p.size == 0 for p in patches):
            return []
        grays = [cv2.cvtColor(p, cv2.COLOR_BGR2GRAY) if len(p.shape) == 3 else p
                 for p in patches]
        h, w = grays[0].shape[:2]
        odd = []
        for i, g in enumerate(grays[1:], start=1):
            probe = cv2.resize(g, (w, h)) if g.shape[:2] != (h, w) else g
            score = cv2.matchTemplate(grays[0], probe, cv2.TM_CCOEFF_NORMED)[0][0]
            if score < 0.35:
                odd.append((i, score))
        return odd

    def _save():
        if saving["on"]:
            return
        pno = ent_pno.get().strip()
        rois = [r["roi"] for r in refs]
        if not (pno and len(refs) >= MIN_REFS and all(rois)):
            return
        if any(r["width"] < RoiView.MIN_ROI or r["height"] < RoiView.MIN_ROI
               for r in rois):
            messagebox.showerror("Target Box",
                                 "One of the boxes is too small to match reliably.",
                                 parent=win)
            return

        odd = _odd_crops()
        if odd:
            listing = "\n".join("  •  Reference %d  (similarity %.2f)" % (i + 1, s)
                                for i, s in odd)
            if not messagebox.askyesno(
                    "Check the Boxes",
                    "These crops do not resemble the first one:\n\n%s\n\n"
                    "That usually means the box missed the part on those images. "
                    "A template of plain background will match the empty fixture "
                    "and pass it.\n\nSave anyway?" % listing, parent=win):
                return

        if not reteach and pno in existing_parts and not messagebox.askyesno(
                "Replace Dataset",
                "“%s” already has a vision dataset.\n\nReplace it?" % pno, parent=win):
            return
        cw, ch = cam["width"], cam["height"]
        rw, rh = ref_size["wh"]
        if cam["enabled"] and cam["index"] >= 0 and (rw, rh) != (cw, ch):
            if not messagebox.askyesno(
                    "Resolution Mismatch",
                    "References are %d×%d but the camera is configured for %d×%d.\n\n"
                    "Inspection will fail if the template does not fit a live frame.\n\n"
                    "Save anyway?" % (rw, rh, cw, ch), parent=win):
                return
        # Enhancing and cropping each 4K reference takes a while: done on a
        # thread, so the window keeps answering; Cancel and closing wait
        images = [r["img"] for r in refs]
        done = {}

        def _work():
            try:
                ctrl.build_and_save_model(part_number=pno, images=images,
                                          roi=rois, match_threshold=float(threshold))
                done["ok"] = True
            except Exception as e:
                done["why"] = str(e) or type(e).__name__

        def _wait():
            if not done:
                win.after(60, _wait)
                return
            saving["on"] = False
            win.config(cursor="")
            if "why" in done:
                enable_button(btn_cancel, True)
                _refresh_gates()
                messagebox.showerror("Save Failed", done["why"], parent=win)
                return
            result["saved"] = pno
            _close()

        saving["on"] = True
        enable_button(btn_save, False)
        enable_button(btn_cancel, False)
        win.config(cursor="watch")
        threading.Thread(target=_work, daemon=True).start()
        win.after(60, _wait)

    saving = {"on": False}
    btn_save.configure(command=_save)

    def _close():
        if saving["on"]:
            return      # closed when the save ends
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
        # Destroyed once the button pressed has finished its click (see
        # open_stripe_teach)
        win.withdraw()
        win.after_idle(win.destroy)

    btn_cancel.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    ent_pno.bind("<KeyRelease>", _refresh_gates)

    # ── Camera bring-up ────────────────────────────────────────────────────
    if cam["enabled"] and cam["index"] >= 0:
        stream["s"] = camera.acquire(cam["index"], cam["width"], cam["height"])
        view.set_placeholder("Starting camera %d…" % cam["index"])
        _set_live(True)
    else:
        view.set_placeholder("No camera configured\n\n"
                             "Import reference images, or set a camera up first.")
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
    _roi_changed(None)
    _paint_crops()
    _refresh_gates()
    _tick()
    ent_pno.load_in_background(win, _master_loaded)

    parent.wait_window(win)
    return result["saved"]


def _draw_score_meter(canvas, score, threshold, verdict_color):
    """Horizontal 0–1 correlation bar with the threshold marked on it."""
    canvas.delete("all")
    w = max(canvas.winfo_width(), 1)
    h = canvas.winfo_height()
    top, bot = 8, h - 16

    canvas.create_rectangle(0, top, w, bot, fill=ui.SUBTLE, outline=LINE)
    if score is not None and score > 0:
        canvas.create_rectangle(0, top, w * min(max(score, 0.0), 1.0), bot,
                                fill=verdict_color, outline="")
    tx = w * min(max(threshold, 0.0), 1.0)
    canvas.create_line(tx, top - 4, tx, bot + 4, fill=TXT, width=2)
    canvas.create_text(tx, h - 5, text="threshold %.2f" % threshold,
                       fill=TXT_DIM, font=(MONO, 9),
                       anchor="e" if tx > w * 0.6 else "w")
    canvas.create_text(2, h - 5, text="0.0", fill=TXT_FAINT,
                       font=(MONO, 9), anchor="w")


def open_object_test(parent, ctrl, part_number, on_changed=None):
    """Run the production inspect() path against the live camera, or a still image."""
    win = open_dialog(parent, "Inspection Test", 900, 660)
    dialog_header(win, "Inspection Test — %s" % part_number,
                   "Runs the same match path the test cycle uses — against the "
                   "live camera, or a still image you supply.")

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
    m_source = value_row(mb, "Source", "Live camera", mono=False)
    m_score = value_row(mb, "Score", "—", mono=True)
    m_thresh = value_row(mb, "Threshold", "—", mono=True)
    m_time = value_row(mb, "Time", "—", mono=True)
    m_refs = value_row(mb, "References", "—", mono=True)
    m_tmpl = value_row(mb, "Template", "—", mono=True)

    meter = tk.Canvas(mb, bg=PANEL, height=34, highlightthickness=0, bd=0)
    meter.pack(fill="x", pady=(10, 0))

    hint = tk.Label(rail, text="", bg=BG, fg=TXT_DIM, font=(FONT, 10),
                    wraplength=240, justify="left", anchor="w")
    hint.pack(fill="x", pady=(12, 0))

    btn_close = make_button(foot_in, "Close", BTN_NEUTRAL, pady=8)
    btn_close.pack(side="right")
    btn_rerun = make_button(foot_in, "Run Again", BTN_PRIMARY, pady=8)
    btn_rerun.pack(side="right", padx=(0, 8))
    btn_source = make_button(foot_in, "Test Image…", BTN_NEUTRAL, pady=8)
    btn_source.pack(side="right", padx=(0, 8))
    btn_tune = make_button(foot_in, "Adjust Threshold…", BTN_NEUTRAL, pady=8)
    btn_tune.pack(side="left")

    alive = {"v": True}
    last = {"result": None}
    source = {"kind": "camera", "image": None, "label": None}
    busy = {"v": False}
    # A run asked for while one is still judging: done straight after it,
    # so switching the source mid-run is not silently dropped.
    pending = {"v": False}
    meter_thr = {"v": 0.0}

    def _paint_verdict(fill):
        verdict.config(bg=fill)
        for w_ in (verdict_lbl, verdict_note):
            w_.config(bg=fill)

    def _run():
        """Judge in the background: a cold camera takes a second or more to settle,
        and the dialog must keep painting while it does."""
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

        ctrl.reload_config()
        frame = source["image"] if source["kind"] == "image" else None
        out = {}

        def _work():
            try:
                out["result"] = ctrl.inspect(part_number, frame=frame)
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
            if "error" in out:
                enable_button(btn_rerun, True)
                verdict_lbl.config(text="ERROR", fg=WARN)
                verdict_note.config(text=str(out["error"]), fg=WARN)
                _paint_verdict(ui.WARNING_SOFT)
                return
            _show(out["result"])

        _wait()

    def _show(result):
        last["result"] = result
        color = VERDICT_INK.get(result.judgement, TXT_DIM)
        _paint_verdict(VERDICT_FILL.get(result.judgement, ui.SUBTLE))
        # A good part reads PASS, as on the Test screen
        verdict_lbl.config(text="PASS" if result.judgement == "OK" else result.judgement,
                           fg=color)
        verdict_note.config(text=result.error or "Part found", fg=color)

        info = ctrl.model_info(part_number) or {}
        m_source.config(text="Live camera" if source["kind"] == "camera" else source["label"])
        m_score.config(text="%.4f" % result.match_score if result.match_score > 0 else "—",
                       fg=color)
        m_thresh.config(text="%.2f" % result.threshold if result.threshold else
                        "%.2f" % info.get("threshold", 0.0), fg=TXT)
        m_time.config(text="%d ms" % result.processing_time_ms, fg=TXT)
        m_refs.config(text=str(info.get("references", "—")), fg=TXT)
        tw, th = info.get("template_size", (0, 0))
        m_tmpl.config(text="%d x %d" % (tw, th) if tw else "—", fg=TXT)

        if result.frame is not None:
            view.set_image(result.frame)
            view.set_accent(color)
            if result.match_box:
                x, y, bw, bh = result.match_box
                view.set_roi({"x": x, "y": y, "width": bw, "height": bh}, notify=False)
            view.set_hint("Best match found in this " +
                          ("image" if source["kind"] == "image" else "frame"))
        else:
            view.set_image(None)
            view.set_placeholder(result.error or "No frame captured")

        thr = result.threshold or info.get("threshold", 0.0)
        meter_thr["v"] = thr
        _draw_score_meter(meter, result.match_score, thr, color)

        if result.judgement == "NG":
            hint.config(
                text="The best match scored %.2f against a %.2f threshold. If the part "
                     "is genuinely present and correct, either re-teach it with more "
                     "reference images or lower this part's threshold."
                     % (result.match_score, thr), fg=WARN)
        elif result.judgement == "ERROR":
            hint.config(text="Nothing was judged — fix the error above and run again.",
                        fg=WARN)
        else:
            hint.config(text="Headroom above threshold: %+.2f."
                             % (result.match_score - thr), fg=TXT_DIM)
        enable_button(btn_rerun, True)
        enable_button(btn_tune, bool(info))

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
        source["kind"] = "image"
        source["image"] = img
        source["label"] = os.path.basename(path)
        btn_source.configure(text="Use Live Camera")
        _run()

    def _tune():
        info = ctrl.model_info(part_number)
        if info and open_threshold_dialog(parent, ctrl, part_number,
                                           info["threshold"], anchor=win):
            if on_changed:
                on_changed()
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
    btn_tune.configure(command=_tune)
    btn_close.configure(command=_close)
    win.protocol("WM_DELETE_WINDOW", _close)
    win.bind("<Escape>", lambda e: _close())
    meter.bind("<Configure>", lambda e: last["result"] and _draw_score_meter(
        meter, last["result"].match_score,
        meter_thr["v"],
        VERDICT_INK.get(last["result"].judgement, WARN)))

    win.after(120, _run)
    parent.wait_window(win)


def open_threshold_dialog(parent, ctrl, part_number, current, anchor=None):
    """Edit one taught part's own threshold. Returns True if it was saved."""
    host = anchor or parent
    win = open_dialog(host, "Match Threshold", 460, 330)
    dialog_header(win, "Threshold — %s" % part_number,
                   "Only this part is affected.")

    saved = {"v": False}
    var = tk.DoubleVar(value=float(current))

    def _save():
        try:
            ctrl.set_model_threshold(part_number, round(var.get(), 2))
        except Exception as e:
            messagebox.showerror("Threshold", str(e), parent=win)
            return
        saved["v"] = True
        win.destroy()

    foot_in = dialog_footer(win)
    make_button(foot_in, "Save", BTN_PRIMARY, command=_save,
         pady=8).pack(side="right")
    make_button(foot_in, "Cancel", BTN_NEUTRAL, command=win.destroy,
         pady=8).pack(side="right", padx=(0, 8))

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=16)

    row = tk.Frame(body, bg=BG)
    row.pack(fill="x")
    tk.Label(row, text="Match threshold", bg=BG, fg=TXT,
             font=(FONT, 12, "bold")).pack(side="left")
    val = tk.Label(row, text="%.2f" % current, bg=BG, fg=ACCENT,
                   font=(MONO, 17, "bold"))
    val.pack(side="right")

    ttk.Scale(body, from_=0.40, to=0.99, orient="horizontal",
              variable=var).pack(fill="x", pady=(8, 4))

    caption = tk.Label(body, text="", bg=BG, fg=TXT_DIM, font=(FONT, 11),
                       wraplength=400, justify="left", anchor="w")
    caption.pack(fill="x", pady=(6, 0))
    tk.Label(body, text="Lower it if good parts are being rejected; raise it if a "
                        "wrong or missing part still passes.",
             bg=BG, fg=TXT_FAINT, font=(FONT, 10), wraplength=400,
             justify="left", anchor="w").pack(fill="x", pady=(10, 0))

    def _upd(*_a):
        v = round(var.get(), 2)
        val.config(text="%.2f" % v)
        text, color = threshold_caption(v)
        caption.config(text=text, fg=color)

    var.trace_add("write", _upd)
    _upd()

    win.bind("<Escape>", lambda e: win.destroy())

    host.wait_window(win)
    return saved["v"]


def ask_part_number(parent, title, prompt, taken=()):
    """Ask for a part number, backed by the part master when it's reachable.

    Returns the chosen value, or None.
    """
    win = open_dialog(parent, title, 460, 270)
    dialog_header(win, title, prompt)

    out = {"v": None}
    foot_in = dialog_footer(win)

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=20, pady=18)
    master_parts = fetch_master_parts()
    field = PartNumberField(body, master_parts, font_size=14)
    field.pack(fill="x", ipady=6)
    field.focus_set()
    note = tk.Label(body, text="", bg=BG, fg=WARN, font=(FONT, 10), anchor="w",
                    wraplength=400, justify="left")
    note.pack(fill="x", pady=(6, 0))
    if master_parts is None:
        note.config(text="Could not reach the part list — a typed value won't "
                         "be checked against it.")

    def _check(*_a):
        v = field.get()
        if v and v in taken:
            note.config(text="“%s” is already mapped — saving will re-point it." % v)
        elif master_parts is None:
            note.config(text="Could not reach the part list — a typed value "
                             "won't be checked against it.")
        else:
            note.config(text="")

    def _ok(event=None):
        v = field.get()
        if not v:
            note.config(text="Enter a part number.")
            return
        out["v"] = v
        win.destroy()

    field.bind("<KeyRelease>", _check)
    field.bind("<Return>", _ok)
    win.bind("<Escape>", lambda e: win.destroy())

    make_button(foot_in, "OK", BTN_PRIMARY, command=_ok, pady=8).pack(side="right")
    make_button(foot_in, "Cancel", BTN_NEUTRAL, command=win.destroy,
         pady=8).pack(side="right", padx=(0, 8))

    parent.wait_window(win)
    return out["v"]
