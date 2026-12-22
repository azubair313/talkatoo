from __future__ import annotations

import argparse
import signal
import sys

from dasbus.connection import SessionMessageBus
from dasbus.loop import EventLoop
from dasbus.server.interface import dbus_interface
from dasbus.typing import *

from . import config as cfg
from .paster import paste
from .recorder import Recorder
from .transcriber import Transcriber

BUS_NAME = "com.talkatoo.Daemon2"
BUS_PATH = "/com/talkatoo/Daemon"


@dbus_interface(BUS_NAME)
class TalkatooDaemon:
    """D-Bus service for talkatoo push-to-talk."""

    def __init__(self, config, recorder, transcriber):
        self._config = config
        self._recorder = recorder
        self._transcriber = transcriber
        self._recording = False

    def StartRecording(self):
        if self._recording:
            return
        print("  Recording...")
        self._recorder.start()
        self._recording = True

    def StopRecording(self):
        if not self._recording:
            return
        audio_path = self._recorder.stop()
        self._recording = False

        if audio_path.stat().st_size <= 44:
            audio_path.unlink(missing_ok=True)
            return

        print("  Transcribing...", end="", flush=True)
        text = self._transcriber.transcribe(audio_path)
        audio_path.unlink(missing_ok=True)

        if text:
            paste(text, self._config.paste_command)
            print(f"  → {text}")
        else:
            print()

    def ToggleRecording(self):
        if self._recording:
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

    recorder = Recorder(config.audio_device)
    transcriber = Transcriber(config.language)

    bus = SessionMessageBus()
    daemon = TalkatooDaemon(config, recorder, transcriber)
    bus.publish_object(BUS_PATH, daemon)
    bus.register_service(BUS_NAME)

    print(f"talkatoo daemon ready. Use `talkatoo --record` / `talkatoo --stop` from another terminal.")
    print("Or install the GNOME extension (not working on Wayland).")

    loop = EventLoop()

    def _shutdown():
        loop.quit()

    signal.signal(signal.SIGINT, lambda *_: _shutdown())
    signal.signal(signal.SIGTERM, lambda *_: _shutdown())

    loop.run()
    print("\nExiting.")
