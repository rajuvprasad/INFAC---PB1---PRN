"""The part that seed.py adds for testing."""

import shutil

import pytest

import db as settings
import seed
from eol_tester import demo
from eol_tester.config import Config, PortConfig
from eol_tester.context import AppContext
from eol_tester.domain import DEVICES, Model
from eol_tester.session import SessionError, build_engine
from eol_tester.station_files import StationFiles

EXAMPLE = demo.PROJECT_DIR / "demo" / "station_files"


@pytest.fixture
def station(db, tmp_path, monkeypatch):
    """A station that is set up, except that its station files are still empty."""
    monkeypatch.setattr(demo, "DEMO_DIR", tmp_path / "demo")
    config = Config(path=tmp_path / "config.ini", database=db.config, machine_id="PB1")
    config.archive_folder_1 = config.archive_folder_2 = str(tmp_path)
    config.loadcells = [PortConfig(f"COM{number}") for number in range(5, 9)]
    (tmp_path / "station_files").mkdir()
    return AppContext.create(config, StationFiles(tmp_path / "station_files"))


def fill_station_files(station):
    shutil.copytree(EXAMPLE, station.files.folder, dirs_exist_ok=True)


def start(station):
    return build_engine(
        config=station.config, database=station.database, files=station.files, rig=None, printer=None,
        alc_code=seed.PART.alc_code, employee_code="1234", emit=print,
    )  # fmt: skip


def test_the_part_can_be_tested_and_edited(station):
    fill_station_files(station)
    part = seed.add_part(station)
    assert seed.still_missing(station, part) == []
    _, setup = start(station)
    assert setup.model == part and [spec.device for spec in part.specs] == list(DEVICES)
    # What Model settings asks for before it saves a part.
    assert part.model_name and part.plc_address and part.label_template
    assert (demo.DEMO_DIR / "cable.png").samefile(part.image_path)


def test_a_second_run_keeps_what_was_changed(station):
    fill_station_files(station)
    part = seed.add_part(station)
    part.model_name, part.specs[0].normal_max = "My cable", 22
    station.models.update(part, "E1")
    assert seed.add_part(station) == part
    assert station.models.part_numbers() == [part.part_number]


def test_a_part_from_before_gets_the_other_specifications(station):
    """And keeps the limits that were set for it."""
    fill_station_files(station)
    part = seed.add_part(station)
    part.specs = [spec for spec in part.specs if spec.device in ("L1", "P1", "P2")]
    part.specs[0].normal_max = 80
    station.models.update(part, "E1")
    specs = seed.add_part(station).specs
    assert [spec.device for spec in specs] == list(DEVICES)
    assert (specs[0].normal_max, specs[1].normal_max) == (80, 25)


def test_a_load_cell_without_a_port_is_named(station):
    fill_station_files(station)
    station.config.loadcells[1] = station.config.loadcells[3] = PortConfig()
    part = seed.add_part(station)
    assert ["No port is set for L2, L4" in problem for problem in seed.still_missing(station, part)] == [True]
    part.specs = [spec for spec in part.specs if spec.device not in ("L2", "L4")]
    assert seed.still_missing(station, part) == []


def test_what_was_empty_is_filled_in_later(station):
    part = seed.add_part(station)
    problems = "\n".join(seed.still_missing(station, part))
    assert "InputSensors" not in problems, "a machine may have no sensors"
    for name in ("EmployeeCodes", "ProcessStatus", "ProgramSelection", "LotLabel", "STARTING_ENTRY"):
        assert name in problems
    with pytest.raises(SessionError):
        start(station)

    fill_station_files(station)
    part = seed.add_part(station)
    assert part.plc_address and part.label_template and seed.still_missing(station, part) == []
    start(station)


def test_the_program_of_another_part_is_left_alone(station):
    fill_station_files(station)
    first, second = station.files.plc_programs()[:2]
    station.models.add(Model("CBL-1", "Cable", "A1", first), "E1")
    assert seed.add_part(station).plc_address == second


def test_other_parts_and_deleted_ones_stop_it(station):
    station.models.add(Model("CBL-1", "Cable", seed.PART.alc_code), "E1")
    with pytest.raises(SystemExit, match="ALC code"):
        seed.add_part(station)
    assert station.models.part_numbers() == ["CBL-1"]


def test_a_deleted_part_stays_deleted(station):
    part = seed.add_part(station)
    station.models.deactivate(part.part_number, "E1")
    with pytest.raises(SystemExit, match="was deleted"):
        seed.add_part(station)
    assert station.models.active() == []


def test_the_command(db, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(demo, "DEMO_DIR", tmp_path / "demo")
    monkeypatch.setenv("EOL_CONFIG", str(tmp_path / "config.ini"))
    monkeypatch.delenv("EOL_DB_PASSWORD", raising=False)
    for name in ("host", "port", "user", "password"):
        monkeypatch.setattr(settings, name.upper(), getattr(db.config, name))
    monkeypatch.setattr(settings, "DATABASE", db.config.name)
    seed.main()
    shown = capsys.readouterr().out
    assert "TEST-001" in shown and "TEST1" in shown and "machine ID" in shown

    monkeypatch.setattr(settings, "USER", "nobody")
    monkeypatch.setattr(settings, "PASSWORD", "wrong")
    with pytest.raises(SystemExit, match="db.py"):
        seed.main()
