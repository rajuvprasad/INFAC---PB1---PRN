import pytest

import db as settings
from eol_tester.config import Config, DatabaseConfig
from eol_tester.station_files import StationFileError, StationFiles, parse_address


def test_settings_survive_a_save_and_reload(tmp_path):
    path = tmp_path / "config.ini"
    config = Config.load(path)
    config.machine_id = "PB1"
    config.lvdt.port = "COM3"
    config.loadcells[3].baud = 19200
    config.save()

    again = Config.load(path)
    assert (again.machine_id, again.lvdt.port, again.loadcells[3].baud) == ("PB1", "COM3", 19200)


def test_the_label_scan_is_on_until_it_is_switched_off(tmp_path):
    path = tmp_path / "config.ini"
    config = Config.load(path)
    assert config.label_scan
    config.label_scan = False
    config.save()
    assert not Config.load(path).label_scan


def test_the_database_settings_come_from_db_py(tmp_path, monkeypatch):
    monkeypatch.delenv("EOL_DB_PASSWORD", raising=False)
    for name, value in dict(HOST="db.local", PORT="3307", USER="me", PASSWORD="50%off", DATABASE="cables").items():
        monkeypatch.setattr(settings, name, value)
    path = tmp_path / "config.ini"
    assert Config.load(path).database == DatabaseConfig("db.local", 3307, "me", "50%off", "cables")
    assert "no longer used" not in Config.load(path).database_hint

    path.write_text("[database]\nhost = old.local\n")  # as in earlier versions
    config = Config.load(path)
    assert config.database.host == "db.local"
    assert "db.py" in config.database_hint and "no longer used" in config.database_hint
    config.save()
    assert "50%off" not in path.read_text()


def test_password_from_the_environment_is_not_written_to_disk(tmp_path, monkeypatch):
    path = tmp_path / "config.ini"
    monkeypatch.setenv("EOL_DB_PASSWORD", "secret")
    config = Config.load(path)
    assert config.database.password == "secret"
    config.save()
    assert "secret" not in path.read_text()


def test_station_is_ready_only_with_an_id_and_two_real_folders(tmp_path):
    config = Config(path=tmp_path / "config.ini", machine_id="PB1", archive_folder_1=str(tmp_path))
    assert not config.is_station_ready
    config.archive_folder_2 = str(tmp_path / "missing")
    assert not config.is_station_ready
    config.archive_folder_2 = str(tmp_path)
    assert config.is_station_ready


def test_plc_addresses_are_a_letter_followed_by_hex():
    assert parse_address("M0800") == 0x0800
    assert parse_address(" X0A1F\n") == 0x0A1F
    with pytest.raises(StationFileError):
        parse_address("Mxyz")


def test_missing_and_short_station_files_are_reported(tmp_path):
    files = StationFiles(tmp_path)
    with pytest.raises(StationFileError, match="missing or empty"):
        files.process_status()
    (tmp_path / "ProcessStatus.txt").write_text("M0001,M0002")
    with pytest.raises(StationFileError, match="needs 11"):
        files.process_status()


def test_templates_keep_binary_content_and_lose_the_bom(tmp_path):
    (tmp_path / "a.prn").write_bytes(b"\xef\xbb\xbf^XA\xff\x00^XZ")
    assert StationFiles(tmp_path).template("a.prn") == b"^XA\xff\x00^XZ"
