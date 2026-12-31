"""Whom to call for help, and what to have ready before calling."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..config import PortConfig
from .app import App, PageBar, Screen, load_image
from .widgets import Card

CONTACT = (
    ("Company", "Iracrat Technologies"),
    ("Technical support", "Prasad Raju V"),
    ("Phone", "+91 99623 44614"),
    ("Email", "info@iracrat.com"),
    ("Website", "www.iracrat.com"),
    ("Address", "#90/2, Om Sakthi Flat, VPK Street, Perungudi, Chennai - 600096"),
)
HAVE_READY = (
    "The part number and the lot number that are being tested.",
    "What the last step on the screen was, and what the machine was doing.",
    "The text of the red message, and its time.",
    "Anything printed in the black window behind the application.",
)


class SupportScreen(Screen):
    title = "Support"
    about = "Whom to call for help, and what to have ready before you call."

    def __init__(self, app: App):
        super().__init__(app)
        PageBar(self)
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure((0, 1), weight=1, uniform="half")

        support = Card(body, "Support")
        support.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self._picture = load_image(self, "support.jpg", 420, 212)
        tk.Label(support.body, image=self._picture, borderwidth=0).pack(side="right", padx=(24, 0))
        _rows(support.body, CONTACT).pack(side="left", fill="both", expand=True)

        machine = Card(body, "This machine", "Tell them this when you report a problem.")
        machine.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        _rows(machine.body, self._about_this_machine()).pack(fill="both", expand=True)

        ready = Card(body, "Worth having ready")
        ready.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        _rows(ready.body, [("•", text) for text in HAVE_READY]).pack(fill="both", expand=True)

    def _about_this_machine(self) -> list[tuple[str, str]]:
        """Nothing secret: everybody who walks past can read this page."""
        config = self.context.config
        return [
            ("Machine ID", config.machine_id or "Not set"),
            ("PLC port", _in_words(config.plc)),
            ("Database", f"{config.database.name} on {config.database.host}"),
            ("Settings file", str(config.path)),
        ]


def _in_words(setting: PortConfig) -> str:
    return f"{setting.port} at {setting.baud}" if setting.is_set else "Not set"


def _rows(parent: ttk.Frame, pairs) -> ttk.Frame:
    """A name and what belongs to it on each line, which wraps to the room there is."""
    table = ttk.Frame(parent, style="Body.TFrame")
    table.columnconfigure(1, weight=1)
    for row, (name, text) in enumerate(pairs):
        ttk.Label(table, text=name, style="Card.Bold.TLabel").grid(row=row, column=0, sticky="nw", pady=4)
        value = ttk.Label(table, text=text, style="Card.TLabel", width=1)
        value.grid(row=row, column=1, sticky="new", padx=(18, 0), pady=4)
        value.bind("<Configure>", lambda event: event.widget.configure(wraplength=event.width))
    return table
