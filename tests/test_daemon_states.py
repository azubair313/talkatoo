"""State-machine tests for the talkatoo daemon (no audio, model or bus needed)."""
import threading
from types import SimpleNamespace

import pytest

pytest.importorskip("dasbus")

from talkatoo import cli  # noqa: E402


class FakeRecorder:
    def __init__(self, tmp_path, size=1000):
        self._path = tmp_path / "rec.wav"
        self._size = size

    def start(self):
        self._path.write_bytes(b"\0" * self._size)

    def stop(self):
        return self._path


class FakeTranscriber:
    def __init__(self, text="hello", error=None):
        self.text = text
        self.error = error
        self.release = threading.Event()
        self.release.set()
        self.started = threading.Event()

    def transcribe(self, path):
        self.started.set()
        self.release.wait(5)
        if self.error:
            raise self.error
        return self.text


@pytest.fixture
def pasted(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "paste", lambda text, command: calls.append(text))
    return calls


def make(tmp_path, size=1000, **transcriber_kwargs):
    events = []
    daemon = cli.TalkatooDaemon(
        SimpleNamespace(paste_command="x"),
        FakeRecorder(tmp_path, size),
        FakeTranscriber(**transcriber_kwargs),
        call_soon=lambda func, *args: events.append(args[0]),
    )
    return daemon, events


def test_full_cycle_publishes_every_transition(tmp_path, pasted):
    daemon, events = make(tmp_path)
    assert daemon.State == "idle"
    daemon.ToggleRecording()
    assert daemon.State == "recording"
    daemon.ToggleRecording()
    daemon._worker.join(5)
    assert events == ["recording", "transcribing", "idle"]
    assert daemon.State == "idle"
    assert pasted == ["hello"]
    assert not (tmp_path / "rec.wav").exists()


def test_empty_recording_returns_to_idle(tmp_path, pasted):
    daemon, events = make(tmp_path, size=44)
    daemon.StartRecording()
    daemon.StopRecording()
    assert events == ["recording", "idle"]
    assert daemon._worker is None
    assert pasted == []


def test_empty_transcription_returns_to_idle(tmp_path, pasted):
    daemon, events = make(tmp_path, text="")
    daemon.StartRecording()
    daemon.StopRecording()
    daemon._worker.join(5)
    assert events == ["recording", "transcribing", "idle"]
    assert pasted == []


def test_transcription_error_returns_to_idle(tmp_path, pasted):
    daemon, events = make(tmp_path, error=RuntimeError("boom"))
    daemon.StartRecording()
    daemon.StopRecording()
    daemon._worker.join(5)
    assert events == ["recording", "transcribing", "idle"]
    assert not (tmp_path / "rec.wav").exists()


def test_paste_error_returns_to_idle(tmp_path, monkeypatch):
    def fail(text, command):
        raise RuntimeError("paste failed")

    monkeypatch.setattr(cli, "paste", fail)
    daemon, events = make(tmp_path)
    daemon.StartRecording()
    daemon.StopRecording()
    daemon._worker.join(5)
    assert events[-1] == "idle"


def test_stop_returns_before_transcription_finishes(tmp_path, pasted):
    daemon, events = make(tmp_path)
    daemon._transcriber.release.clear()
    daemon.StartRecording()
    daemon.StopRecording()
    assert daemon._transcriber.started.wait(5)
    assert daemon.State == "transcribing"
    daemon._transcriber.release.set()
    daemon._worker.join(5)
    assert daemon.State == "idle"


def test_toggle_while_transcribing_is_ignored(tmp_path, pasted):
    daemon, events = make(tmp_path)
    daemon._transcriber.release.clear()
    daemon.StartRecording()
    daemon.StopRecording()
    daemon.ToggleRecording()
    daemon.StartRecording()
    daemon.StopRecording()
    assert daemon.State == "transcribing"
    assert events == ["recording", "transcribing"]
    daemon._transcriber.release.set()
    daemon._worker.join(5)
    assert events == ["recording", "transcribing", "idle"]


def test_redundant_calls_do_not_emit(tmp_path, pasted):
    daemon, events = make(tmp_path)
    daemon.StopRecording()
    daemon.StartRecording()
    daemon.StartRecording()
    assert events == ["recording"]
