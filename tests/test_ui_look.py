"""The building blocks of the pages, and what the pages show with them."""

from datetime import datetime

from eol_tester.ui import theme
from eol_tester.ui.lot_labels import LotLabelsScreen
from eol_tester.ui.widgets import Column, Table, Totals
from eol_tester.ui.work_data import WorkDataScreen

from .test_ui import app, dialogs  # noqa: F401 - the fixtures

# ruff: noqa: F811


def cells(table):
    return [[str(value) for value in table.tree.item(row, "values")] for row in table.tree.get_children()]


def test_a_table_shows_short_numbers_and_says_when_it_is_empty(app):
    table = Table(app.content, [Column("a", "A"), Column("b", "B", anchor="w")], empty="Nothing here")
    table.pack(fill="both", expand=True)
    table.show([])
    app.update()
    assert table._empty.winfo_ismapped()
    table.show([{"a": 0.1 + 0.2, "b": -5.5e-17}, {"a": 17.0, "b": None}, {"a": float("nan"), "b": "0012"}])
    app.update()
    assert not table._empty.winfo_ismapped()
    assert cells(table) == [["0.3", "0"], ["17", ""], ["nan", "0012"]]
    assert str(table.tree.heading("b", "anchor")) == "w"


def test_a_scrollbar_is_only_there_when_it_is_needed(app):
    table = Table(app.content, [Column("a", "A")], height=5)
    table.pack()
    bar = next(child for child in table.winfo_children() if child.winfo_class() == "TScrollbar")
    table.show([{"a": 1}])
    app.update()
    assert not bar.winfo_ismapped()
    table.show([{"a": n} for n in range(50)])
    app.update()
    assert bar.winfo_ismapped()


def test_totals_are_grey_while_they_are_zero(app):
    totals = Totals(app.content)
    totals.show(("OK", 5, theme.GOOD), ("NG", 0, theme.BAD))
    assert totals.text == "OK 5   NG 0"
    assert [str(number.cget("foreground")) for _, number in totals._boxes] == [theme.GOOD, theme.OFF]


def test_work_data_counts_the_results_and_marks_the_bad_ones(app):
    records = app.context.records
    common = dict(
        machine_id="PB1", part_number="CBL-1001", readings={"L1": 17.0}, camera="PASS", employee_code="1234",
        when=datetime.now(),
    )  # fmt: skip
    for save in (records.save_ok, records.save_ok, records.save_ng, records.save_ok):
        save(**common)
    app.show(WorkDataScreen)
    screen = app._screen
    assert screen._totals.text == "Tested 4   OK 3   NG 1   Share OK 75.0%"
    tree = screen._table.tree
    assert [tree.item(row, "tags") == ("bad",) for row in tree.get_children()].count(True) == 1

    screen._result.set("OK")
    screen._search()
    assert screen._totals.text == "Tested 3   OK 3   NG 0   Share OK 100.0%"
    screen._part.set("CBL-2002")
    screen._search()
    assert screen._totals.text == "Tested 0   OK 0   NG 0   Share OK 0" and not tree.get_children()


def test_the_tiles_of_the_main_menu(app):
    app.show_home()
    app.update()
    tiles = app._screen._tiles
    assert len(tiles) == 10 and not any(tile.instate(["disabled"]) for tile in tiles.values())
    tile = tiles["Lot labels"]
    tile._about.event_generate("<Enter>")  # its texts are part of the button
    assert tile.instate(["active"])
    tile._about.event_generate("<Button-1>")
    assert isinstance(app._screen, LotLabelsScreen)

    app.show_home()
    app._screen._tiles["Lot labels"].focus_force()
    app.update()
    app._screen._tiles["Lot labels"].event_generate("<Return>")
    assert isinstance(app._screen, LotLabelsScreen)


def test_what_needs_a_set_up_station_is_locked_before(app):
    app.context.config.machine_id = ""
    app.show_home()
    home = app._screen
    locked = {name for name, tile in home._tiles.items() if tile.instate(["disabled"])}
    assert locked == {"Test", "Work data", "Model settings", "Vision settings", "Port settings"}
    home._tiles["Test"].invoke()
    home._tiles["Test"]._icon.event_generate("<Button-1>")
    assert app._screen is home


def test_support_is_shown_until_it_is_closed(app):
    app.show_home()
    app._screen._show_support()
    window = next(child for child in app._screen.winfo_children() if child.winfo_class() == "Toplevel")
    app.update()
    assert window.winfo_ismapped()
    window.focus_force()
    window.event_generate("<Escape>")
    assert not window.winfo_exists()
