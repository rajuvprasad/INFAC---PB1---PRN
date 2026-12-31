"""Shows the user manual, a small Markdown file, inside the application."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import font, ttk

from . import theme
from .app import ASSETS, App, PageBar, Screen, load_image
from .widgets import AutoScrollbar

MANUAL = ASSETS / "manual.md"
PICTURE_WIDTH = 860
# **bold**, *italic*, or a character with a backslash before it
_INLINE = re.compile(r"\*\*((?:\\.|[^*\\])+)\*\*|\*((?:\\.|[^*\\])+)\*|\\(.)")


class ManualScreen(Screen):
    title = "User manual"
    about = "Click a subject on the left to go there."

    def __init__(self, app: App):
        super().__init__(app)
        self._pictures: list[tk.PhotoImage] = []
        self._sections: list[str] = []  # positions in the text
        PageBar(self)
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._contents = ttk.Treeview(body, show="tree", selectmode="browse")
        self._contents.column("#0", width=230)
        self._contents.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        self._contents.bind("<<TreeviewSelect>>", lambda _: self._go_to_selected())

        self._text = tk.Text(
            body, wrap="word", padx=32, pady=20, relief="flat", borderwidth=0,
            highlightthickness=1, highlightbackground=theme.LINE, highlightcolor=theme.LINE,
            background=theme.SURFACE, foreground=theme.INK, font="TkDefaultFont", cursor="arrow",
            spacing1=3, spacing2=5, spacing3=7,
        )  # fmt: skip
        self._text.grid(row=0, column=1, sticky="nsew")
        self._bar = AutoScrollbar(body, orient="vertical", command=self._text.yview)
        self._bar.grid(row=0, column=2, sticky="ns")
        self._text.configure(yscrollcommand=self._scrolled)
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
        if index != self._subject_on_top():
            self._text.yview(self._sections[index])

    def _subject_on_top(self) -> int:
        """The number of the section that is being read."""
        top = self._text.index("@0,40")
        return max(sum(self._text.compare(start, "<=", top) for start in self._sections) - 1, 0)

    def _scrolled(self, first: str, last: str) -> None:
        """Mark in the contents what is being read, also when scrolling."""
        self._bar.set(first, last)
        rows = self._contents.get_children()
        if not rows or self._text.cget("state") != "disabled":  # the manual is still being filled in
            return
        chosen = self._contents.selection()
        # The last sections are too short to get to the top. A click on one still marks it.
        at_the_end = float(last) >= 1 and chosen and self._contents.index(chosen[0]) >= self._subject_on_top()
        row = rows[self._subject_on_top()]
        if not at_the_end and chosen != (row,):
            self._contents.selection_set(row)
            self._contents.see(row)
