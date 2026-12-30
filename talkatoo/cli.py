# No `from __future__ import annotations` here: dasbus reads the real type hints.
import argparse
import signal
import sys
import threading
import traceback

from dasbus.connection import SessionMessageBus
from dasbus.loop import EventLoop
from dasbus.server.interface import dbus_interface, dbus_signal
from dasbus.typing import Str

from . import config as cfg
from .paster import paste
from .recorder import Recorder

BUS_NAME = "com.talkatoo.Daemon2"
BUS_PATH = "/com/talkatoo/Daemon"

STATE_IDLE = "idle"
STATE_RECORDING = "recording"
STATE_TRANSCRIBING = "transcribing"


def _glib_call_soon(func, *args):
    """Run func on the GLib main loop, so D-Bus signals leave from one thread."""
    from gi.repository import GLib

    def run():
        func(*args)
        return GLib.SOURCE_REMOVE

    GLib.idle_add(run)


@dbus_interface(BUS_NAME)
class TalkatooDaemon:
    """D-Bus service for talkatoo push-to-talk.

    The `State` property is "idle", "recording" or "transcribing". Every
    change is announced with the `StateChanged` signal; the GNOME extension
    uses it to show the top-bar indicator.

    Transcription and paste run on a worker thread, so the D-Bus methods
    return at once. While transcribing, StartRecording / ToggleRecording are
    ignored: a press during that time never starts overlapping work.
    """

    def __init__(self, config, recorder, transcriber, call_soon=_glib_call_soon):
        self._config = config
        self._recorder = recorder
        self._transcriber = transcriber
        self._call_soon = call_soon
        self._state = STATE_IDLE
        self._worker = None

    @property
    def State(self) -> Str:
        """Current state: idle, recording or transcribing."""
        return self._state

    @dbus_signal
    def StateChanged(self, state: Str):
        """The state changed."""
        pass

    def _set_state(self, state):
        self._state = state
        self._call_soon(self.StateChanged, state)

    def StartRecording(self):
        if self._state != STATE_IDLE:
            return
        print("  Recording...")
        self._recorder.start()
        self._set_state(STATE_RECORDING)

    def StopRecording(self):
        if self._state != STATE_RECORDING:
            return
        try:
            audio_path = self._recorder.stop()
        except Exception:
            self._set_state(STATE_IDLE)
            raise

        if audio_path.stat().st_size <= 44:
            audio_path.unlink(missing_ok=True)
            self._set_state(STATE_IDLE)
            return

        self._set_state(STATE_TRANSCRIBING)
        self._worker = threading.Thread(
            target=self._transcribe_and_paste, args=(audio_path,), daemon=True
        )
        self._worker.start()

    def _transcribe_and_paste(self, audio_path):
        try:
            print("  Transcribing...", end="", flush=True)
            text = self._transcriber.transcribe(audio_path)
            if text:
                paste(text, self._config.paste_command)
                print(f"  → {text}")
            else:
                print()
        except Exception:
            print()
            traceback.print_exc()
        finally:
            audio_path.unlink(missing_ok=True)
            self._set_state(STATE_IDLE)

    def ToggleRecording(self):
        if self._state == STATE_RECORDING:
            self.StopRecording()
        else:
            self.StartRecording()


def main():
    parser = argparse.ArgumentParser(prog="talkatoo")
    parser.add_argument("--record", action="store_true", help="Start recording")
    parser.add_argument("--stop", action="store_true", help="Stop recording and type text")
    parser.add_argument("--toggle", action="store_true", help="Toggle recording state")
    args = parser.parse_args()

    if args.record or args.stop or args.toggle:
        _cli_mode(args)
    else:
        _daemon_mode()


def _cli_mode(args):
    import dbus
    bus = dbus.SessionBus()
    proxy = bus.get_object(BUS_NAME, BUS_PATH)
    iface = dbus.Interface(proxy, BUS_NAME)
    if args.record:
        print("Recording...")
        iface.StartRecording()
    elif args.stop:
        print("Stopping and transcribing...")
        iface.StopRecording()
    elif args.toggle:
        print("Toggling recording...")
        iface.ToggleRecording()


def _daemon_mode():
    config = cfg.load()

    from .transcriber import Transcriber

    recorder = Recorder(config.audio_device)
    transcriber = Transcriber(config.language)

    bus = SessionMessageBus()
    daemon = TalkatooDaemon(config, recorder, transcriber)
    bus.publish_object(BUS_PATH, daemon)
    bus.register_service(BUS_NAME)

    print("talkatoo daemon ready. Use `talkatoo --toggle` (bind it to a key) or `--record` / `--stop`.")
    print("Optional: install the GNOME extension for a top-bar recording indicator.")

    loop = EventLoop()

    def _shutdown():
        loop.quit()

    signal.signal(signal.SIGINT, lambda *_: _shutdown())
    signal.signal(signal.SIGTERM, lambda *_: _shutdown())

    loop.run()
    print("\nExiting.")
