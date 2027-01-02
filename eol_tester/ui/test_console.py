from __future__ import annotations

import math
import queue
import tkinter as tk
from collections import Counter
from datetime import date
from functools import partial
from tkinter import font, messagebox, ttk
from typing import Any

from .. import engine as events
from ..data.actions import LOGIN, REFUSED
from ..data.tests import SCAN_MISSING, SCAN_NG
from ..domain import DEVICES, LENGTH_DEVICES, LOAD_DEVICES, CameraResult, Spec, SpecResult
from ..engine import Cameras, SessionSetup, TestEngine
from ..hardware.rig import RigError
from ..hardware.simulator import SimulatedRig
from ..printing import PrintError
from ..session import SessionError, build_engine
from ..station_files import StationFileError
from ..vision import config as vision_config
from . import theme
from .app import App, Screen, add_back_button
from .camera_view import CameraPopup, CameraView
from .chart import SURFACE as CHART_SURFACE
from .chart import HourChart, LineChart
from .login import ask_login
from .part_picture import PartPicture
from .widgets import EDGE, AlertBar, Card, Column, Lamp, ScanEntry, Table, confirm

SCAN_LIMIT_MS = 1500  # a label scan is taken as complete this long after it began
SPEC_SIZES = range(22, 9, -1)  # of the text in the table of the limits, the best first
SPEC_ROWS = len(DEVICES)  # the most a part can have: there is always room for them
SPEC_SHARE = 0.7  # of the height that the table of the limits has together with the list of cables
NEXT_MODEL = "CLICK HERE TO MOVE TO NEXT MODEL"

# Lamp -> (name of the OK coil, name of the NG coil)
LAMPS = {
    "AUTO": ("auto", None),
    "HOME": ("home", None),
    "1st PULL\nLoad": ("pull1_ok", "pull1_ng"),
    "2nd PULL\nLength": ("pull2_ok", "pull2_ng"),
    "TEST\nRESULT": ("result_ok", "result_ng"),
}
CAMERA_COLOURS = {
    "PASS": theme.GOOD,
    "NG": theme.BAD,
    "ERROR": theme.WARNING,
    "NO CABLE": theme.WARNING,
    "ON": theme.IDLE,
    "OFF": theme.OFF,
}


