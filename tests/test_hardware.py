import math
import os
import select
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from eol_tester.config import Config, PortConfig
from eol_tester.hardware.frames import parse_lengths, parse_load
from eol_tester.hardware.plc import Plc
from eol_tester.hardware.rig import RigCallbacks, RigError
from eol_tester.hardware.serial_line import SerialLine
from eol_tester.hardware.serial_rig import SerialRig


def test_load_frames():
    assert parse_load("ID01,+0012.3") == 12.3
    assert parse_load("ID01,  7.5 ") == 7.5
    assert parse_load("ID01,ERR") is None
    assert parse_load("ID01") is None
    assert parse_load("a,b,c") is None


def test_length_frames():
    assert parse_lengths("ID01,2,+0012,-0034\x03") == [0.12, -0.34]
    assert parse_lengths("ID01,4,+0012,-0034,+0100,-0100xx") == [0.12, -0.34, 1.0, -1.0]
    assert parse_lengths("ID01,3,1,2,3") is None
    assert parse_lengths("noise") is None


def test_the_frames_of_machine_at9():
    """As they stood in its log: the count is written as 02, and control characters surround the text."""
    assert parse_lengths("\x0501,02,+0015,+0097\x038@") == [0.15, 0.97]
    assert parse_lengths("\x0501,04,+0015,-0097,+0100,-0001\x038@") == [0.15, -0.97, 1.0, -0.01]
    assert parse_load("ID001,+00010.6") == 10.6


def test_unreadable_lengths_are_not_zero():
    values = parse_lengths("ID01,2,+0012,?????")
    assert values[0] == 0.12 and math.isnan(values[1])
    assert math.isnan(parse_lengths("ID01,2,+0012")[1])


pty_only = pytest.mark.skipif(sys.platform == "win32", reason="needs pseudo-terminals")


def crc(data: bytes) -> bytes:
    value = 0xFFFF
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ 0xA001 if value & 1 else value >> 1
    return value.to_bytes(2, "little")


class Device:
    """The far end of a serial cable. respond(data) returns the bytes to send back."""

    def __init__(self, respond):
        self._master, slave = os.openpty()
        self.path = os.ttyname(slave)
        self._slave = slave
        self._respond = respond
        self._closing = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send(self, data: bytes) -> None:
        os.write(self._master, data)

    def _run(self):
        # Poll instead of blocking: on macOS, closing a pty waits for a blocked read.
        while not self._closing.is_set():
            if not select.select([self._master], [], [], 0.02)[0]:
                continue
            reply = self._respond(os.read(self._master, 256))
            if reply:
                os.write(self._master, reply)

    def close(self):
        self._closing.set()
        self._thread.join()
        os.close(self._master)
        os.close(self._slave)


class FakePlc(Device):
    """A Modbus RTU station written from the protocol description, not with pymodbus."""

    def __init__(self, station=1):
        self.station = station
        self.coils = {}
        self.inputs = {}
        super().__init__(self._answer)

    def _answer(self, request):
        assert crc(request[:-2]) == request[-2:]
        station, function = request[0], request[1]
        address = int.from_bytes(request[2:4], "big")
        if station != self.station:
            return None
        if function == 5:
            self.coils[address] = request[4:6] == b"\xff\x00"
            return request
        table = {1: self.coils, 2: self.inputs}[function]
        body = bytes([station, function, 1, int(table.get(address, False))])
        return body + crc(body)


@pytest.fixture
def fake_plc():
    plc = FakePlc()
    yield plc
    plc.close()


@pty_only
def test_plc_reads_and_writes(fake_plc):
    plc = Plc(PortConfig(fake_plc.path, 9600), 1)
    plc.write_coil(0x0800, True)
    assert fake_plc.coils == {0x0800: True}
    assert plc.read_coil(0x0800) is True
    assert plc.read_coil(0x0801) is False
    fake_plc.inputs[0x0400] = True
    assert plc.read_input(0x0400) is True
    plc.write_coil(0x0800, False)
    assert plc.read_coil(0x0800) is False
    plc.close()


@pty_only
def test_a_silent_plc_is_an_error_not_a_hang(fake_plc):
    plc = Plc(PortConfig(fake_plc.path, 9600), 7)
    started = time.monotonic()
    with pytest.raises(RigError, match="no answer from station 7"):
        plc.read_coil(1)
    assert time.monotonic() - started < 2
    plc.close()


def test_what_a_sensor_sends_is_passed_on_as_it_came(monkeypatch):
    """Also without the end of a line, so that the log can show what is wrong with it."""
    chunks = [b"ID01,2,+00", b"12,-0034\r\nID0", b"1,2,+0001"]

    class Port:
        in_waiting = 0

        def __init__(self, *_, **__):
            pass

        def read(self, _):
            time.sleep(0.002)
            return chunks.pop(0) if chunks else b""

        def close(self):
            pass

    monkeypatch.setattr("eol_tester.hardware.serial_line.serial.Serial", Port)
    lines, raw = [], []
    line = SerialLine("LVDT", PortConfig("COM5"), lines.append, pytest.fail, raw.append)
    deadline = time.monotonic() + 2
    while len(raw) < 3 and time.monotonic() < deadline:
        time.sleep(0.002)
    line.close()
    assert lines == ["ID01,2,+0012,-0034"]
    assert b"".join(raw) == b"ID01,2,+0012,-0034\r\nID01,2,+0001"


@pty_only
def test_the_rig_end_to_end(fake_plc, tmp_path):
    cell = Device(lambda data: b"ID01,+0015.5\r\n" if data == b"ID01P" else None)
    lvdt = Device(lambda data: None)
    config = Config(
        path=tmp_path / "config.ini",
        plc=PortConfig(fake_plc.path),
        lvdt=PortConfig(lvdt.path),
        loadcells=[PortConfig(cell.path), PortConfig(), PortConfig(), PortConfig()],
    )
    loads, lengths, errors, raw = [], [], [], {"L1": b"", "LVDT": b""}
    rig = SerialRig(config)
    rig.open(
        RigCallbacks(
            lambda d, v: loads.append((d, v)), lengths.append, errors.append,
            lambda device, data: raw.update({device: raw[device] + data}),
        )
    )  # fmt: skip
    rig.request_loads(["L1"])
    lvdt.send(b"ID01,2,+00")  # a frame arriving in two pieces
    time.sleep(0.05)
    lvdt.send(b"12,-0034\r\n")
    rig.write_coil(5, True)
    assert rig.read_coils([5, 6]) == [True, False]

    deadline = time.monotonic() + 2
    while not (loads and lengths) and time.monotonic() < deadline:
        time.sleep(0.01)
    assert loads == [("L1", 15.5)]
    assert lengths == [[0.12, -0.34]]
    assert raw == {"L1": b"ID01,+0015.5\r\n", "LVDT": b"ID01,2,+0012,-0034\r\n"}
    rig.close()
    assert errors == []
    cell.close()
    lvdt.close()


def test_a_load_cell_without_a_port_does_not_keep_the_others_from_being_read(tmp_path):
    asked = []
    rig = SerialRig(Config(path=tmp_path / "config.ini"))
    rig._cells = {device: SimpleNamespace(write=lambda _, device=device: asked.append(device)) for device in ("L1", "L4")}
    rig.request_loads(["L1", "L3", "L4"])
    assert asked == ["L1", "L4"]


def test_missing_ports_are_named(tmp_path):
    rig = SerialRig(Config(path=tmp_path / "config.ini"))
    with pytest.raises(RigError, match="PLC, LVDT, Load cell 1"):
        rig.open(RigCallbacks(print, print, print))
