from __future__ import annotations

import queue
import tkinter as tk
from tkinter import messagebox, ttk

from serial.tools import list_ports

from ..config import BAUD_RATES, PortConfig
from ..domain import LOAD_DEVICES
from ..hardware.frames import LOAD_REQUEST
from ..hardware.plc import Plc
from ..hardware.rig import RigError
from ..hardware.serial_line import SerialLine
from ..station_files import StationFileError
from . import theme
from .app import App, PageBar, Screen
from .login import ask_login
from .widgets import AutoScrollbar, Card, confirm, labelled, set_enabled

PLC, LVDT = "PLC", "LVDT"


def _in_words(setting: PortConfig) -> str:
    return f"{setting.port} at {setting.baud}" if setting.is_set else ""


class PortSettingsScreen(Screen):
    title = "Port settings"
    about = "Choose where the machine and the printers are connected, and try it out."

    def __init__(self, app: App):
        super().__init__(app)
        self._user: str | None = None
        self._lines: dict[str, SerialLine] = {}
        self._plc: Plc | None = None
        self._incoming: queue.Queue[str] = queue.Queue()

    def on_show(self) -> None:
        self._user = ask_login(self, self.context.employees, "to open Port settings")
        if self._user is None:
            self.app.after_idle(self.app.show_home)
            return
        bar = PageBar(self)
        ttk.Button(bar, text="Save settings", style="Primary.TButton", command=self._save).pack(side="right")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._build_ports(body)
        self._build_live_test(body)
        self._show_incoming()

    def can_leave(self) -> bool:
        if self._user is None:  # nobody logged in, so there is nothing to lose
            return True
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

        left = ttk.Frame(parent)
        left.grid(row=0, column=0, sticky="n", padx=(0, 12))
        card = Card(left, "Machine", "Leave the port of a device empty if it is not there.")
        card.pack(fill="x", pady=(0, 12))
        box = card.body
        for column, heading in enumerate(("Port", "Baud rate"), start=1):
            ttk.Label(box, text=heading, style="Card.Bold.TLabel").grid(row=0, column=column, sticky="w", padx=6)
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

        card = Card(left, "Printers", "Their names in Windows.")
        card.pack(fill="x")
        box = card.body
        box.columnconfigure(1, weight=1)
        labelled(box, "Cable label printer", 0)
        self._label_printer = ttk.Entry(box, width=28)
        self._label_printer.insert(0, config.label_printer)
        self._label_printer.grid(row=0, column=1, sticky="ew", padx=4)
        labelled(box, "Lot label printer", 1)
        self._lot_printer = ttk.Entry(box, width=28)
        self._lot_printer.insert(0, config.lot_printer)
        self._lot_printer.grid(row=1, column=1, sticky="ew", padx=4)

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
        changes = ", ".join(f"{name}: {old or 'none'} → {new or 'none'}" for name, old, new in self._changes())
        config = self.context.config
        config.plc, config.lvdt = self._entered(PLC), self._entered(LVDT)
        config.loadcells = [self._entered(device) for device in LOAD_DEVICES]
        config.plc_station_id = station_id
        config.label_printer = self._label_printer.get().strip()
        config.lot_printer = self._lot_printer.get().strip()
        config.save()
        if changes:
            self.context.actions.add("PORTS_CHANGED", changes, employee=self._user)
        messagebox.showinfo("Port settings", "The settings are saved.", parent=self)

    # ----- live test -----

    def _build_live_test(self, parent: ttk.Frame) -> None:
        card = Card(parent, "Live test")
        card.grid(row=0, column=1, sticky="nsew")
        box = card.body
        box.columnconfigure(0, weight=1)
        box.rowconfigure(2, weight=1)
        buttons = ttk.Frame(box, style="Body.TFrame")
        buttons.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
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
            style="Card.Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self._log = tk.Text(
            box, width=40, height=10, state="disabled", font="TkFixedFont", padx=12, pady=10,
            background=theme.STRIPE, foreground=theme.INK, relief="flat", borderwidth=0,
            highlightthickness=1, highlightbackground=theme.LINE, highlightcolor=theme.LINE,
        )  # fmt: skip
        self._log.grid(row=2, column=0, sticky="nsew")
        scrollbar = AutoScrollbar(box, orient="vertical", command=self._log.yview)
        scrollbar.grid(row=2, column=1, sticky="ns")
        self._log.configure(yscrollcommand=scrollbar.set)
        self._hint = ttk.Label(
            self._log, text="Click Connect.\nWhat the devices send appears here.", justify="center",
            background=theme.STRIPE, foreground=theme.MUTED,
        )  # fmt: skip
        self._hint.place(relx=0.5, rely=0.5, anchor="center")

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
            self._hint.place_forget()
            self._log.configure(state="normal")
            self._log.insert("end", "\n".join(lines) + "\n")
            self._log.configure(state="disabled")
            self._log.see("end")
        self.after(100, self._show_incoming)
