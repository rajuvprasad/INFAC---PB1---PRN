"""The building blocks of the pages, and what the pages show with them."""

import io
from datetime import date, datetime
from tkinter import font, ttk
from types import SimpleNamespace

import pytest
from PIL import Image

from eol_tester.domain import DEVICES, SensorLabel, Spec, SpecResult
from eol_tester.engine import MachineStatus, RigFault
from eol_tester.station_files import StatusAddresses
from eol_tester.ui import pictures, theme
from eol_tester.ui.chart import HourChart, LineChart, _curve
from eol_tester.ui.manual import ManualScreen
from eol_tester.ui.test_console import TestScreen
from eol_tester.ui.widgets import Column, DateField, Lamp, Table, Totals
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


def show_limits(app, size, descriptions):
    """The table of the limits on the test screen, after a cable was judged."""
    app.geometry(size)
    app.show(TestScreen)
    app.update()
    specs = [Spec(device, text, "mm", -20, 20, -12.5, 12.5) for device, text in zip(DEVICES, descriptions)]
    screen = app._screen
    screen._setup = SimpleNamespace(model=SimpleNamespace(specs=specs))
    screen._fit_specs()
    screen._show_specs([SpecResult(spec, float("nan")) for spec in specs])
    app.update()
    return screen


def test_the_frame_of_the_limits_keeps_its_size(app):
    """Without a part and with every part; only the text follows from the number of limits."""
    app.geometry("1500x840+0+0")
    app.show(TestScreen)
    app.update()
    app.update()
    frame = app._screen._spec_table.winfo_height()
    sizes = []
    for count in (1, 3, 6, 8):
        screen = show_limits(app, "1500x840+0+0", ["Shift conduit"] * count)
        assert screen._spec_table.winfo_height() == frame
        assert screen._cables.winfo_height() >= 80  # there is still room for the last cables
        sizes.append(screen._spec_size)
    assert sizes == sorted(sizes, reverse=True) and sizes[0] > sizes[-1] > 11
    app.geometry("1180x700")
    app.update()
    app.update()
    assert screen._spec_size < sizes[-1] and screen._spec_table.winfo_height() < frame
    app.geometry("1500x840")
    app.update()
    app.update()
    assert screen._spec_size == sizes[-1] and screen._spec_table.winfo_height() == frame


