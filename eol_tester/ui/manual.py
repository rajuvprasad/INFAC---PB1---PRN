"""Shows the user manual, a small Markdown file, inside the application."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import font, ttk

from . import theme
from .app import ASSETS, App, Screen, add_back_button, load_image

MANUAL = ASSETS / "manual.md"
PICTURE_WIDTH = 860
# **bold**, *italic*, or a character with a backslash before it
_INLINE = re.compile(r"\*\*((?:\\.|[^*\\])+)\*\*|\*((?:\\.|[^*\\])+)\*|\\(.)")


class ManualScreen(Screen):
    title = "User manual"

    def __init__(self, app: App):
        super().__init__(app)
        self._pictures: list[tk.PhotoImage] = []
        self._sections: list[str] = []  # positions in the text
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        add_back_button(self, self).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self._contents = ttk.Treeview(self, show="tree", selectmode="browse")
        self._contents.column("#0", width=220)
        self._contents.grid(row=1, column=0, sticky="ns", padx=(0, 12))
        self._contents.bind("<<TreeviewSelect>>", lambda _: self._go_to_selected())

        self._text = tk.Text(
            self, wrap="word", padx=24, pady=16, relief="solid", borderwidth=1, highlightthickness=0,
            background=theme.SURFACE, foreground=theme.INK, font="TkDefaultFont", cursor="arrow",
            spacing1=2, spacing2=3, spacing3=6,
        )  # fmt: skip
        self._text.grid(row=1, column=1, sticky="nsew")
        bar = ttk.Scrollbar(self, orient="vertical", command=self._text.yview)
        bar.grid(row=1, column=2, sticky="ns")
        self._text.configure(yscrollcommand=bar.set)
        self._text.tag_configure("title", font="EolTitle", spacing3=10)
        self._text.tag_configure("section", font="EolLarge", foreground=theme.BRAND, spacing1=22, spacing3=8)
        self._text.tag_configure("item", lmargin1=16, lmargin2=36, tabs=(36,))
        self._text.tag_configure("bold", font="EolBold")
        family = font.nametofont("TkDefaultFont", self).actual("family")
        self._text.tag_configure("italic", font=(family, 11, "italic"))

        for line in MANUAL.read_text(encoding="utf-8").splitlines():
            self._add_line(line)
        self._text.configure(state="disabled")

    def _add_line(self, line: str) -> None:
        if not line:
            return
        if line.startswith("# "):
            self._text.insert("end", line[2:] + "\n", "title")
        elif line.startswith("## "):
            self._sections.append(self._text.index("end-1c"))
            self._contents.insert("", "end", text=line[3:])
            self._text.insert("end", line[3:] + "\n", "section")
        elif picture := re.fullmatch(r"!\[.*\]\((.+)\)", line):
            self._pictures.append(load_image(self, picture[1], PICTURE_WIDTH, PICTURE_WIDTH))
            self._text.image_create("end", image=self._pictures[-1], pady=6)
            self._text.insert("end", "\n")
        elif item := re.match(r"(-|\d+\.) (.*)", line):
            self._text.insert("end", ("•" if item[1] == "-" else item[1]) + "\t", "item")
            self._add_words(item[2], "item")
        else:
            self._add_words(line)

    def _add_words(self, line: str, *tags: str) -> None:
        position = 0
        for match in _INLINE.finditer(line):
            self._text.insert("end", line[position : match.start()], tags)
            bold, italic, escaped = match.groups()
            if escaped:
                self._text.insert("end", escaped, tags)
            else:
                words = re.sub(r"\\(.)", r"\1", bold or italic)
                self._text.insert("end", words, (*tags, "bold" if bold else "italic"))
            position = match.end()
        self._text.insert("end", line[position:] + "\n", tags)

    def _go_to_selected(self) -> None:
        index = self._contents.index(self._contents.selection()[0])
        self._text.yview(self._sections[index])
