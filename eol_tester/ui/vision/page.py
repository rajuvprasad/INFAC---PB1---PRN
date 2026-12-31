"""The Vision Settings screen."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from functools import partial
from tkinter import messagebox, ttk

from ...vision import camera as cam_io
from ...vision.config import CHECK_KEYS, load_vision_config, save_vision_config
from ...vision.optical import optical_check
from ...vision.part_inspection.vision_controller import VisionController
from ...vision.stripes import stripe_check
from ..app import App, PageBar, Screen
from ..login import ask_login
from ..widgets import confirm
from . import style as ui
from .camera_dialog import open_camera_dialog
from .object_check import ask_part_number, open_object_teach, open_object_test, open_threshold_dialog
from .optical_check import open_optical_scale, open_optical_teach, open_optical_test
from .stripe_check import open_stripe_teach, open_stripe_test
from .widgets import (
    ACCENT,
    BG,
    BTN_DANGER,
    BTN_NEUTRAL,
    BTN_PRIMARY,
    BTN_SUCCESS,
    FONT,
    LINE,
    MONO,
    NG_RED,
    OK_GREEN,
    PANEL,
    TXT,
    TXT_DIM,
    TXT_FAINT,
    WARN,
    enable_button,
    fetch_master_parts,
    load_camera,
    make_button,
    make_card,
    make_table,
    threshold_caption,
    use_models,
    value_row,
)


_ORPHAN = "!unmapped:"

# The tabs: each camera's checks, each with its own taught parts.
# (tab, camera source, check, label)
_TABS = (("cam1_stripes", "cam1", "stripes", "CAM1 - STRIPES"),
         ("cam1_obj", "cam1", "object", "CAM1 - OBJ"),
         ("cam1_optical", "cam1", "optical", "CAM1 - OPTICAL"),
         ("cam2_stripes", "cam2", "stripes", "CAM2 - STRIPES"),
         ("cam2_obj", "cam2", "object", "CAM2 - OBJ"),
         ("cam2_optical", "cam2", "optical", "CAM2 - OPTICAL"))

# Each check's name on its tab, under its camera
_CHECK_TITLES = {"stripes": "Stripes", "object": "Object", "optical": "Optical Measurement"}

# The tab last open, so the page reopens on it
_last_tab = {"tab": _TABS[0][0]}


class VisionSettingsScreen(Screen):
    title = "Vision settings"
    about = "Set up the cameras and teach them the parts. All of it is kept in the folder vision_data."

    def __init__(self, app: App):
        super().__init__(app)
        ui.setup(self)
        use_models(self.context.models)

    def on_show(self) -> None:
        user = ask_login(self, self.context.employees, "to set up the cameras")
        if user is None:
            self.app.after_idle(self.app.show_home)
            return
        PageBar(self)
        render(self, partial(self.context.actions.add, employee=user))


def render(parent, record):
    """Fill `parent` with the cameras, their tabs and the taught parts.

    `record` puts what is done here in the login history."""

    v_cfg = load_vision_config()
    alive = {"page": True}

    content = tk.Frame(parent, bg=BG)
    content.pack(fill="both", expand=True)
    content.columnconfigure(0, weight=1)
    content.rowconfigure(3, weight=1)

    # ── Top: the cameras, then the chosen camera's checks ──────────────────
    # A switch for each camera, with how it is, and beside it the chosen
    # camera's device, its buttons and whether it checks the parts. Under
    # it, a tab for each of that camera's checks.
    pages, tabs, cams = {}, {}, {}
    source_of = {tab: source for tab, source, _, _ in _TABS}
    # (state in words, colour) of each camera
    cam_states = {"cam1": ("Checking camera…", TXT_FAINT),
                  "cam2": ("Checking camera…", TXT_FAINT)}
    shown = {"tab": _last_tab["tab"] if _last_tab["tab"] in source_of else _TABS[0][0]}
    # The check last open on each camera, so switching camera comes back to it
    last_on = {source: next(t for t, s, _, _ in _TABS if s == source)
               for source in ("cam1", "cam2")}
    last_on[source_of[shown["tab"]]] = shown["tab"]

    cam_bar = ttk.Frame(content, style="Card.TFrame", padding=(2, 1))
    cam_bar.grid(row=0, column=0, sticky="ew")
    switch = tk.Frame(cam_bar, bg=PANEL)
    switch.pack(side="left", padx=10, pady=9)
    # The chosen camera's own strip: device, buttons, on/off
    strips = tk.Frame(cam_bar, bg=PANEL)
    strips.pack(side="right", fill="y", padx=(0, 14))

    def _camera_button(source):
        number = source[-1]
        box = tk.Frame(switch, bg=PANEL, cursor="hand2", padx=16, pady=6,
                       highlightthickness=2, highlightbackground=LINE)
        box.pack(side="left", padx=(0, 10))
        top = tk.Frame(box, bg=PANEL)
        top.pack(anchor="w")
        dot = tk.Label(top, text="●", bg=PANEL, fg=TXT_FAINT, font=(FONT, 13))
        dot.pack(side="left", padx=(0, 8))
        name = tk.Label(top, text="Camera %s" % number, bg=PANEL, fg=TXT,
                        font=(FONT, 15, "bold"))
        name.pack(side="left")
        state = tk.Label(box, text="Checking camera…", bg=PANEL, fg=TXT_DIM,
                         font=(FONT, 10), anchor="w")
        state.pack(anchor="w", padx=(25, 0))
        cams[source] = {"box": box, "top": top, "dot": dot, "name": name,
                        "state": state, "hover": False}
        for w_ in (box, top, dot, name, state):
            w_.bind("<Button-1>", lambda e, s=source: _show_tab(last_on[s]))
            w_.bind("<Enter>", lambda e, s=source: _hover_camera(s, True))
            w_.bind("<Leave>", lambda e, s=source: _hover_camera(s, False))

    def _hover_camera(source, on):
        cams[source]["hover"] = on
        _paint_tabs()

    tab_wrap = tk.Frame(content, bg=BG)
    tab_wrap.grid(row=1, column=0, sticky="ew", pady=(6, 12))
    tab_bar = tk.Frame(tab_wrap, bg=BG)
    tab_bar.pack(fill="x")
    tk.Frame(tab_wrap, bg=LINE, height=1).pack(fill="x")

    def _tab(key, title):
        tab = tk.Frame(tab_bar, bg=BG, cursor="hand2")
        # The open tab is underlined
        mark = tk.Frame(tab, bg=BG, height=4)
        mark.pack(side="bottom", fill="x")
        name = tk.Label(tab, text=title, bg=BG, fg=TXT_DIM, font=(FONT, 13, "bold"),
                        padx=18, pady=8)
        name.pack(fill="both", expand=True)
        tabs[key] = {"frame": tab, "mark": mark, "name": name, "hover": False}
        for w_ in (tab, name):
            w_.bind("<Button-1>", lambda e, k=key: _show_tab(k))
            w_.bind("<Enter>", lambda e, k=key: _hover_tab(k, True))
            w_.bind("<Leave>", lambda e, k=key: _hover_tab(k, False))

    def _hover_tab(key, on):
        tabs[key]["hover"] = on
        _paint_tabs()

    def _paint_tabs():
        if not alive["page"]:
            return
        chosen = source_of[shown["tab"]]
        for source, c in cams.items():
            active = source == chosen
            fill = ui.ACCENT_SOFT if active or c["hover"] else PANEL
            for w_ in (c["box"], c["top"], c["dot"], c["name"], c["state"]):
                w_.config(bg=fill)
            c["box"].config(highlightbackground=ui.ACCENT_FILL if active else LINE)
            c["name"].config(fg=ACCENT if active else TXT)
            text, color = cam_states[source]
            c["dot"].config(fg=color)
            c["state"].config(text=text, fg=color if color != TXT_FAINT else TXT_DIM)
        for key, t in tabs.items():
            active = key == shown["tab"]
            fill = ui.ACCENT_SOFT if t["hover"] and not active else BG
            for w_ in (t["frame"], t["name"]):
                w_.config(bg=fill)
            t["mark"].config(bg=ui.ACCENT_FILL if active else fill)
            t["name"].config(fg=ACCENT if active else TXT_DIM)

    def _show_tab(key):
        shown["tab"] = _last_tab["tab"] = key
        source = source_of[key]
        last_on[source] = key
        # Only the chosen camera's checks, in their order, and its strip
        for t in tabs.values():
            t["frame"].pack_forget()
        for k, s, _, _ in _TABS:
            if s == source:
                tabs[k]["frame"].pack(side="left")
        for s, strip in cam_strips.items():
            if s == source:
                strip.pack(side="right", fill="y")
            else:
                strip.pack_forget()
        for k, page in pages.items():
            if k == key:
                page.grid()
            else:
                page.grid_remove()
        _paint_tabs()

    for source in ("cam1", "cam2"):
        _camera_button(source)
    for key, _, kind, _ in _TABS:
        _tab(key, _CHECK_TITLES[kind])

    def _page(key, about):
        """A tab's page: a line on what it checks, then its body."""
        page = tk.Frame(content, bg=BG)
        page.grid(row=3, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        tk.Label(page, text=about, bg=BG, fg=TXT_DIM, font=(FONT, 11),
                 anchor="w").grid(row=0, column=0, sticky="ew", pady=(0, 10))
        page_body = tk.Frame(page, bg=BG)
        page_body.grid(row=1, column=0, sticky="nsew")
        page_body.columnconfigure(0, weight=1)
        page_body.rowconfigure(0, weight=1)
        pages[key] = page
        return page_body

    def _rail(body):
        """The right-hand column of a page, scrolling when it runs long."""
        rail_scroll = ui.scrollable(body)
        rail_scroll.configure(width=340)
        rail_scroll.grid(row=0, column=1, sticky="ns")
        rail_scroll.grid_propagate(False)
        return rail_scroll.body

    # ── A camera's strip, in the top bar while it is chosen ────────────────
    # Each camera's device, its buttons and whether it checks the parts at
    # all, shown once for all of the camera's checks.
    cam_cards = {"cam1": [], "cam2": []}
    cam_strips = {}
    check_vars = {}
    # Called when a camera is set up afresh, by each of its pages
    on_camera_changed = {"cam1": [], "cam2": []}
    checks = {}

    def _paint_camera(source, state_text, color):
        if not alive["page"]:
            return
        cam_states[source] = (state_text, color)
        for card in cam_cards[source]:
            card["state"].config(text=state_text, fg=color)
        _paint_tabs()

    def _refresh_camera(source):
        cam = load_camera(source)
        idx, w, h = cam["index"], cam["width"], cam["height"]
        configured = cam["enabled"]
        for card in cam_cards[source]:
            card["device"].config(text=("Camera %d" % idx) if configured else "Not configured",
                                  fg=TXT if configured else TXT_FAINT)
            card["res"].config(text="%d x %d" % (w, h) if configured else "—",
                               fg=TXT if configured else TXT_FAINT)
        if not configured:
            _paint_camera(source, "No camera configured", WARN)
            return
        _paint_camera(source, "Checking camera…", TXT_DIM)

        # A check begun later, for example after Configure, replaces this one
        check = checks[source] = {}

        def _work():
            try:
                check["ok"] = cam_io.grab(idx, w, h, timeout=3.0) is not None
            except Exception:
                check["ok"] = False

        def _wait():
            if not alive["page"] or checks[source] is not check:
                return
            if "ok" not in check:
                parent.after(100, _wait)
            elif check["ok"]:
                _paint_camera(source, "Camera %d ready" % idx, OK_GREEN)
            else:
                _paint_camera(source, "Camera %d not responding" % idx, NG_RED)

        threading.Thread(target=_work, daemon=True).start()
        _wait()

    def _configure_camera(source):
        number = source[-1]
        if open_camera_dialog(parent, source, "Camera %s" % number, picture=True):
            cam = load_camera(source)
            record("CAMERA_CHANGED", "Camera %s: device %d, %d x %d" % (number, cam["index"], cam["width"], cam["height"])
                   if cam["enabled"] else "Camera %s: no device" % number)
            _refresh_camera(source)
            for refresh in on_camera_changed[source]:
                refresh()

    def _save_check_on(source):
        """Save the camera's on/off box as soon as it is clicked."""
        cfg = load_vision_config()
        if cfg[CHECK_KEYS[source]] and not check_vars[source].get() and not confirm(
                "Switch Camera Off",
                "Do you really want to switch camera %s off?\n\nCables then pass without its "
                "checks." % source[-1], parent=parent):
            check_vars[source].set(True)
            return
        cfg[CHECK_KEYS[source]] = check_vars[source].get()
        try:
            save_vision_config(cfg)
        except OSError as e:
            messagebox.showerror("Vision Settings", "Could not save:\n\n%s" % e,
                                 parent=parent)
            return
        v_cfg.update(cfg)
        record("CAMERA_ON" if cfg[CHECK_KEYS[source]] else "CAMERA_OFF", "Camera %s" % source[-1])

    def _camera_strip(source):
        number = source[-1]
        strip = tk.Frame(strips, bg=PANEL)
        cam_strips[source] = strip
        info = tk.Frame(strip, bg=PANEL)
        info.pack(side="left", padx=(0, 16))
        widgets = {}
        for key, label in (("device", "Device"), ("res", "Resolution")):
            row = tk.Frame(info, bg=PANEL)
            row.pack(anchor="w")
            tk.Label(row, text=label, bg=PANEL, fg=TXT_DIM, font=(FONT, 10),
                     width=10, anchor="w").pack(side="left")
            widgets[key] = tk.Label(row, text="—", bg=PANEL, fg=TXT, font=(MONO, 11),
                                    anchor="w")
            widgets[key].pack(side="left")
        # The state is shown on the camera's switch; kept here for _paint_camera
        widgets["state"] = cams[source]["state"]
        cam_cards[source].append(widgets)
        make_button(strip, "Configure…", BTN_NEUTRAL,
             command=lambda: _configure_camera(source)).pack(side="left", pady=12)
        make_button(strip, "Re-check", BTN_NEUTRAL,
             command=lambda: _refresh_camera(source)).pack(side="left", padx=(6, 16), pady=12)

        check_vars[source] = tk.BooleanVar(value=bool(v_cfg[CHECK_KEYS[source]]))
        on_box = tk.Frame(strip, bg=PANEL)
        on_box.pack(side="left")
        ttk.Checkbutton(on_box, text="Camera %s checks the parts" % number,
                        style="Card.TCheckbutton", variable=check_vars[source],
                        command=lambda: _save_check_on(source)).pack(anchor="w")
        tk.Label(on_box, text="All its checks below. Saved as soon as it is clicked.",
                 bg=PANEL, fg=TXT_FAINT, font=(FONT, 9), anchor="w").pack(anchor="w")

    for source in ("cam1", "cam2"):
        _camera_strip(source)

    # ══ Object check: the right part is in the fixture ════════════════════
    def _object_page(key, source):
        number = source[-1]
        ctrl = VisionController(source)
        body = _page(key, "Camera %s checks that the right part is in the fixture, by "
                          "template matching (normalised cross-correlation)." % number)

        parts_card = make_card(body, "Taught Parts",
                           "each part number maps to one template dataset")
        parts_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        rail = _rail(body)

        # ── Parts table ────────────────────────────────────────────────────
        pb = parts_card.body
        toolbar = tk.Frame(pb, bg=PANEL)
        toolbar.pack(fill="x", pady=(0, 10))

        table_wrap = tk.Frame(pb, bg=PANEL)
        table_wrap.pack(fill="both", expand=True)

        # As wide as their texts, so that the status is seen in the smallest window too.
        heads = {"part": ("PART NUMBER", 125, "w"), "file": ("MODEL FILE", 110, "w"),
                 "refs": ("REFS", 48, "center"), "roi": ("TEMPLATE", 84, "center"),
                 "thresh": ("THRESHOLD", 95, "center"),
                 "taught": ("TAUGHT", 158, "center"), "status": ("STATUS", 132, "w")}

        tree = make_table(table_wrap, heads, stretch=("part", "file", "status"))

        # Contextual strip under the table: explains the selected row and
        # carries the one action that only makes sense for unmapped files.
        detail = tk.Frame(pb, bg=PANEL, height=34)
        detail.pack(fill="x", pady=(8, 0))
        detail.pack_propagate(False)
        detail_lbl = tk.Label(detail, text="", bg=PANEL, fg=TXT_FAINT,
                              font=(FONT, 11), anchor="w")
        detail_lbl.pack(side="left", fill="x", expand=True)
        btn_map = make_button(detail, "Map to Part…", BTN_PRIMARY, pady=3)

        def _refresh_table(select=None):
            if not alive["page"]:
                return
            remembered = select or (tree.selection()[0] if tree.selection() else None)
            tree.delete(*tree.get_children())
            ctrl.reload_config()

            mapped_files = set()
            for pno, filename in sorted(ctrl.get_mapped_parts().items()):
                mapped_files.add(filename)
                info = ctrl.model_info(pno)
                if info is None:
                    tree.insert("", "end", iid=pno, tags=("problem",),
                                values=(pno, filename, "—", "—", "—", "—", "FILE MISSING"))
                else:
                    tw, th = info["template_size"]
                    sizes = ("%d x %d" % (tw, th) if info["uniform_templates"]
                             else "varied (%d)" % len(set(info["template_sizes"])))
                    # A threshold this low passes almost any frame, so the part
                    # looks guarded while nothing is really being checked. Say so.
                    weak = info["threshold"] < 0.55
                    tree.insert("", "end", iid=pno, tags=("problem" if weak else "ready",),
                                values=(pno, filename, info["references"],
                                        sizes,
                                        "%.2f" % info["threshold"],
                                        str(info["created"]).replace("T", "  "),
                                        "Threshold too low" if weak else "Ready"))

            # Files on disk that no part number resolves to. Production cannot
            # reach these, so surface them rather than letting them look installed.
            if os.path.isdir(ctrl.models_dir):
                for f in sorted(os.listdir(ctrl.models_dir)):
                    if f.endswith(".npz") and f not in mapped_files:
                        tree.insert("", "end", iid=_ORPHAN + f, tags=("problem",),
                                    values=("—", f, "—", "—", "—", "—", "NOT MAPPED"))

            if not tree.get_children():
                tree.insert("", "end", iid="!none", tags=("empty",),
                            values=("—", "No parts taught yet", "", "", "", "",
                                    "Start with “Teach New Part”"))

            if remembered and tree.exists(remembered):
                tree.selection_set(remembered)
                tree.see(remembered)
            _on_select()
            _refresh_coverage()

        def _selection():
            """(kind, value) where kind is 'part', 'orphan' or None."""
            sel = tree.selection()
            if not sel or sel[0] == "!none":
                return None, None
            if sel[0].startswith(_ORPHAN):
                return "orphan", sel[0][len(_ORPHAN):]
            return "part", sel[0]

        # ── Right rail: part coverage ──────────────────────────────────────
        # The parts table audits datasets — files that exist and whether
        # they're wired up. This audits the other direction: real parts in the
        # master that the line will build with no vision dataset at all, which
        # is the actual production exposure, not a stray file on disk.
        cov_card = make_card(rail, "Part Coverage")
        cov_card.pack(fill="x", padx=(0, 6))
        cvb = cov_card.body
        tk.Label(cvb, text="Parts in the part list with no object check on camera %s."
                           % number,
                 bg=PANEL, fg=TXT_FAINT, font=(FONT, 10), anchor="w", justify="left",
                 wraplength=265).pack(fill="x")
        cov_summary = tk.Label(cvb, text="Checking…", bg=PANEL, fg=TXT_DIM,
                               font=(FONT, 11, "bold"), anchor="w")
        cov_summary.pack(fill="x", pady=(4, 0))
        cov_list = tk.Listbox(cvb, font=(MONO, 11), height=6, bg=PANEL, fg=TXT,
                              highlightthickness=1, highlightbackground=LINE, relief="flat",
                              selectmode="browse", activestyle="none")
        cov_list.pack(fill="x", pady=(6, 0))

        def _refresh_coverage():
            if not alive["page"]:
                return
            master_parts = fetch_master_parts()
            cov_list.delete(0, "end")
            if master_parts is None:
                cov_summary.config(text="Part list unreachable", fg=WARN)
                cov_list.insert("end", "  Could not reach the database.")
                return
            if not master_parts:
                cov_summary.config(text="No parts in Model Settings yet", fg=TXT_FAINT)
                return
            mapped = set(ctrl.get_mapped_parts())
            missing = [pno for pno, _ in master_parts if pno not in mapped]
            covered = len(master_parts) - len(missing)
            cov_summary.config(text="%d of %d parts have vision" % (covered, len(master_parts)),
                               fg=OK_GREEN if not missing else WARN)
            for pno in missing:
                cov_list.insert("end", "  " + pno)

        # ── Right rail: default threshold ──────────────────────────────────
        insp_card = make_card(rail, "Inspection")
        insp_card.pack(fill="x", padx=(0, 6), pady=(12, 0))
        ib = insp_card.body

        thresh_var = tk.DoubleVar(value=float(ctrl.default_threshold))
        initial = {"value": round(thresh_var.get(), 2)}

        th_head = tk.Frame(ib, bg=PANEL)
        th_head.pack(fill="x")
        tk.Label(th_head, text="Default match threshold", bg=PANEL, fg=TXT,
                 font=(FONT, 11, "bold")).pack(side="left")
        th_val = tk.Label(th_head, text="0.75", bg=PANEL, fg=ACCENT,
                          font=(MONO, 14, "bold"))
        th_val.pack(side="right")

        scale = ttk.Scale(ib, style="Card.TScale", from_=0.40, to=0.99, orient="horizontal",
                          variable=thresh_var)
        scale.pack(fill="x", pady=(6, 2))

        ticks = tk.Frame(ib, bg=PANEL)
        ticks.pack(fill="x")
        tk.Label(ticks, text="lenient", bg=PANEL, fg=TXT_FAINT,
                 font=(FONT, 10)).pack(side="left")
        tk.Label(ticks, text="strict", bg=PANEL, fg=TXT_FAINT,
                 font=(FONT, 10)).pack(side="right")

        th_caption = tk.Label(ib, text="", bg=PANEL, fg=TXT_DIM, font=(FONT, 10),
                              wraplength=265, justify="left", anchor="w")
        th_caption.pack(fill="x", pady=(8, 0))

        tk.Label(ib, text="Applies to parts taught from now on. Each taught part keeps "
                          "the threshold it was saved with — change one from the table.",
                 bg=PANEL, fg=TXT_FAINT, font=(FONT, 10), wraplength=265,
                 justify="left", anchor="w").pack(fill="x", pady=(8, 0))

        save_row = tk.Frame(ib, bg=PANEL)
        save_row.pack(fill="x", pady=(12, 0))
        btn_save = make_button(save_row, "Save Settings", BTN_PRIMARY)
        btn_save.pack(side="right")
        dirty_lbl = tk.Label(save_row, text="", bg=PANEL, fg=WARN, font=(FONT, 11, "bold"))
        dirty_lbl.pack(side="left")

        tk.Frame(rail, bg=BG, height=12).pack(fill="x")

        def _on_settings_change(*_a):
            val = round(thresh_var.get(), 2)
            th_val.config(text="%.2f" % val)
            caption, color = threshold_caption(val)
            th_caption.config(text=caption, fg=color)
            changed = val != initial["value"]
            dirty_lbl.config(text="Unsaved changes" if changed else "", fg=WARN)
            enable_button(btn_save, changed)

        thresh_var.trace_add("write", _on_settings_change)

        def _save_settings():
            val = round(thresh_var.get(), 2)
            cfg = load_vision_config()      # keep what the dialogs saved
            cfg[ctrl.threshold_key] = val
            try:
                save_vision_config(cfg)
            except OSError as e:
                messagebox.showerror("Vision Settings", "Could not save:\n\n%s" % e,
                                     parent=parent)
                return
            v_cfg.update(cfg)
            record("THRESHOLD_CHANGED", "Camera %s, object: %.2f for all parts without their own" % (number, val))
            ctrl.reload_config()
            initial["value"] = val
            enable_button(btn_save, False)
            dirty_lbl.config(text="Saved", fg=OK_GREEN)
            parent.after(1800, lambda: dirty_lbl.config(text="", fg=WARN)
                         if alive["page"] else None)

        btn_save.configure(command=_save_settings)
        _on_settings_change()

        # ── Row actions ────────────────────────────────────────────────────

        def _teach(part_number=None):
            saved = open_object_teach(parent, ctrl, part_number)
            if saved:
                record("PART_TAUGHT", "Camera %s, object" % number, part=saved)
                _refresh_table(select=saved)

        def _reteach():
            kind, value = _selection()
            if kind == "part":
                _teach(value)

        def _run_test():
            kind, value = _selection()
            if kind == "part" and ctrl.model_info(value) is not None:
                open_object_test(parent, ctrl, value, on_changed=_refresh_table)

        def _set_threshold():
            kind, value = _selection()
            if kind != "part":
                return
            info = ctrl.model_info(value)
            if info is None:
                return
            if open_threshold_dialog(parent, ctrl, value, info["threshold"]):
                record("THRESHOLD_CHANGED", "Camera %s, object: %.2f" % (number, ctrl.model_info(value)["threshold"]),
                       part=value)
                _refresh_table(select=value)

        def _map_orphan():
            kind, filename = _selection()
            if kind != "orphan":
                return
            pno = ask_part_number(
                parent, "Map Model File",
                "Part number that should use “%s”:" % filename,
                taken=set(ctrl.get_mapped_parts()))
            if not pno:
                return
            try:
                ctrl.map_model_file(pno, filename)
            except ValueError as e:
                messagebox.showerror("Map Model", str(e), parent=parent)
                return
            record("PART_TAUGHT", "Camera %s, object: uses the file %s" % (number, filename), part=pno)
            _refresh_table(select=pno)

        def _delete():
            kind, value = _selection()
            if kind == "orphan":
                if not confirm(
                        "Delete Model File",
                        "Permanently delete the unmapped file “%s”?" % value,
                        parent=parent):
                    return
                try:
                    os.remove(os.path.join(ctrl.models_dir, value))
                except OSError as e:
                    messagebox.showerror("Delete", str(e), parent=parent)
                    return
                record("CHECK_DELETED", "Camera %s, object: the unused file %s" % (number, value))
            elif kind == "part":
                if not confirm(
                        "Delete Dataset",
                        "Delete camera %s's object check for part “%s”?\n\n"
                        "Camera %s will no longer check this part for it on the line."
                        % (number, value, number), parent=parent):
                    return
                ctrl.delete_model(value)
                record("CHECK_DELETED", "Camera %s, object" % number, part=value)
            else:
                return
            _refresh_table()

        btn_teach = make_button(toolbar, "Teach New Part", BTN_SUCCESS,
                         command=lambda: _teach(None), pady=7)
        btn_teach.pack(side="left")
        btn_reteach = make_button(toolbar, "Re-teach", BTN_NEUTRAL,
                           command=_reteach, pady=7)
        btn_reteach.pack(side="left", padx=(8, 0))
        btn_test = make_button(toolbar, "Run Test", BTN_PRIMARY,
                        command=_run_test, pady=7)
        btn_test.pack(side="left", padx=(8, 0))
        btn_thresh = make_button(toolbar, "Threshold…", BTN_NEUTRAL,
                          command=_set_threshold, pady=7)
        btn_thresh.pack(side="left", padx=(8, 0))
        btn_del = make_button(toolbar, "Delete", BTN_DANGER,
                       command=_delete, pady=7)
        btn_del.pack(side="left", padx=(8, 0))
        btn_map.configure(command=_map_orphan)

        def _on_select(event=None):
            kind, value = _selection()
            is_part = kind == "part"
            info = ctrl.model_info(value) if is_part else None
            usable = info is not None
            for b, on in ((btn_reteach, is_part), (btn_test, usable),
                          (btn_thresh, usable), (btn_del, kind is not None)):
                enable_button(b, on)

            if kind == "orphan":
                detail_lbl.config(
                    text="Not mapped to any part number — production cannot use this file.",
                    fg=WARN)
                btn_map.pack(side="right")
            else:
                btn_map.pack_forget()
                if is_part and not usable:
                    detail_lbl.config(
                        text="Mapped file is missing from %s — re-teach this part."
                             % ctrl.models_dir,
                        fg=WARN)
                elif usable and info["threshold"] < 0.55:
                    detail_lbl.config(
                        text="This part passes at a %.2f match — near enough to accept any "
                             "frame. Raise it with “Threshold…”." % info["threshold"],
                        fg=WARN)
                elif is_part:
                    detail_lbl.config(
                        text="Run Test captures a live frame and judges it exactly as the "
                             "test cycle does.", fg=TXT_FAINT)
                else:
                    detail_lbl.config(text="", fg=TXT_FAINT)

        tree.bind("<<TreeviewSelect>>", _on_select)
        tree.bind("<Double-1>", lambda e: _run_test())
        tree.bind("<Delete>", lambda e: _delete())

        on_camera_changed[source].append(_refresh_table)
        return _refresh_table

    # ══ Stripe check: the painted stripes on the cable ════════════════════
    def _stripe_page(key, source):
        number = source[-1]
        check = stripe_check.for_camera(source)
        body = _page(key, "Camera %s checks the painted stripes on the cable: the cable's "
                          "colour, and each group's stripe count and colours." % number)

        s_card = make_card(body, "Stripe Parts",
                       "each part number's stripe groups, taught on camera %s" % number)
        s_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        sp = s_card.body
        s_toolbar = tk.Frame(sp, bg=PANEL)
        s_toolbar.pack(fill="x", pady=(0, 10))

        s_wrap = tk.Frame(sp, bg=PANEL)
        s_wrap.pack(fill="both", expand=True)
        s_heads = {"part": ("PART NUMBER", 120, "w"), "cable": ("CABLE", 65, "center"),
                   "stripes": ("STRIPES", 130, "w"), "groups": ("GROUPS", 69, "center"),
                   "size": ("TAUGHT AT", 92, "center"), "taught": ("TAUGHT", 158, "center"),
                   "status": ("STATUS", 125, "w")}
        stripe_tree = make_table(s_wrap, s_heads, stretch=("part", "stripes", "status"))

        s_detail = tk.Frame(sp, bg=PANEL, height=34)
        s_detail.pack(fill="x", pady=(8, 0))
        s_detail.pack_propagate(False)
        s_detail_lbl = tk.Label(s_detail, text="", bg=PANEL, fg=TXT_FAINT,
                                font=(FONT, 11), anchor="w")
        s_detail_lbl.pack(side="left", fill="x", expand=True)

        rail = _rail(body)

        # ── Right rail: how it judges ──────────────────────────────────────
        how_card = make_card(rail, "How It Judges")
        how_card.pack(fill="x", padx=(0, 6))
        for line in ("Each group has a cable ROI along the cable and a stripes ROI inside it.",
                     "A part passes when every group's cable colour, stripe count and stripe "
                     "colours match the good part it was taught from.",
                     "With one group, its stripes may sit anywhere along the cable ROI: the "
                     "marking needn't be in the same place on every cable.",
                     "On the line it needs several steady camera frames that agree.",
                     "NG: a wrong part. ERROR: a picture it can't judge reliably — blur, "
                     "glare, something over the cable or light unlike when it was taught."):
            tk.Label(how_card.body, text="•  " + line, bg=PANEL, fg=TXT_DIM,
                     font=(FONT, 10), wraplength=265, justify="left",
                     anchor="w").pack(fill="x", pady=(0, 6))
        tk.Frame(rail, bg=BG, height=12).pack(fill="x")

        def _stripe_status(model, cam):
            """(status, tag, explanation) for one part's stripe check."""
            size = model.get("frame_size")
            if stripe_check.needs_reteach(model):
                return ("Re-teach needed", "problem",
                        "Taught with the earlier stripe check — re-teach it before it is "
                        "used on the line.")
            if cam["enabled"] and size and tuple(size) != (cam["width"], cam["height"]):
                return ("Size differs", "problem",
                        "Taught at %d x %d, but camera %s is set to %d x %d — re-teach it, "
                        "or set camera %s back." % (size[0], size[1], number, cam["width"],
                                                    cam["height"], number))
            return ("Ready", "ready",
                    "Run Test judges camera %s exactly as the test cycle does." % number)

        def _stripe_selection():
            sel = stripe_tree.selection()
            return sel[0] if sel and sel[0] != "!none" else None

        def _on_stripe_select(event=None):
            pno = _stripe_selection()
            for b in (btn_s_reteach, btn_s_test, btn_s_del):
                enable_button(b, pno is not None)
            if pno is None:
                s_detail_lbl.config(text="", fg=TXT_FAINT)
                return
            _, tag, why = _stripe_status(check.load_model(pno) or {}, load_camera(source))
            s_detail_lbl.config(text=why, fg=WARN if tag == "problem" else TXT_FAINT)

        def _refresh_stripes(select=None):
            if not alive["page"]:
                return
            cam = load_camera(source)
            remembered = select or _stripe_selection()
            stripe_tree.delete(*stripe_tree.get_children())
            for pno in check.taught_parts():
                model = check.load_model(pno) or {}
                groups = stripe_check.groups_of(model)
                status, tag, _ = _stripe_status(model, cam)
                size = model.get("frame_size")
                stripe_tree.insert("", "end", iid=pno, tags=(tag,), values=(
                    pno,
                    ", ".join(sorted({g.get("body_colour", "?") for g in groups})) or "—",
                    " + ".join("%s × %s" % (g.get("stripe_colour", "?"),
                                            g.get("stripe_count", "?"))
                               for g in groups) or "—",
                    len(groups) or "—",
                    "%d x %d" % tuple(size) if size else "—",
                    str(model.get("created", "—")).replace("T", "  "),
                    status))
            if not stripe_tree.get_children():
                stripe_tree.insert("", "end", iid="!none", tags=("empty",),
                                   values=("—", "", "No parts taught yet", "", "", "",
                                           "Start with “Teach New Part”"))
            if remembered and stripe_tree.exists(remembered):
                stripe_tree.selection_set(remembered)
                stripe_tree.see(remembered)
            _on_stripe_select()

        def _stripe_teach(part_number=None):
            saved = open_stripe_teach(parent, check, part_number)
            if saved:
                record("PART_TAUGHT", "Camera %s, stripes" % number, part=saved)
                _refresh_stripes(select=saved)

        def _stripe_test():
            pno = _stripe_selection()
            if pno:
                open_stripe_test(parent, check, pno)

        def _stripe_delete():
            pno = _stripe_selection()
            if not pno or not confirm(
                    "Delete Stripe Check",
                    "Delete camera %s's stripe check for part “%s”?\n\n"
                    "Camera %s will no longer check this part's stripes on the line."
                    % (number, pno, number),
                    parent=parent):
                return
            check.delete_model(pno)
            record("CHECK_DELETED", "Camera %s, stripes" % number, part=pno)
            _refresh_stripes()

        btn_s_teach = make_button(s_toolbar, "Teach New Part", BTN_SUCCESS,
                           command=lambda: _stripe_teach(None), pady=7)
        btn_s_teach.pack(side="left")
        btn_s_reteach = make_button(s_toolbar, "Re-teach", BTN_NEUTRAL,
                             command=lambda: _stripe_teach(_stripe_selection()), pady=7)
        btn_s_reteach.pack(side="left", padx=(8, 0))
        btn_s_test = make_button(s_toolbar, "Run Test", BTN_PRIMARY,
                          command=_stripe_test, pady=7)
        btn_s_test.pack(side="left", padx=(8, 0))
        btn_s_del = make_button(s_toolbar, "Delete", BTN_DANGER,
                         command=_stripe_delete, pady=7)
        btn_s_del.pack(side="left", padx=(8, 0))
        stripe_tree.bind("<<TreeviewSelect>>", _on_stripe_select)
        stripe_tree.bind("<Double-1>", lambda e: _stripe_test())
        stripe_tree.bind("<Delete>", lambda e: _stripe_delete())

        on_camera_changed[source].append(_refresh_stripes)
        return _refresh_stripes

    # ══ Optical measurement: the cap (A) and the foam (B) ═════════════════
    def _optical_page(key, source):
        number = source[-1]
        check = optical_check.for_camera(source)
        body = _page(key, "Camera %s measures the cable optically: A, the cap from its tip to "
                          "the foam, and B, the foam's length, each against its limits." % number)

        o_card = make_card(body, "Optically Measured Parts",
                       "each part number's cap, inspection area and limits, taught on camera %s"
                       % number)
        o_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        op = o_card.body
        o_toolbar = tk.Frame(op, bg=PANEL)
        o_toolbar.pack(fill="x", pady=(0, 10))

        o_wrap = tk.Frame(op, bg=PANEL)
        o_wrap.pack(fill="both", expand=True)
        o_heads = {"part": ("PART NUMBER", 120, "w"), "a": ("A CAP (mm)", 100, "center"),
                   "b": ("B FOAM (mm)", 106, "center"), "side": ("CAP AT", 64, "center"),
                   "size": ("TAUGHT AT", 92, "center"), "taught": ("TAUGHT", 158, "center"),
                   "status": ("STATUS", 128, "w")}
        o_tree = make_table(o_wrap, o_heads, stretch=("part", "status"))

        o_detail = tk.Frame(op, bg=PANEL, height=34)
        o_detail.pack(fill="x", pady=(8, 0))
        o_detail.pack_propagate(False)
        o_detail_lbl = tk.Label(o_detail, text="", bg=PANEL, fg=TXT_FAINT,
                                font=(FONT, 11), anchor="w")
        o_detail_lbl.pack(side="left", fill="x", expand=True)

        rail = _rail(body)

        # ── Right rail: calibration ────────────────────────────────────────
        oc_card = make_card(rail, "Calibration")
        oc_card.pack(fill="x", padx=(0, 6))
        oc_value = value_row(oc_card.body, "mm per pixel", "—", mono=True)
        oc_size = value_row(oc_card.body, "Set at", "—", mono=True)
        oc_note = tk.Label(oc_card.body, text="", bg=PANEL, fg=TXT_FAINT, font=(FONT, 10),
                           wraplength=265, justify="left", anchor="w")
        oc_note.pack(fill="x", pady=(6, 0))
        make_button(oc_card.body, "Calibrate…", BTN_NEUTRAL,
             command=lambda: _o_calibrate()).pack(anchor="w", pady=(8, 0))

        # ── Right rail: how it judges ──────────────────────────────────────
        how_card = make_card(rail, "How It Judges")
        how_card.pack(fill="x", padx=(0, 6), pady=(12, 0))
        for line in ("Calibrate once: click two points at the cable's height whose distance "
                     "apart you know, and type that distance.",
                     "Each part has an inspection area around the whole cable, and a box "
                     "drawn tightly around its cap from the tip. The cap is found by its "
                     "shape, and must be the colour of the cap it was taught with.",
                     "A runs from the cap's tip to where the foam starts; B is the foam's "
                     "length.",
                     "OK when A and B are both within their limits. NG: either is out. "
                     "ERROR: the cap is another colour than taught, or the cap or the foam couldn't be found or measured reliably.",
                     "Calibrate again after moving or refocusing the camera, or changing its "
                     "resolution; re-teach a part whose cap design changes."):
            tk.Label(how_card.body, text="•  " + line, bg=PANEL, fg=TXT_DIM,
                     font=(FONT, 10), wraplength=265, justify="left",
                     anchor="w").pack(fill="x", pady=(0, 6))
        tk.Frame(rail, bg=BG, height=12).pack(fill="x")

        def _paint_o_scale(cam):
            scale = check.load_scale()
            if scale is None:
                oc_value.config(text="Not calibrated", fg=WARN)
                oc_size.config(text="—", fg=TXT_FAINT)
                oc_note.config(text="The saved scale was not made from two points and isn't used "
                                    "— calibrate again. Parts needn't be re-taught."
                                    if check.scale_outdated() else
                                    "Calibrate before teaching a part.", fg=WARN)
                return
            oc_value.config(text="%.4f" % scale["mm_per_px"], fg=TXT)
            oc_size.config(text="%d x %d" % tuple(scale["frame_size"]), fg=TXT)
            if cam["enabled"] and tuple(scale["frame_size"]) != (cam["width"], cam["height"]):
                oc_note.config(text="Camera %s is now set to %d x %d — calibrate again."
                                    % (number, cam["width"], cam["height"]), fg=WARN)
                return
            when = str(scale.get("created", "")).replace("T", " ")
            oc_note.config(text="From two points %g mm apart, %d px, %s."
                                % (scale["value_mm"], scale["length_px"], when), fg=TXT_FAINT)

        def _o_status(model, cam):
            """(status, tag, explanation) for one part's optical measurement."""
            size = tuple(model.get("frame_size") or ())
            scale = check.load_scale()
            if scale is None:
                return ("Not calibrated", "problem",
                        "Camera %s is not calibrated — calibrate it before this part is "
                        "measured on the line." % number)
            if tuple(scale["frame_size"]) != size:
                return ("Calibration differs", "problem",
                        "Taught at %d x %d, but the calibration was made at %d x %d — "
                        "calibrate again at %d x %d, or re-teach."
                        % (size + tuple(scale["frame_size"]) + size))
            if cam["enabled"] and size != (cam["width"], cam["height"]):
                return ("Size differs", "problem",
                        "Taught at %d x %d, but camera %s is set to %d x %d — re-teach it, "
                        "or set camera %s back." % (size[0], size[1], number, cam["width"],
                                                    cam["height"], number))
            return ("Ready", "ready",
                    "Run Test measures camera %s exactly as the test cycle does." % number)

        def _o_selection():
            sel = o_tree.selection()
            return sel[0] if sel and sel[0] != "!none" else None

        def _on_o_select(event=None):
            pno = _o_selection()
            for b in (btn_o_reteach, btn_o_test, btn_o_del):
                enable_button(b, pno is not None)
            if pno is None:
                o_detail_lbl.config(text="", fg=TXT_FAINT)
                return
            _, tag, why = _o_status(check.load_model(pno) or {}, load_camera(source))
            o_detail_lbl.config(text=why, fg=WARN if tag == "problem" else TXT_FAINT)

        def _refresh_optical(select=None):
            if not alive["page"]:
                return
            cam = load_camera(source)
            _paint_o_scale(cam)
            remembered = select or _o_selection()
            o_tree.delete(*o_tree.get_children())
            for pno in check.taught_parts():
                model = check.load_model(pno)
                if model is None:
                    continue
                status, tag, _ = _o_status(model, cam)
                a, b = optical_check.describe(model)
                size = model.get("frame_size")
                o_tree.insert("", "end", iid=pno, tags=(tag,), values=(
                    pno, a, b, model.get("cap_side", "—"),
                    "%d x %d" % tuple(size) if size else "—",
                    str(model.get("created", "—")).replace("T", "  "),
                    status))
            if not o_tree.get_children():
                o_tree.insert("", "end", iid="!none", tags=("empty",),
                              values=("—", "", "No parts taught yet", "", "", "",
                                      "Start with “Teach New Part”"))
            if remembered and o_tree.exists(remembered):
                o_tree.selection_set(remembered)
                o_tree.see(remembered)
            _on_o_select()

        def _o_calibrate():
            if open_optical_scale(parent, check):
                record("CAMERA_CALIBRATED", "Camera %s, optical measurement" % number)
                _refresh_optical()

        def _o_teach(part_number=None):
            saved = open_optical_teach(parent, check, part_number)
            if saved:
                record("PART_TAUGHT", "Camera %s, optical measurement" % number, part=saved)
                _refresh_optical(select=saved)

        def _o_test():
            pno = _o_selection()
            if pno:
                open_optical_test(parent, check, pno)

        def _o_delete():
            pno = _o_selection()
            if not pno or not confirm(
                    "Delete Optical Measurement",
                    "Delete camera %s's optical measurement for part “%s”?\n\n"
                    "Camera %s will no longer measure this part's cap and foam on the line."
                    % (number, pno, number),
                    parent=parent):
                return
            check.delete_model(pno)
            record("CHECK_DELETED", "Camera %s, optical measurement" % number, part=pno)
            _refresh_optical()

        btn_o_teach = make_button(o_toolbar, "Teach New Part", BTN_SUCCESS,
                           command=lambda: _o_teach(None), pady=7)
        btn_o_teach.pack(side="left")
        btn_o_reteach = make_button(o_toolbar, "Re-teach", BTN_NEUTRAL,
                             command=lambda: _o_teach(_o_selection()), pady=7)
        btn_o_reteach.pack(side="left", padx=(8, 0))
        btn_o_test = make_button(o_toolbar, "Run Test", BTN_PRIMARY,
                          command=_o_test, pady=7)
        btn_o_test.pack(side="left", padx=(8, 0))
        btn_o_del = make_button(o_toolbar, "Delete", BTN_DANGER,
                         command=_o_delete, pady=7)
        btn_o_del.pack(side="left", padx=(8, 0))
        o_tree.bind("<<TreeviewSelect>>", _on_o_select)
        o_tree.bind("<Double-1>", lambda e: _o_test())
        o_tree.bind("<Delete>", lambda e: _o_delete())

        on_camera_changed[source].append(_refresh_optical)
        return _refresh_optical

    builders = {"object": _object_page, "stripes": _stripe_page,
                "optical": _optical_page}
    refreshes = [builders[kind](key, source) for key, source, kind, _ in _TABS]

    # ── Teardown ───────────────────────────────────────────────────────────
    def _on_destroy(event):
        if event.widget is content:
            alive["page"] = False

    content.bind("<Destroy>", _on_destroy)

    _show_tab(shown["tab"])
    for refresh in refreshes:
        refresh()
    for source in ("cam1", "cam2"):
        _refresh_camera(source)
