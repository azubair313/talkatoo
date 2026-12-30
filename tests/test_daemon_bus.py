"""The real daemon process on a private bus, with fake audio, model and paste."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("dasbus")
pytest.importorskip("gi")

from gi.repository import Gio, GLib  # noqa: E402

from talkatoo.cli import BUS_NAME, BUS_PATH  # noqa: E402

if not shutil.which("dbus-daemon"):
    pytest.skip("dbus-daemon is not installed", allow_module_level=True)

ROOT = Path(__file__).resolve().parent.parent

# Transcription blocks the daemon's main thread until the "release" file exists.
DAEMON = """
import sys, time, types
from pathlib import Path
from talkatoo import cli

tmp = Path(sys.argv[1])

class Recorder:
    def __init__(self, device):
        pass
    def start(self):
        (tmp / "rec.wav").write_bytes(bytes(1000))
    def stop(self):
        return tmp / "rec.wav"

class Transcriber:
    def __init__(self, language):
        pass
    def transcribe(self, path):
        while not (tmp / "release").exists():
            time.sleep(0.01)
        if (tmp / "fail").exists():
            raise RuntimeError("boom")
        return "hello"

sys.modules["talkatoo.transcriber"] = types.SimpleNamespace(Transcriber=Transcriber)
cli.Recorder = Recorder
cli.paste = lambda text, command: (tmp / "pasted").write_text(text)
cli.cfg.load = lambda: types.SimpleNamespace(
    audio_device="default", language="en", paste_command="x")
cli._daemon_mode()
"""


def wait_for(condition, timeout=10):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)


class Client:
    def __init__(self, address):
        self.states = []
        self.bus = Gio.DBusConnection.new_for_address_sync(
            address,
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
            | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
        self.bus.signal_subscribe(
            None, BUS_NAME, "StateChanged", BUS_PATH, None,
            Gio.DBusSignalFlags.NONE,
            lambda *args: self.states.append(args[5].unpack()[0]))

    def has_daemon(self):
        return self.bus.call_sync(
            "org.freedesktop.DBus", "/org/freedesktop/DBus",
            "org.freedesktop.DBus", "NameHasOwner",
            GLib.Variant("(s)", (BUS_NAME,)), None,
            Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]

    def call(self, method):
        """Send a call without waiting; its outcome is appended to the result."""
        outcome = []

        def done(bus, result):
            try:
                bus.call_finish(result)
                outcome.append(None)
            except GLib.Error as error:
                outcome.append(error)

        self.bus.call(BUS_NAME, BUS_PATH, BUS_NAME, method, None, None,
                      Gio.DBusCallFlags.NONE, 10000, None, done)
        return outcome


@pytest.fixture
def client(tmp_path):
    bus = subprocess.Popen(
        ["dbus-daemon", "--session", "--nofork", "--print-address"],
        stdout=subprocess.PIPE, text=True)
    daemon = None
    try:
        address = bus.stdout.readline().strip()
        if not address:
            pytest.skip("dbus-daemon could not start a private bus")
        client = Client(address)
        daemon = subprocess.Popen(
            [sys.executable, "-c", DAEMON, str(tmp_path)], cwd=ROOT,
            env={**os.environ, "DBUS_SESSION_BUS_ADDRESS": address})
        wait_for(client.has_daemon)
        yield client
        client.bus.set_exit_on_close(False)
        client.bus.close_sync(None)
    finally:
        for process in (daemon, bus):
            if process:
                process.kill()
                process.wait()
        bus.stdout.close()


def test_transcribing_is_announced_first_and_a_press_meanwhile_is_queued(client, tmp_path):
    client.call("ToggleRecording")
    stop = client.call("ToggleRecording")
    wait_for(lambda: client.states == ["recording", "transcribing"])

    press = client.call("ToggleRecording")
    with pytest.raises(AssertionError, match="timed out"):
        wait_for(lambda: stop or press or len(client.states) > 2, timeout=0.3)
    assert not (tmp_path / "pasted").exists()

    (tmp_path / "release").touch()
    wait_for(lambda: stop and press)
    assert stop == press == [None]
    assert client.states == ["recording", "transcribing", "idle", "recording"]
    assert (tmp_path / "pasted").read_text() == "hello"


def test_stop_reports_transcription_errors_to_the_caller(client, tmp_path):
    (tmp_path / "release").touch()
    (tmp_path / "fail").touch()
    client.call("StartRecording")
    stop = client.call("StopRecording")
    wait_for(lambda: stop)
    assert "boom" in stop[0].message
    assert client.states == ["recording", "transcribing", "idle"]
