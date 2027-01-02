"""The log must never cost a test: whatever happens to the terminal, the engine goes on."""

import io
import sys
import time

from eol_tester import cable_log


class Terminal(io.StringIO):
    encoding = "cp1252"


def written(monkeypatch, terminal, text):
    monkeypatch.setattr(sys, "stdout", terminal)
    begun = time.monotonic()
    cable_log.write_to_terminal(text)
    return time.monotonic() - begun


def test_a_character_the_terminal_does_not_know(monkeypatch):
    terminal = Terminal()
    written(monkeypatch, terminal, "Kabel \u2192 \u092d")
    end = time.monotonic() + 3
    while not terminal.getvalue() and time.monotonic() < end:
        time.sleep(0.005)
    assert terminal.getvalue() == "Kabel ? ?\n"


def test_a_terminal_that_stands_still_does_not_hold_up_the_machine(monkeypatch):
    class Frozen(Terminal):
        def write(self, text):
            time.sleep(0.5)
            return len(text)

    assert written(monkeypatch, Frozen(), "text") < 0.2


def test_without_a_terminal(monkeypatch):
    written(monkeypatch, None, "text")
