import pytest

from eol_tester.config import Config
from eol_tester.station_files import StationFileError, StationFiles, parse_address


def test_settings_survive_a_save_and_reload(tmp_path):
    path = tmp_path / "config.ini"
    path.write_text("[database]\nhost = db.local\npassword = 50%off\n")
    config = Config.load(path)
    config.machine_id = "PB1"
    config.lvdt.port = "COM3"
    config.loadcells[3].baud = 19200
    config.save()

    again = Config.load(path)
    assert again.database.host == "db.local"
    assert again.database.password == "50%off"
    assert (again.machine_id, again.lvdt.port, again.loadcells[3].baud) == ("PB1", "COM3", 19200)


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
