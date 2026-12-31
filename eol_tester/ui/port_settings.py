from __future__ import annotations

import queue
from tkinter import messagebox, scrolledtext, ttk

from serial.tools import list_ports

from ..config import BAUD_RATES, PortConfig
from ..domain import LOAD_DEVICES
from ..hardware.frames import LOAD_REQUEST
from ..hardware.plc import Plc
from ..hardware.rig import RigError
from ..hardware.serial_line import SerialLine
from ..station_files import StationFileError
from . import theme
from .app import App, Screen, add_back_button
from .widgets import confirm, labelled, set_enabled

PLC, LVDT = "PLC", "LVDT"


def _in_words(setting: PortConfig) -> str:
    return f"{setting.port} at {setting.baud}" if setting.is_set else ""


class PortSettingsScreen(Screen):
    title = "PORT SETTINGS"

    def __init__(self, app: App):
        super().__init__(app)
        self._lines: dict[str, SerialLine] = {}
        self._plc: Plc | None = None
        self._incoming: queue.Queue[str] = queue.Queue()

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        add_back_button(self, bar).pack(side="left")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._build_ports(body)
        self._build_live_test(body)

    def on_show(self) -> None:
        self._show_incoming()

    def can_leave(self) -> bool:
        if self._changes() and not confirm(
            "Port settings", "The changes are not saved yet.\n\nDo you want to leave without saving?", parent=self
        ):
            return False
        self._stop_test()
        return True

    # ----- settings -----

    def _build_ports(self, parent: ttk.Frame) -> None:
        config = self.context.config
        self._devices = {
            PLC: config.plc,
            LVDT: config.lvdt,
            **dict(zip(LOAD_DEVICES, config.loadcells)),
        }
        captions = {PLC: "PLC", LVDT: "LVDT (P1 - P4)"} | {
            device: f"Load cell {device[1]} ({device})" for device in LOAD_DEVICES
        }
        available = [port.device for port in sorted(list_ports.comports())]

        box = ttk.LabelFrame(parent, text="CONNECTIONS", padding=14)
        box.grid(row=0, column=0, sticky="n", padx=(0, 12))
        for column, heading in enumerate(("Port", "Baud rate"), start=1):
            ttk.Label(box, text=heading, style="Bold.TLabel").grid(row=0, column=column)
        self._fields: dict[str, tuple[ttk.Combobox, ttk.Combobox]] = {}
        for row, (name, setting) in enumerate(self._devices.items(), start=1):
            labelled(box, captions[name], row)
            port = ttk.Combobox(box, values=["", *available], width=26)
            port.set(setting.port)
            port.grid(row=row, column=1, padx=4)
            baud = ttk.Combobox(box, values=BAUD_RATES, width=9, state="readonly")
            baud.set(setting.baud)
            baud.grid(row=row, column=2, padx=4)
            self._fields[name] = port, baud

        labelled(box, "PLC station ID", 7)
        self._station_id = ttk.Entry(box, width=8)
        self._station_id.insert(0, config.plc_station_id)
        self._station_id.grid(row=7, column=1, sticky="w", padx=4)
        labelled(box, "Cable label printer", 8)
        self._label_printer = ttk.Entry(box, width=28)
        self._label_printer.insert(0, config.label_printer)
        self._label_printer.grid(row=8, column=1, sticky="w", padx=4)
        labelled(box, "Lot label printer", 9)
        self._lot_printer = ttk.Entry(box, width=28)
        self._lot_printer.insert(0, config.lot_printer)
        self._lot_printer.grid(row=9, column=1, sticky="w", padx=4)
        ttk.Button(box, text="Save", style="Primary.TButton", command=self._save).grid(
            row=10, column=1, columnspan=2, sticky="e", pady=(14, 0)
        )

    def _entered(self, name: str) -> PortConfig:
        port, baud = self._fields[name]
        return PortConfig(port.get().strip(), int(baud.get()))

    def _entered_station_id(self) -> int | None:
        text = self._station_id.get().strip()
        if text.isdecimal() and 1 <= int(text) <= 247:
            return int(text)
        messagebox.showwarning("Port settings", "The PLC station ID must be from 1 to 247.", parent=self)
        return None

    def _changes(self) -> list[tuple[str, str, str]]:
        """Each setting that was changed: its name, what is saved and what is entered."""
        config = self.context.config
        ports = {PLC: config.plc, LVDT: config.lvdt, **dict(zip(LOAD_DEVICES, config.loadcells))}
        settings = [(name, *map(_in_words, (saved, self._entered(name)))) for name, saved in ports.items()]
        settings += [
            ("PLC station ID", str(config.plc_station_id), self._station_id.get().strip()),
            ("Cable label printer", config.label_printer, self._label_printer.get().strip()),
            ("Lot label printer", config.lot_printer, self._lot_printer.get().strip()),
        ]
        return [setting for setting in settings if setting[1] != setting[2]]

    def _save(self) -> None:
        station_id = self._entered_station_id()
        if station_id is None:
            return
        chosen = [self._entered(name).port for name in self._devices if self._entered(name).is_set]
        if len(chosen) != len(set(chosen)):
            messagebox.showwarning("Port settings", "Two devices use the same port.", parent=self)
            return
        # Entering a setting for the first time takes nothing away.
        replaced = [f"{name}: {old} → {new or 'none'}" for name, old, new in self._changes() if old]
        if replaced and not confirm(
            "Port settings",
            "Do you want to change these settings?\n\n" + "\n".join(replaced)
            + "\n\nWith a wrong setting, testing or printing stops working.",
            parent=self,
        ):
            return
        config = self.context.config
        config.plc, config.lvdt = self._entered(PLC), self._entered(LVDT)
        config.loadcells = [self._entered(device) for device in LOAD_DEVICES]
        config.plc_station_id = station_id
        config.label_printer = self._label_printer.get().strip()
        config.lot_printer = self._lot_printer.get().strip()
        config.save()
        messagebox.showinfo("Port settings", "The settings are saved.", parent=self)

    # ----- live test -----

    def _build_live_test(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="LIVE TEST", padding=14)
        box.grid(row=0, column=1, sticky="nsew")
        buttons = ttk.Frame(box)
        buttons.pack(fill="x", pady=(0, 8))
        self._toggle = ttk.Button(buttons, text="Connect", command=self._toggle_test)
        self._toggle.pack(side="left", padx=(0, 12))
        self._test_buttons = {PLC: ttk.Button(buttons, text="Read PLC", command=self._read_plc)}
        for device in LOAD_DEVICES:
            self._test_buttons[device] = ttk.Button(
                buttons, text=f"Read {device}", command=lambda d=device: self._request_load(d)
            )
        for button in self._test_buttons.values():
            button.pack(side="left", padx=2)
            button.state(["disabled"])
        ttk.Label(
            box,
            text="Uses the settings on the left, saved or not. Length values appear as they arrive.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 6))
        self._log = scrolledtext.ScrolledText(
            box, height=10, state="disabled", font="TkFixedFont",
            background=theme.SURFACE, foreground=theme.INK, relief="solid", borderwidth=1, highlightthickness=0,
        )  # fmt: skip
        self._log.pack(fill="both", expand=True)

    def _toggle_test(self) -> None:
        if self._lines or self._plc:
            self._stop_test()
            return
        station_id = self._entered_station_id()
        if station_id is None:
            return
        for name in self._devices:
            setting = self._entered(name)
            if not setting.is_set:
                continue
            try:
                if name == PLC:
                    self._plc = Plc(setting, station_id)
                else:
                    self._lines[name] = SerialLine(
                        name,
                        setting,
                        on_line=lambda line, n=name: self._incoming.put(f"{n}: {line}"),
                        on_error=self._incoming.put,
                    )
            except RigError as error:
                self._incoming.put(str(error))
            else:
                self._incoming.put(f"{name}: connected to {setting.port}")
                if name in self._test_buttons:
                    self._test_buttons[name].state(["!disabled"])
        if self._lines or self._plc:
            self._toggle.configure(text="Disconnect")
        else:
            self._incoming.put("Nothing is connected.")

    def _stop_test(self) -> None:
        for line in self._lines.values():
            line.close()
        if self._plc:
            self._plc.close()
        self._lines, self._plc = {}, None
        self._toggle.configure(text="Connect")
        set_enabled(self._test_buttons.values(), False)

    def _request_load(self, device: str) -> None:
        try:
            self._lines[device].write(LOAD_REQUEST)
        except RigError as error:
            self._incoming.put(str(error))

    def _read_plc(self) -> None:
        try:
            for name, address in vars(self.context.files.process_status()).items():
                state = "ON" if self._plc.read_coil(address) else "OFF"
                self._incoming.put(f"PLC: {name:<10} {address:#06x}  {state}")
        except (RigError, StationFileError) as error:
            self._incoming.put(str(error))

    def _show_incoming(self) -> None:
        lines = []
        while not self._incoming.empty():
            lines.append(self._incoming.get())
        if lines:
            self._log.configure(state="normal")
            self._log.insert("end", "\n".join(lines) + "\n")
            self._log.configure(state="disabled")
            self._log.see("end")
        self.after(100, self._show_incoming)
