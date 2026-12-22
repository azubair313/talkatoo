from __future__ import annotations

import shlex
import subprocess


def paste(text: str, command: str = "wtype") -> None:
    """Type the given text at the cursor using the configured paste command."""
    if not text:
        return

    # Escape for shell safety — wtype/ydotool don't support direct stdin
    if command == "wtype":
        _wtype(text)
    else:
        parts = shlex.split(command)
        proc = subprocess.Popen(parts, stdin=subprocess.PIPE)
        proc.communicate(input=text.encode())
        if proc.returncode:
            raise RuntimeError(f"{command} exited with code {proc.returncode}")


def _wtype(text: str) -> None:
    """Use wtype to type text, escaping special characters. Falls back to clipboard."""
    try:
        proc = subprocess.Popen(
            ["wtype", text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        proc.wait()
        if proc.returncode == 0:
            return
    except FileNotFoundError:
        pass

    # Fallback to clipboard if wtype fails (e.g., GNOME Wayland compositor restrictions)
    try:
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk, Gdk
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_text(text, -1)
        cb.store()
        
        # Notify the user
        subprocess.run(["notify-send", "Dictation Copied", "Pasting via wtype blocked by Wayland. Copied to clipboard instead."])
    except Exception as e:
        raise RuntimeError(f"wtype failed and clipboard fallback failed: {e}")