class TestScreen(Screen):
    __test__ = False
    title = "Test"

    def __init__(self, app: App):
        super().__init__(app)
        self._engine: TestEngine | None = None
        self._setup: SessionSetup | None = None
        self._rig: Any = None
        self._events: queue.Queue[Any] = queue.Queue()
        self._last_trace_code = ""
        self._closing = False
        self._ending = False
        self._has_ended = False  # the ending cable was rejected: the next part can begin
        self._is_asking = False  # whether to leave
        self._views: dict[str, CameraView] = {}  # CAM1 and CAM2
        self._streams: dict[str, Any] = {}  # cam1, cam2 -> its live picture, until a session has the camera
        self._checks: list[tuple[str, str]] = []  # CAM1 or CAM2, and what it checks on this part
        self._cameras_are_ahead = False  # they look at the next cable already
        self._sensors: dict[str, bool] = {}  # of the fixture, as the picture shows them
        self._popup: tk.Toplevel | None = None

        self.columnconfigure(0, weight=11, uniform="half")
        self.columnconfigure(1, weight=10, uniform="half")
        self.rowconfigure(1, weight=1)
        self._build_top()
        left, right = ttk.Frame(self), ttk.Frame(self)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        right.grid(row=1, column=1, sticky="nsew")
        self._build_machine(left)
        self._build_results(right)

    def on_show(self) -> None:
        self._employee.open()
        self._say("Enter your employee code")
        self._handle_events()
        self.after(200, self._open_cameras)  # once the page is in view: it can take a moment

    # ----- layout -----

    def _build_top(self) -> None:
        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        add_back_button(self, top).pack(side="left", fill="y", padx=(0, 12))
        # Only for the mouse: a key, or a scanner that sends one, must not start the machine.
        self._start = ttk.Button(top, text="▶ START", style="Start.TButton", takefocus=False, command=self._press_start)
        self._start.pack(side="right", fill="y", padx=(10, 0))
        self._start.state(["disabled"])
        self._message = tk.Label(top, background=theme.INK, foreground="#ffffff", font="EolTitle", padx=14, pady=2)
        self._message.pack(side="left", fill="both", expand=True)

    def _build_machine(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=4)
        parent.rowconfigure(2, weight=5)
        # The alert takes its space from the picture alone: the lamps and charts below must not move
        # each time one comes or goes. So this part has a height of its own, whatever it contains.
        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="nsew")
        top.columnconfigure(0, weight=1)
        top.rowconfigure(2, weight=1)
        self._alerts = AlertBar(top)
        self._alerts.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._alerts.grid_remove()
        self._part_name = ttk.Label(top, text="No part yet", style="Heading.TLabel", anchor="center")
        self._part_name.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        self._picture = PartPicture(top)
        self._picture.grid(row=2, column=0, sticky="nsew")
        self._picture.set_note("The picture of the part appears here.")
        top.grid_propagate(False)
        top.configure(height=self._part_name.winfo_reqheight() + 6 + 112)  # and more if there is room

        lamps = ttk.Frame(parent)
        lamps.grid(row=1, column=0, sticky="ew", pady=8)
        self._lamps: dict[str, Lamp] = {}
        for column, name in enumerate([*LAMPS, "CAMERA"]):
            lamps.columnconfigure(column, weight=1, uniform="lamp")
            lamp = Lamp(lamps, "CAMERA\n–" if name == "CAMERA" else name, height=2)
            lamp.grid(row=0, column=column, sticky="nsew", padx=2)
            self._lamps[name] = lamp

        charts = tk.Frame(parent, background=CHART_SURFACE, highlightthickness=1, highlightbackground=theme.LINE)
        charts.grid(row=2, column=0, sticky="nsew")
        charts.columnconfigure(0, weight=1)
        self._load_chart = LineChart(charts, "LOAD - GRAPH", LOAD_DEVICES, empty=(0, 100))
        self._length_chart = LineChart(charts, "LENGTH - GRAPH", LENGTH_DEVICES, empty=(-5, 5))
        self._hour_chart = HourChart(charts, "UPH - GRAPH (OK CABLES PER HOUR)")
        for row, chart in enumerate((self._load_chart, self._length_chart, self._hour_chart)):
            charts.rowconfigure(row, weight=1, uniform="chart")
            chart.grid(row=row, column=0, sticky="nsew")
        if self.context.simulated:
            self._build_simulator(parent)

    def _build_results(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)  # gives way first, so that the codes below stay in view
        self._spec_table = Table(
            parent,
            [
                Column("description", "DESCRIPTION", 150, "w"),
                Column("device", "DEVICE", 60),
                Column("unit", "UNIT", 50),
                Column("minimum", "MIN", 60),
                Column("maximum", "MAX", 60),
                Column("actual", "ACTUAL", 80),
                Column("result", "RESULT", 70),
            ],
            height=SPEC_ROWS,
            style="Spec.Treeview",
            has_grid=True,
        )
        self._spec_table.grid(row=0, column=0, sticky="ew")
        self._spec_size = 0
        self._spec_look: tuple[int, int, int] | None = None
        parent.bind("<Configure>", lambda _: self._fit_specs())

        # The cameras, and beside them the label scan and the lot.
        middle = ttk.Frame(parent)
        middle.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        middle.bind("<Configure>", lambda _: self._fit_specs())
        middle.rowconfigure(1, weight=1)
        for column, weight in enumerate((1, 1, 2)):
            middle.columnconfigure(column, weight=weight, uniform="middle")
        for column, source in enumerate(vision_config.SOURCES):
            view = CameraView(middle, f"CAMERA {column + 1}", partial(self._stream, source))
            view.grid(row=0, rowspan=2, column=column, sticky="nsew", padx=(0, 6))
            self._views[source.upper()] = view
        self._show_idle_cameras()

        scan = tk.LabelFrame(middle, background=theme.BACKGROUND, borderwidth=1, relief="groove", padx=5, pady=4)
        scan.grid(row=0, column=2, sticky="ew")
        # Only for the mouse: a key, or a scanner that sends one, must not switch it.
        self._scan_is_on = tk.BooleanVar(self)
        self._scan_switch = ttk.Checkbutton(
            scan, variable=self._scan_is_on, style="Scan.TCheckbutton", takefocus=False, command=self._switch_scan
        )
        scan.configure(labelwidget=self._scan_switch)
        self._show_scan_setting()
        self._scan = ScanEntry(
            scan,
            on_submit=lambda text: self._engine.submit_scan(text),
            on_first_key=lambda: self._engine.scan_started(),
            submit_after_ms=SCAN_LIMIT_MS,
            font="EolLarge",
            width=10,
        )
        self._scan.pack(fill="x")
        self._scan.close()

        card = Card(middle, "Current lot")
        card.configure(padding=(12, 6, 12, 8))
        card.grid(row=1, column=2, sticky="nsew", pady=(6, 0))
        self._lot_count = ttk.Label(card.head, text="–", style="Card.Bold.TLabel")
        self._lot_count.pack(side="right")
        self._lot_bar = ttk.Progressbar(card.head, style="Horizontal.TProgressbar", length=60)
        self._lot_bar.pack(side="left", fill="x", expand=True, padx=12)
        lot = ttk.Frame(card.body, style="Body.TFrame")
        lot.pack(fill="x")
        lot.columnconfigure((1, 3), weight=1)
        self._lot_values: dict[str, ttk.Label] = {}
        for name, row, column in (("Lot no.", 0, 0), ("OK today", 0, 2), ("First code", 1, 0), ("Last code", 2, 0)):
            ttk.Label(lot, text=name, style="Card.Muted.TLabel", font="EolSmall").grid(
                row=row, column=column, sticky="w", padx=(0, 8)
            )
            self._lot_values[name] = ttk.Label(lot, text="–", style="Card.Bold.TLabel")
            self._lot_values[name].grid(row=row, column=column + 1, columnspan=3 if row else 1, sticky="w")

        self._cables = Table(
            parent,
            [Column("TD_LOT_NUMBER", "LOT NO.", 75)]
            + [Column(device, device, 48) for device in DEVICES]
            + [
                Column("CAM1", "CAM", 50),
                Column("CAM2", "CAM2", 55),
                Column("TD_OVERALL_STATUS", "RESULT", 60),
                Column("TD_BARCODE_SCAN_RESULT", "SCAN", 50),
            ],
            height=5,
            style="Compact.Treeview",
            empty="The good cables of today appear here.",
        )
        self._cables.grid(row=2, column=0, sticky="nsew", pady=(6, 0))
        self._build_codes(parent).grid(row=3, column=0, sticky="ew", pady=(6, 0))

    def _build_codes(self, parent: ttk.Frame) -> ttk.Frame:
        """The way from part to part, in the order and the colours of EOL_TESTER."""
        row = ttk.Frame(parent)
        for column, weight in enumerate((5, 2, 3)):
            row.columnconfigure(column, weight=weight, uniform="codes")
        # Made in the order in which they are used, which the Tab key follows.
        options = dict(font="EolLarge", justify="center", width=4)
        self._employee = ScanEntry(
            row, self._check_employee, watermark="EMPLOYEE CODE", colour=theme.YELLOW, style="Employee.TEntry", **options
        )
        self._employee.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        self._alc = ScanEntry(
            row, self._start_session, watermark="ALC CODE", colour=theme.AQUA, style="Alc.TEntry", **options
        )
        self._alc.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self._alc.close()
        self._next = ttk.Button(row, text=NEXT_MODEL, style="Next.TButton", command=self._next_model)
        self._next.grid(row=0, column=0, sticky="nsew")
        self._next.state(["disabled"])
        self._next.bind("<Configure>", lambda event: self._fit_next(event.width))
        return row

    def _fit_next(self, width: int) -> None:
        fits = font.nametofont("EolCard", self).measure(NEXT_MODEL) + 24 <= width
        style, best = ttk.Style(self), "EolCard" if fits else "EolHead"
        if style.lookup("Next.TButton", "font") != best:
            style.configure("Next.TButton", font=best)

    def _build_simulator(self, parent: ttk.Frame) -> None:
        box = ttk.Frame(parent)
        box.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(box, text="Simulate:", style="Bold.TLabel").pack(side="left")
        for text, command in (
            ("Good cable", lambda: self._simulate(good=True)),
            ("Bad cable", lambda: self._simulate(good=False)),
            ("Scan label", lambda: self._simulate_scan(self._last_trace_code)),
            ("Scan wrong label", lambda: self._simulate_scan("WRONG-LABEL")),
        ):
            ttk.Button(box, text=text, command=command).pack(side="left", padx=3)

    def _simulate(self, good: bool) -> None:
        if self._engine and isinstance(self._rig, SimulatedRig):
            self._rig.run_cable(self._setup.model.specs, good)

    def _press_start(self) -> None:
        if self._engine:
            self._engine.press_start()
        self._show_start()

    def _show_start(self) -> None:
        can_start = self._engine is not None and self._engine.can_start
        self._start.state(["!disabled" if can_start else "disabled"])

    def _simulate_scan(self, text: str) -> None:
        if not self._scan.instate(["disabled"]):
            self._scan.text.set(text)
            self._scan.submit()

    # ----- the scan of the printed labels, on or off -----

    def _show_scan_setting(self) -> None:
        is_on = self.context.config.label_scan
        self._scan_is_on.set(is_on)
        self._scan_switch.configure(text="PRINTED LABEL SCAN" if is_on else "PRINTED LABEL SCAN - OFF")

    def _switch_scan(self) -> None:
        """For those who can log in. It stays as it is set, also after a restart."""
        wanted = self._scan_is_on.get()
        self._show_scan_setting()  # until somebody has logged in
        config, word = self.context.config, "on" if wanted else "off"
        user = ask_login(self, self.context.employees, f"to switch the label scan {word}")
        for box in (self._scan, self._employee, self._alc):  # the one that was waiting for a code
            if box.instate(["!disabled"]):
                box.focus_set()
                break
        if user is None:
            return
        config.label_scan = wanted
        try:
            config.save()
        except OSError as error:
            config.label_scan = not wanted
            messagebox.showerror(
                "Printed label scan", f"The setting could not be saved, so nothing has changed.\n\n{error}", parent=self
            )
            return
        if self._engine:
            self._engine.scans_label = wanted
        self._show_scan_setting()
        part = self._setup.model.part_number if self._setup else ""
        self.context.actions.add("LABEL_SCAN_" + word.upper(), employee=user, part=part)

    # ----- starting -----

    def _check_employee(self, code: str) -> None:
        """Those registered in Admin may test, and those in the station's own list."""
        registered = self.context.employees.registered_number(code)
        try:
            allowed = registered or code in self.context.files.employee_codes()
        except StationFileError as error:
            self.context.actions.add(REFUSED, "Test cables: not registered", employee=code)
            self._alerts.add(
                "Not authorized", f"Employee code {code} is not registered in Admin, and {error}."
            )
            return
        if not allowed:
            self.context.actions.add(REFUSED, "Test cables: not authorized", employee=code)
            self._employee.clear()
            self._alerts.add(
                "Not authorized",
                f"Employee code {code} is NOT AUTHORIZED to operate this machine. Please consult the supervisor.",
            )
            return
        self._alerts.clear()
        self._employee.lock()
        if registered:
            self._employee.text.set(registered)
        self.context.actions.add(LOGIN, "Test cables", employee=registered or code)
        self._alc.open()
        self._say("Scan the ALC code")

    def _start_session(self, alc_code: str) -> None:
        self._alc.lock()
        self._say("Connecting to the machine…")
        self.update_idletasks()
        try:
            rig = self.context.create_rig()
            engine, setup = build_engine(
                config=self.context.config,
                database=self.context.database,
                files=self.context.files,
                rig=rig,
                printer=self.context.printer,
                alc_code=alc_code,
                employee_code=self._employee.get().strip(),
                emit=self._events.put,
            )
            self._setup = setup
            self._show_part(setup, engine.cameras)
            engine.start()
        except Exception as error:
            self._show_idle_cameras()
            self._lamps["CAMERA"].set(theme.IDLE, "CAMERA\n–")
            self._alc.open()
            self._say("Scan the ALC code")
            if not isinstance(error, (SessionError, RigError, StationFileError)):
                raise
            self._alerts.add("Cannot start", str(error), key="start")
            return
        self._engine, self._rig = engine, rig
        if not engine.has_start_button:
            self._start.pack_forget()
        elif isinstance(rig, SimulatedRig):  # which gets the cable that is asked for
            rig.connect_start_button(
                setup.push_button.address, lambda: rig.run_cable(setup.model.specs, not engine.expects_ng_cable)
            )
        if engine.cameras:  # the session has opened them too, so the picture goes on
            self._release_cameras(*engine.cameras.checks)
        self._next.state(["!disabled"])
        self._alerts.clear()
        self._record("TEST_STARTED")

    def _record(self, action: str) -> None:
        model = self._setup.model
        self.context.actions.add(
            action,
            f"{model.model_name}, ALC {model.alc_code}",
            employee=self._employee.get().strip(),
            part=model.part_number,
        )

    def _show_part(self, setup: SessionSetup, cameras: Cameras | None) -> None:
        model = setup.model
        self._part_name.configure(text=f"{model.model_name} - {model.part_number}")
        self._picture.set_image(model.image_path)
        self._checks = [
            (source.upper(), check) for source, checks in (cameras.checks if cameras else {}).items() for check in checks
        ]
        self._picture.set_labels(model.sensors if setup.sensor_addresses else [])
        self._show_checks()
        self._fit_specs()
        self._show_specs(None)

        used = {spec.device for spec in model.specs} | {"L1", "P1", "P2"}
        shown = {"TD_LOT_NUMBER", "CAM1", "TD_OVERALL_STATUS", "TD_BARCODE_SCAN_RESULT"} | used
        if cameras and "cam2" in cameras.checks:
            shown.add("CAM2")
        self._cables.show_columns(shown)
        points = self.context.records.recent_readings(model.part_number, date.today())
        for chart in (self._load_chart, self._length_chart):
            chart.show_series([d for d in DEVICES if d in used])
            chart.load(points)
        self._show_cables()
        for source, checks in (cameras.checks if cameras else {}).items():
            self._views[source.upper()].show_part(checks)

    # ----- the cameras while no part is tested -----

    def _open_cameras(self) -> None:
        """Show each camera that is set up from the start, also one that does not check the cables."""
        devices = {source: vision_config.load_camera_config(source) for source in self._idle_sources()}
        if not any(device[0] >= 0 for device in devices.values()):
            return
        from ..vision import camera

        for source, device in devices.items():
            if device[0] >= 0 and source not in self._streams:
                self._streams[source] = camera.acquire(*device)

    def _idle_sources(self) -> list[str]:
        """The cameras that the session, if there is one, does not use."""
        used = self._engine.cameras.checks if self._engine and self._engine.cameras else ()
        return [source for source in vision_config.SOURCES if source not in used]

    def _show_idle_cameras(self) -> None:
        for source in vision_config.SOURCES:
            is_set_up = vision_config.load_camera_config(source)[0] >= 0
            self._views[source.upper()].show_idle(vision_config.camera_on(source), is_set_up)

    def _stream(self, source: str) -> Any:
        if self._engine and self._engine.cameras and source in self._engine.cameras.checks:
            return self._engine.cameras.stream(source)
        return self._streams.get(source)

    def _release_cameras(self, *sources: str) -> None:
        for source in sources:
            if stream := self._streams.pop(source, None):
                stream.release()

    def destroy(self) -> None:
        self._release_cameras(*self._streams)
        super().destroy()

    # ----- showing -----

    def _say(self, text: str, colour: str = theme.INK) -> None:
        self._message.configure(text=text, background=colour)

    def _fit_specs(self) -> None:
        """Show the limits as large as their frame allows: they are read from a distance.

        The height of the frame follows from the window alone. With every part, and without one,
        it is the same, and the rows share it.
        """
        table, parent = self._spec_table, self._spec_table.master
        specs = [_spec_row(spec) for spec in self._setup.model.specs] if self._setup else []
        rows = len(specs) or SPEC_ROWS
        texts = [*specs, {"actual": "unreadable", "result": "PASS"}]
        width, room = parent.winfo_width() - 4, parent.winfo_height()
        picture = min((width // 4 - 18) * 9 // 16, max((room - 400) // 2, 50))
        for view in self._views.values():
            view.set_picture_height(picture)
        for other in parent.grid_slaves():
            above, below = _pair(other.grid_info()["pady"])
            room -= above + below + (0 if other in (table, self._cables) else other.winfo_reqheight())
        head_font = font.nametofont("EolBold", self)
        family = head_font.actual("family")
        least = font.Font(self, font=(family, SPEC_SIZES[-1])).metrics("linespace") + SPEC_SIZES[-1] // 2
        head = head_font.metrics("linespace") + 2 * 5 + 2 * EDGE  # with its padding, and the outline
        body = max(int(room * SPEC_SHARE) - head, SPEC_ROWS * least)
        row_height = body // rows
        for size in SPEC_SIZES:
            text_font = font.Font(self, font=(family, size))
            if text_font.metrics("linespace") + size // 2 > row_height:
                continue
            widths = {
                column.key: 20 + max(
                    head_font.measure(column.title), *(text_font.measure(row.get(column.key, "")) for row in texts)
                )
                for column in table.columns
            }  # fmt: skip
            too_wide = sum(widths.values()) - width
            if too_wide <= 0:
                break
        if too_wide > 0:  # cut a long description short, never the values
            widths["description"] = max(widths["description"] - too_wide, 40)
        look = (size, row_height, body % rows)
        if look != self._spec_look:
            self._spec_size, self._spec_look = size, look
            style = ttk.Style(self)
            style.configure("Spec.Treeview", rowheight=row_height, font=(family, size))
            # What is left after equal rows goes to the heading.
            style.configure("Spec.Treeview.Heading", padding=(4, 5, 4, 5 + body % rows))
        table.tree.configure(height=rows)
        table.set_widths(widths)
        table.set_grid(row_height, head - 2 * EDGE + body % rows)

    def _show_specs(self, results: list[SpecResult] | None) -> None:
        rows = []
        for index, spec in enumerate(self._setup.model.specs):
            row = _spec_row(spec)
            if results:
                actual = results[index].actual
                row["actual"] = "unreadable" if math.isnan(actual) else f"{actual:.2f}"
                row["result"] = "PASS" if results[index].ok else "NG"
            rows.append(row)
        colours = {"PASS": ("good",), "NG": ("bad",)}
        self._spec_table.show(rows, tags=lambda _, row: colours.get(row.get("result"), ()))

    def _show_cables(self) -> None:
        rows = self.context.records.good_cables(self._setup.model.part_number, date.today())
        # Alternate the background every five cables, counted from the first of the day.
        self._cables.show(
            rows, tags=lambda index, _: ("band",) if (len(rows) - 1 - index) // 5 % 2 == 0 else ()
        )
        self._hour_chart.show(Counter(row["TD_DATETIME"].hour for row in rows))

    def _show_machine(self, status: events.MachineStatus) -> None:
        for name, (ok, ng) in LAMPS.items():
            on, bad = status.coils[ok], bool(ng and status.coils[ng])
            self._lamps[name].set(theme.GOOD if on else theme.BAD if bad else theme.IDLE)
        if not self._checks:  # the camera of the PLC counts only where ours check nothing
            self._show_camera_lamp(status.camera)
        if status.sensors != self._sensors:  # it arrives several times a second: draw only what is new
            self._sensors = status.sensors
            self._picture.set_labels(self._setup.model.sensors, status.sensors)

    def _show_camera_lamp(self, state: str) -> None:
        self._lamps["CAMERA"].set(CAMERA_COLOURS[state], f"CAMERA\n{state}")

    def _show_checks(self, results: list[CameraResult] | None = None) -> None:
        """The camera checks on the picture of the part, in place of the sensors, and in the lamp."""
        if not self._checks:
            return
        found = {
            (result.camera, reading.check): "NO CABLE" if result.no_cable else reading.verdict
            for result in results or [] for reading in result.readings
        }  # fmt: skip
        self._picture.set_checks([(*check, found.get(check, "")) for check in self._checks])
        states = ("NO CABLE", "NG", "ERROR", "PASS")  # the worst of all checks
        self._show_camera_lamp(next((state for state in states if state in found.values()), "ON"))

    def _show_verdict(self, ok: bool, cameras: tuple[CameraResult, ...]) -> None:
        if ok:
            self._say("PASS", theme.GOOD)
        elif any(camera.no_cable for camera in cameras):
            self._say("NG - NO CABLE", theme.WARNING)
        else:
            failed = " and ".join(camera.camera for camera in cameras if not camera.ok)
            self._say(f"NG - {failed}" if failed else "NG", theme.BAD)

    def _show_camera_results(self, results: list[CameraResult]) -> None:
        self._show_checks(results)
        for result in results:
            self._views[result.camera].show_result(result)
        if self._popup is not None:
            self._popup.destroy()
            self._popup = None
        if not all(result.ok for result in results):
            self._popup = CameraPopup(self, results)

    def _show_lot(self, progress) -> None:
        self._lot_values["Lot no."].configure(text=progress.lot_number)
        self._lot_values["OK today"].configure(text=progress.total_today)
        self._lot_values["First code"].configure(text=progress.first_trace_code or "–")
        self._lot_values["Last code"].configure(text=progress.last_trace_code or "–")
        self._lot_bar.configure(maximum=progress.size, value=progress.count)
        self._lot_count.configure(text=f"{progress.count} / {progress.size}")

    # ----- engine events -----

    def _handle_events(self) -> None:
        if self._closing:  # what is still in the queue belongs to can_leave()
            return
        try:
            while True:
                self._handle(self._events.get_nowait())
        except queue.Empty:
            pass
        finally:
            self._show_start()
            self.after(50, self._handle_events)

    def _handle(self, event: Any) -> None:
        match event:
            case events.MachineStatus():
                self._show_machine(event)
            case events.Message(text, is_bad):
                self._say(text, theme.BAD if is_bad else theme.INK)
            case events.Alert(title, text):
                self._alerts.add(title, text)
            case events.RigFault(text, source):
                if text:
                    self._alerts.add("Machine", text, key=("fault", source))
                else:
                    self._alerts.remove(("fault", source))
            case events.Prompt(title, text):
                messagebox.showinfo(title, text, parent=self)
                self._engine.acknowledge()
            case events.CamerasChecking(is_next):
                self._cameras_are_ahead = is_next
                self._show_checks()
                for view in self._views.values():
                    view.show_checking()
            case events.CamerasJudged(results):
                self._show_camera_results(results)
            case events.Judged(results, ok, cameras):
                self._alerts.remove("scan")  # it was about the previous cable
                self._show_specs(results)
                self._next.state(["disabled"])
                self._scan_switch.state(["disabled"])  # until the cable is finished
                if not self._engine.expects_ng_cable:
                    self._show_verdict(ok, cameras)
            case events.CableSaved(ok, readings, trace_code):
                self._load_chart.add(readings)
                self._length_chart.add(readings)
                if ok:
                    self._last_trace_code = trace_code
                    self._show_cables()
            case events.ScanWindow(is_open):
                if is_open:
                    if self.app.login:  # somebody is about to switch the scan: this label comes first
                        self.app.login.destroy()
                    self._scan.open()
                    self._say("PASS - scan the printed label", theme.GOOD)
                else:
                    self._scan.close()
            case events.ScanRecorded(result):
                self._show_cables()
                if result == SCAN_NG:
                    self._alerts.add(
                        "Label scan NG",
                        "Do NOT use this label. Paste it in the production log book as NG.",
                        key="scan",
                    )
                elif result == SCAN_MISSING:
                    self._alerts.add(
                        "Label not scanned", "No scan was received. The cable is marked ***.", key="scan"
                    )
            case events.LotChanged(progress):
                self._show_lot(progress)
            case events.ReadyForCable():
                self._show_specs(None)
                if not self._cameras_are_ahead:
                    self._show_checks()
                    for view in self._views.values():
                        view.show_waiting()
                self._cameras_are_ahead = False
                if self._engine.expects_ng_cable:
                    self._say("Please validate the NG cable")
                else:
                    self._say("Ready for the next cable")
                if not self._ending:
                    self._next.state(["!disabled"])
                    self._scan_switch.state(["!disabled"])
            case events.EndingValidated():
                self._has_ended = True
                if not self._is_asking:
                    self.after_idle(self.app.show, TestScreen)

    # ----- leaving -----

    def _next_model(self) -> None:
        """Finish this part and start over with another one."""
        if not confirm("Next model", "Do you really want to move on to a different part?", parent=self):
            return
        if not self._engine.production_started:  # nothing to finish
            self.app.show(TestScreen)
            return
        self._ending = True
        self._scan_switch.state(["disabled"])
        self._engine.validate_ending()
        # A cable may have been tested while the question was open; its messages come first then.
        if not self._next.instate(["disabled"]):
            self._next.state(["disabled"])
            self._say("Please validate the NG cable")

    def can_leave(self) -> bool:
        if self._engine is None:
            return True
        if self._engine.production_started and not self._has_ended and not self._confirm_leaving():
            return False
        self._say("Closing the session…")
        self.update_idletasks()
        engine, self._engine = self._engine, None
        engine.stop()
        self._closing = True
        if engine.production_started:
            self._print_ending_label(engine)
        problems = engine.close()
        self._record("TEST_ENDED")
        # Lot labels printed on closing report their problems as events.
        while not self._events.empty():
            event = self._events.get()
            if isinstance(event, events.Alert):
                problems.append(f"{event.title}: {event.text}")
        if problems:
            messagebox.showwarning("Session closed", "\n\n".join(problems), parent=self)
        return True

    def _confirm_leaving(self) -> bool:
        self._is_asking = True  # testing goes on meanwhile
        leaves = confirm(
            "End the session",
            f"Do you really want to stop testing {self._setup.model.part_number}?\n\nThe open lot is closed, even if"
            " it is not full. Its label and the ending label are printed.",
            parent=self,
        )
        self._is_asking = False
        if self._has_ended and not leaves:
            self.after_idle(self.app.show, TestScreen)
        return leaves

    def _print_ending_label(self, engine: TestEngine) -> None:
        while True:
            try:
                engine.print_ending_label()
            except PrintError as error:
                if not messagebox.askretrycancel(
                    "Part ending label",
                    f"The ending label did not print: {error}\n\nCancel closes without it.",
                    parent=self,
                ):
                    return
            else:
                messagebox.showinfo(
                    "Part ending label",
                    "Take the printed label and paste it in the log book as the ending label.",
                    parent=self,
                )
                return


def _spec_row(spec: Spec) -> dict[str, str]:
    return {
        "description": spec.description.upper(),
        "device": spec.device,
        "unit": spec.unit,
        "minimum": f"{spec.normal_min:g}",
        "maximum": f"{spec.normal_max:g}",
    }


def _pair(padding: int | tuple[int, int]) -> tuple[int, int]:
    return padding if isinstance(padding, tuple) else (padding, padding)
