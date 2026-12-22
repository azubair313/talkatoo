from __future__ import annotations

import os
import signal
import subprocess
import tempfile
from pathlib import Path


class Recorder:
    """Records audio to a temp WAV file using pw-record."""

    def __init__(self, device: str = "default"):
        self._device = device
        self._tmp_path: Path | None = None
        self._proc: subprocess.Popen | None = None

    def start(self) -> None:
        """Start recording. Call stop() to finish."""
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        self._tmp_path = Path(tmp.name)

        self._proc = subprocess.Popen(
            [
                "pw-record",
                "--rate",
                "16000",
                "--target",
                self._device,
                str(self._tmp_path),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid,
        )

    def stop(self) -> Path:
        """Stop recording and return path to the WAV file."""
        assert self._proc is not None
        assert self._tmp_path is not None

        try:
            os.killpg(os.getpgid(self._proc.pid), signal.SIGTERM)
            self._proc.wait(timeout=3)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            self._proc.kill()
            self._proc.wait()

        path = self._tmp_path
        self._proc = None
        self._tmp_path = None
        return path