def test_the_grid_of_the_limits_comes_with_the_data(app):
    app.geometry("1500x840+0+0")
    app.show(TestScreen)
    app.update()
    table = app._screen._spec_table
    assert not table.tree.get_children() and not table._empty.winfo_ismapped()
    assert not any(table.tree.heading(column.key, "image") for column in table.columns)

    table = show_limits(app, "1500x840+0+0", ["Shift conduit"] * 8)._spec_table
    tree, rows = table.tree, table.tree.get_children()
    lines = "Spec.Treeview.lines"  # the picture of them, as Tk has it
    _, _, _, row_height = tree.bbox(rows[0])
    assert app.tk.call("image", "width", lines) == tree.winfo_width() - 4
    assert app.tk.call("image", "height", lines) == row_height
    for column in table.columns[1:]:
        x, _, _, _ = tree.bbox(rows[0], column.key)
        # One line, at the end of the column before, also beside the heading.
        is_clear = [app.tk.call(lines, "transparency", "get", x - 2 + near, row_height // 2) for near in (-2, -1, 0)]
        assert is_clear == [True, False, True]
        # The columns cannot be pulled wider, which would leave the lines behind.
        assert tree.identify_region(x - 1, 10) == "separator"
        assert table._keep_widths(SimpleNamespace(x=x - 1, y=10)) == "break"
    assert all(tree.heading(column.key, "image") for column in table.columns[:-1])
    _, y, _, height = tree.bbox(rows[-1])
    assert y + height == tree.winfo_height() - 2  # the rows fill the frame
    assert font.Font(app, font=ttk.Style(app).lookup("Spec.Treeview", "font")).actual("weight") == "normal"

    for size in ("1300x800", "1403x800", "1500x840"):  # the lines stay with the columns
        app.geometry(size)
        app.update()
        widths = [tree.column(column.key, "width") for column in table.columns]
        assert table._grid[0] == widths and sum(widths) == tree.winfo_width() - 4

    table.show([])
    assert not any(tree.heading(column.key, "image") for column in table.columns)


def test_the_list_of_cables_has_lines_between_its_rows_only(app):
    app.show(TestScreen)
    table = app._screen._cables
    table.show([{"TD_LOT_NUMBER": f"{number:07}", "TD_OVERALL_STATUS": "OK"} for number in (2, 1)])
    app.update()
    style = ttk.Style(app)
    (_, _), (line, place) = style.layout(f"{table.tree.cget('style')}.Row")
    assert line == "Compact.Treeview.line" and place["side"] == "bottom"
    assert app.tk.call("image", "height", line) == 1
    assert not any(table.tree.heading(column.key, "image") for column in table.columns)


@pytest.mark.parametrize("size", ("1500x840+0+0", "1180x700+0+0"))
@pytest.mark.parametrize("count", (1, 3, 6, 8))
def test_all_limits_and_results_are_in_view(app, size, count):
    screen = show_limits(app, size, ["A very long description of what is measured, in many words"] * count)
    table = screen._spec_table
    rows = table.tree.get_children()
    assert len(rows) == count
    for row in (rows[0], rows[-1]):
        x, y, width, height = table.tree.bbox(row, "result")
        assert x + width <= table.tree.winfo_width() and y + height <= table.tree.winfo_height()
    for widget in (screen._next, screen._alc, screen._employee):
        assert widget.winfo_rooty() + widget.winfo_height() <= screen.winfo_rooty() + screen.winfo_height()


@pytest.mark.parametrize("size", ("1500x840+0+0", "1180x700+0+0"))
def test_the_status_labels_stay_where_they_are(app, size):
    """When an alert comes and goes, as it does when the PLC misses a question."""
    app.geometry(size)
    app.show(TestScreen)
    app.update()
    screen = app._screen

    def places():
        app.update()
        lamps, charts = screen._lamps.values(), (screen._load_chart, screen._length_chart, screen._hour_chart)
        return [(widget.winfo_rooty(), widget.winfo_height()) for widget in (*lamps, *charts)]

    before, picture = places(), screen._picture.winfo_height()
    for text in ("No answer", "No answer from the PLC. " * 8):
        screen._handle(RigFault(text, "plc"))
        assert places() == before and screen._alerts.winfo_ismapped()
        # A long one can take all of the picture's space in a small window, but it is there to be read.
        assert screen._alerts.winfo_height() == screen._alerts.winfo_reqheight() < screen._alerts.master.winfo_height()
        assert screen._picture.winfo_height() < picture or not screen._picture.winfo_ismapped()
        screen._handle(RigFault("", "plc"))
        assert places() == before and screen._picture.winfo_height() == picture


def test_the_status_labels_are_only_drawn_when_they_change(app, monkeypatch):
    app.show(TestScreen)
    screen, drawn = app._screen, []
    screen._setup = SimpleNamespace(model=SimpleNamespace(sensors=[SensorLabel("L0", "ON", "OFF", 90, 110)]))
    configure = Lamp.configure
    monkeypatch.setattr(Lamp, "configure", lambda lamp, **options: (drawn.append(lamp), configure(lamp, **options)))
    monkeypatch.setattr(screen._picture, "set_labels", lambda *_: drawn.append("sensors"))
    coils = dict.fromkeys(StatusAddresses.__dataclass_fields__, False)

    def show(sensor, **on):
        drawn.clear()
        screen._handle(MachineStatus({**coils, **on}, "ON", {"L0": sensor}))
        return drawn

    show(False, auto=True, home=True)
    assert show(False, auto=True, home=True) == []
    assert show(True, auto=True) == [screen._lamps["HOME"], "sensors"]
    assert screen._lamps["AUTO"].cget("background") == theme.GOOD
    assert screen._lamps["HOME"].cget("background") == theme.IDLE


def test_the_boxes_for_the_codes_say_what_they_are_for(app):
    app.show(TestScreen)
    screen = app._screen
    app.update()
    employee, alc = screen._employee, screen._alc

    def named(box):
        app.update_idletasks()
        return bool(box._watermark.winfo_manager()) and box._watermark.cget("text")

    employee._show_watermark(has_keyboard=True)
    assert not named(employee) and named(alc) == "ALC CODE"  # room for the code that is typed
    employee._show_watermark(has_keyboard=False)
    assert named(employee) == "EMPLOYEE CODE" and employee.text.get() == ""
    employee.submit()  # an empty box holds no code
    assert not screen._alerts.texts and alc.instate(["disabled"])

    employee.text.set("1234")
    employee.submit()
    assert not named(employee) and employee.instate(["disabled"]) and alc.instate(["!disabled"])
    assert employee.text.get() == "1234" and screen._next.instate(["disabled"])
    # From left to right as in EOL_TESTER; the Tab key goes in the order of use.
    assert screen._next.winfo_x() < alc.winfo_x() < employee.winfo_x()
    row = employee.master
    assert row.winfo_children() == [employee, alc, screen._next]
    employee.destroy()
    assert list(row.children.values()) == [alc, screen._next]  # nothing of it is left behind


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


def test_work_data_always_has_a_frame_for_each_camera(app, monkeypatch):
    data = io.BytesIO()
    Image.new("RGB", (800, 450), "#808080").save(data, "WEBP")
    records = app.context.records
    common = dict(machine_id="PB1", part_number="CBL-1001", readings={}, employee_code="1234", when=datetime.now())
    seen = records.save_ng(**common, camera="NG")
    records.save_picture(seen, "CAM1", data.getvalue())
    records.save_picture(seen, "CAM2", b"not a picture")
    records.save_ok(**common, camera="PASS", camera_2="PASS")

    app.geometry("1180x700+0+0")
    app.show(WorkDataScreen)
    screen, tree = app._screen, app._screen._table.tree
    first, second = frames = list(screen._pictures._frames.values())

    def shown():
        app.update()
        return [(frame._strip.cget("text"), frame._picture.cget("text")) for frame in frames]

    opened = []
    monkeypatch.setattr(pictures, "open_picture", lambda _, title, data: opened.append((title, len(data))))
    assert [frame.cget("text") for frame in frames] == ["CAMERA 1", "CAMERA 2"]
    assert shown() == [("", "Click a result")] * 2
    first._picture.event_generate("<Button-1>")
    assert not opened

    tree.selection_set(tree.get_children()[0])
    assert shown() == [("NG", ""), ("NOT CHECKED", "The picture\ncannot be read")]
    assert first._strip.cget("background") == theme.BAD
    for frame in frames:
        assert frame.winfo_height() > 120 and frame._strip.winfo_ismapped()
        assert frame.winfo_rooty() + frame.winfo_height() <= app.content.winfo_rooty() + app.content.winfo_height()
    small = first._photo.width()
    first._picture.event_generate("<Button-1>")
    second._picture.event_generate("<Button-1>")
    assert opened == [("No 1   NG  -  CAMERA 1", len(data.getvalue()))]
    app.geometry("1500x840")
    app.update()
    app.update()
    assert first._photo.width() > small, "the picture grows with the window"

    tree.selection_set(tree.get_children()[1])
    assert shown() == [("PASS", "No picture")] * 2, "nothing is left of the cable before"
    assert first._photo is None and first._strip.cget("background") == theme.GOOD
    screen._search()
    assert shown() == [("", "Click a result")] * 2


def test_the_tiles_of_the_main_menu(app):
    app.show_home()
    app.update()
    tiles = app._screen._tiles
    assert len(tiles) == 11 and not any(tile.instate(["disabled"]) for tile in tiles.values())
    tile = tiles["Work data"]
    tile._about.event_generate("<Enter>")  # its texts are part of the button
    assert tile.instate(["active"])
    tile._about.event_generate("<Button-1>")
    assert isinstance(app._screen, WorkDataScreen)

    app.show_home()
    app._screen._tiles["Work data"].focus_force()
    app.update()
    app._screen._tiles["Work data"].event_generate("<Return>")
    assert isinstance(app._screen, WorkDataScreen)


@pytest.mark.parametrize("size", ["1180x700+0+0", "1300x700+0+0", "1500x840+0+0"])
def test_the_buttons_and_the_picture_of_the_main_menu_are_equally_high(app, size):
    app.geometry(size)
    app.show_home()
    app.update()
    app.update()
    home = app._screen
    tiles = list(home._tiles.values())
    top, bottom = tiles[0].winfo_rooty(), tiles[-1].winfo_rooty() + tiles[-1].winfo_height()
    frame, picture = home._frame, home._picture
    assert abs(frame.winfo_rooty() - top) <= 1 and abs(frame.winfo_rooty() + frame.winfo_height() - bottom) <= 1
    assert bottom <= app.content.winfo_rooty() + app.content.winfo_height()
    # All of the picture, as large as the frame allows.
    room = home._welcome.winfo_width(), home._welcome.winfo_height()
    assert picture.width() == room[0] or picture.height() == room[1]
    assert picture.width() / picture.height() == pytest.approx(home._image.width / home._image.height, rel=0.01)


def test_what_needs_a_set_up_station_is_locked_before(app):
    app.context.config.machine_id = ""
    app.show_home()
    home = app._screen
    locked = {name for name, tile in home._tiles.items() if tile.instate(["disabled"])}
    assert locked == {"Test", "Work data", "Model settings", "Vision settings", "Port settings"}
    home._tiles["Test"].invoke()
    home._tiles["Test"]._icon.event_generate("<Button-1>")
    assert app._screen is home


@pytest.mark.parametrize("size", ["1180x700+0+0", "1500x840+0+0"])
def test_the_support_page(app, size):
    app.context.config.plc.port = "COM3"
    app.context.config.database.password = "do-not-show"
    app.geometry(size)
    app.show_home()
    app._screen._tiles["Support"].invoke()
    screen = app._screen
    app.update()

    def labels(widget):
        for child in widget.winfo_children():
            yield from labels(child)
            if child.winfo_class() in ("TLabel", "Label"):
                yield child

    shown = {str(label.cget("text")): label for label in labels(screen)}
    assert {"+91 99623 44614", "info@iracrat.com", "PB1", "COM3 at 9600", str(app.context.config.path)} <= set(shown)
    assert not any("do-not-show" in text for text in shown)
    for label in labels(screen):  # all of it, without scrolling
        assert label.winfo_height() >= label.winfo_reqheight()
        assert label.winfo_rooty() + label.winfo_height() <= screen.winfo_rooty() + screen.winfo_height()


def texts(chart):
    return [chart.itemcget(item, "text") for item in chart.find_all() if chart.type(item) == "text"]


def test_a_chart_shows_the_values_of_the_part(app):
    chart = LineChart(app.content, "LENGTH - GRAPH", ("P1", "P2"), empty=(-5, 5), height=200)
    chart.pack(fill="both", expand=True)
    app.update()
    assert {"LENGTH - GRAPH", "-5", "5", "1", "8", "P1", "P2"} <= set(texts(chart))

    chart.show_series(["P2"])
    chart.load([{"P1": 90.0, "P2": 2.9}])  # one cable is a dot, not a line
    assert "P1" not in texts(chart) and "2" not in texts(chart)[-3:]
    chart.load([{"P1": 90.0, "P2": value} for value in (2.9, 12.9, None, 7.0, 8.0)])
    low, high = chart._scale()
    assert low <= 2.9 and 12.9 <= high < 20
    lines = [item for item in chart.find_all() if chart.type(item) == "line"]
    curves = [item for item in lines if chart.itemcget(item, "smooth") == "raw"]
    assert len(curves) == 2  # an unreadable value leaves a gap


def test_a_curve_goes_through_every_value_and_not_beyond():
    points = [(0, 50.0), (10, 10.0), (20, 10.0), (30, 90.0)]
    line = _curve(points)
    pairs = list(zip(line[::2], line[1::2]))
    assert pairs[::3] == points
    assert min(y for _, y in pairs) == 10 and max(y for _, y in pairs) == 90


def test_the_good_cables_of_every_hour(app):
    chart = HourChart(app.content, "UPH", height=200)
    chart.pack(fill="both", expand=True)
    app.update()
    assert "10" in texts(chart) and texts(chart)[-2:] == ["NOW  0", "DAY  0"]
    now = datetime.now().hour
    chart.show({now: 7, (now + 1) % 24: 45})
    assert texts(chart)[-2:] == ["NOW  7", "DAY  52"] and chart._scale() == (0, 50)
    bars = [item for item in chart.find_all() if chart.type(item) == "rectangle"][:2]
    assert sorted(chart.itemcget(bar, "outline") for bar in bars) == ["#006400", "#ffffff"]
    chart._hour = (now - 1) % 24  # an hour has begun since
    chart._follow_the_clock()
    assert chart._hour == now


def test_the_knob_of_a_slider_is_where_its_value_is(app):
    for style in ("TScale", "Card.TScale"):
        slider = ttk.Scale(app.content, from_=0, to=1, value=0.7, length=300, style=style)
        slider.pack()
        app.update()
        x, y = slider.coords()
        assert 180 < x < 230 and slider.identify(x, y).endswith("slider")
        assert not slider.identify(20, y).endswith("slider")


def test_picking_a_date(app):
    changes = []
    field = DateField(app.content, date(2026, 3, 5), latest=date(2026, 4, 10), on_change=lambda: changes.append(1))
    field.pack()

    def buttons():
        return {str(b.cget("text")): b for b in app.grab_current().winfo_children() if b.winfo_class() == "TButton"}

    field._pick()
    assert buttons()["5"].cget("style") == "Chosen.Day.TButton" and buttons()["6"].cget("style") == "Day.TButton"
    buttons()["›"].invoke()
    assert buttons()["10"].instate(["!disabled"]) and buttons()["11"].instate(["disabled"])
    assert buttons()["›"].instate(["disabled"])  # nothing to choose there
    buttons()["9"].invoke()
    assert field.value == date(2026, 4, 9) and len(changes) == 1 and app.grab_current() is None

    field._pick()
    buttons()["Today"].invoke()
    assert field.value == date.today()


def test_the_contents_of_the_manual_follow_the_text(app):
    app.show(ManualScreen)
    app.update()
    screen = app._screen
    rows = screen._contents.get_children()
    screen._text.yview(screen._sections[3])
    app.update()
    assert screen._contents.selection() == (rows[3],)
    screen._contents.selection_set(rows[-1])  # too short to get to the top
    app.update()
    assert screen._contents.selection() == (rows[-1],)
