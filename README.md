# Talkatoo — Offline Voice Dictation for Linux & Wayland

[![GitHub Repository](https://img.shields.io/badge/GitHub-azubair313%2Ftalkatoo-181717?logo=github)](https://github.com/azubair313/talkatoo)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Linux Wayland](https://img.shields.io/badge/Linux-Wayland%20%2F%20Ubuntu%20GNOME-E95420?logo=ubuntu&logoColor=white)](https://github.com/azubair313/talkatoo)
[![Powered by faster-whisper](https://img.shields.io/badge/STT-faster--whisper%20(Offline)-00A67E)](https://github.com/SYSTRAN/faster-whisper)

A fast, local, **100% offline speech-to-text & voice typing tool** built specifically for modern **Linux / Wayland (Ubuntu & GNOME)**.

Hit a keyboard shortcut → speak naturally → hit the shortcut again → your transcribed text is typed directly at your cursor in any app (terminal, CLI coding agents, IDE, browser, Slack, Discord, etc.).

**Repository:** [https://github.com/azubair313/talkatoo](https://github.com/azubair313/talkatoo)

---

## Features

- **100% Offline & Private**: Powered locally by [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (`int8` on CPU). No cloud API keys, subscriptions, or audio leaving your machine.
- **Built for Linux & Wayland (Ubuntu/GNOME)**: Works around Wayland's security restrictions using a clean D-Bus daemon + global shortcut architecture and `ydotool` keystroke injection.
- **Works Everywhere**: Dictate into terminals, AI CLI agents, VS Code, browsers, chat apps, or any focused text field.
- **PipeWire Audio Capture**: Records cleanly at 16 kHz via `pw-record` (built into modern Ubuntu/Linux desktops).
- **Automatic Clipboard Fallback**: If `wtype` is configured and blocked by your compositor, Talkatoo falls back to copying the transcript to your clipboard with a desktop notification.

---

## Requirements & System Setup

Before installing Talkatoo, install `ydotool` (for typing text on Wayland) and `pipx` (for clean isolated CLI installation):

```bash
# 1. Install system dependencies (Ubuntu / Debian)
sudo apt update
sudo apt install ydotool pipx python3-dbus

# 2. Enable and start the ydotool daemon for your user
systemctl --user enable --now ydotool
```

> **Note:** `pw-record` (PipeWire) comes preinstalled on modern Ubuntu/Fedora desktops.

---

## Installation

### Option 1: Install directly with `pipx` from GitHub

```bash
pipx install --system-site-packages git+https://github.com/azubair313/talkatoo.git
```

### Option 2: Clone and install locally

```bash
git clone https://github.com/azubair313/talkatoo.git
cd talkatoo
pipx install --system-site-packages .
```

> We pass `--system-site-packages` so Talkatoo can use your system's `python3-dbus` / PyGObject bindings.
>
> On the **first run**, `faster-whisper` automatically downloads the `base.en` model to `~/.local/share/talkatoo`. After that, Talkatoo runs completely offline.

---

## Keyboard Shortcut Setup (Ubuntu / GNOME Wayland)

Because Wayland prevents background apps from passively listening to global keystrokes, trigger Talkatoo via your desktop's native Custom Shortcuts:

1. Open **Settings** → **Keyboard** → **View and Customize Shortcuts** → **Custom Shortcuts**.
2. Click **+** to add a shortcut:
   - **Name:** `Talkatoo Toggle`
   - **Command:** `talkatoo --toggle` (or `~/.local/bin/talkatoo --toggle` if `~/.local/bin` isn't in GNOME's `PATH`)
   - **Shortcut:** Choose your preferred key (e.g., `F9` or `Super + Space`)

---

## Top-bar Indicator (optional GNOME extension)

The repo ships a small GNOME Shell extension that shows what Talkatoo is doing, so you know when it is listening. It only shows an icon; recording is still driven by your shortcut. It requires **GNOME Shell 50** (check with `gnome-shell --version`).

| Top-bar icon | Meaning |
| --- | --- |
| Red microphone | Recording |
| Spinner-style icon | Transcribing (and typing the result) |
| *(hidden)* | Idle, or the daemon is not running |

Install it from a clone of the repo:

```bash
./install-extension.sh
```

Then **log out and back in** (GNOME Shell on Wayland cannot be restarted in place, so a new extension is only picked up at login), and enable it:

```bash
gnome-extensions enable talkatoo@zubair
```

The extension talks to the daemon over D-Bus (`com.talkatoo.Daemon2`), so start the daemon (`talkatoo`) as usual. The indicator appears and disappears by itself if the daemon starts, stops or restarts. If you press the shortcut while the icon shows "transcribing", the press is queued: a new recording starts once the current text has been typed. Wait for the red microphone before you speak.

---

## Usage

### 1. Start the background daemon

```bash
talkatoo
```

You can also add `talkatoo` to Ubuntu's **Startup Applications** (or run it as a `systemd --user` service) so it starts automatically on login.

### 2. Dictate anywhere

1. Click into any text input (terminal, editor, browser, etc.).
2. Press your shortcut key (`F9`) to start recording.
3. Speak your sentence.
4. Press your shortcut key again to stop — Talkatoo transcribes locally and types the text right at your cursor.

### CLI Commands

```bash
talkatoo           # Start the D-Bus background daemon
talkatoo --toggle  # Toggle recording on/off (recommended for shortcuts)
talkatoo --record  # Explicitly start recording
talkatoo --stop    # Explicitly stop recording and type the transcription
```

---

## Configuration

On first launch, Talkatoo creates `~/.config/talkatoo/config.toml` (see also [`config.toml.example`](config.toml.example)):

```toml
[audio]
# PipeWire input device (run `pw-cli list-objects | grep node.name` to list)
device = "default"

[model]
# faster-whisper model language (e.g. "en")
size = "base.en"
language = "en"

[paste]
# Default for GNOME/Wayland:
command = "ydotool type -f -"
# Alternative on wlroots compositors (Sway/Hyprland):
# command = "wtype"
```

---

## How It Works Under the Hood

1. **Global Shortcut** runs `talkatoo --toggle`.
2. **D-Bus IPC** (`com.talkatoo.Daemon2`) signals the running `talkatoo` background daemon. The daemon publishes its `State` (`idle` / `recording` / `transcribing`) and emits `StateChanged` on every change; the optional extension turns that into the top-bar icon.
3. **PipeWire (`pw-record`)** captures 16 kHz mono audio into a temporary WAV file.
4. **`faster-whisper`** transcribes the audio locally on CPU (`int8`) and deletes the temporary audio file.
5. **`ydotool`** injects the transcribed text directly into the focused window (or `wtype` with automatic GTK clipboard fallback).

---

## Troubleshooting

- **Shortcut doesn't trigger `talkatoo`**: GNOME custom shortcuts sometimes don't include `~/.local/bin` in `PATH`. Use the full path `/home/<your-user>/.local/bin/talkatoo --toggle` in the shortcut command.
- **Text isn't being typed on Wayland**: Check that `ydotool` is running (`systemctl --user status ydotool`) and that your user has permission to access `/dev/uinput`.
- **No top-bar icon**: The extension only supports GNOME Shell 50; on other versions GNOME marks it incompatible and shows no icon (check `gnome-shell --version`). Also make sure the daemon is running, you logged out and back in after `./install-extension.sh`, and `gnome-extensions enable talkatoo@zubair` was run. Check `gnome-extensions show talkatoo@zubair` and `journalctl -f -o cat /usr/bin/gnome-shell` for errors.
- **Wrong microphone selected**: Run `pw-cli list-objects | grep node.name` and set `device` under `[audio]` in `~/.config/talkatoo/config.toml`.

---

## Development

```bash
pip install pytest dasbus   # dasbus needs PyGObject (python3-gi)
pytest                      # the D-Bus test needs dbus-daemon, and is skipped without it
```

---

## Contributing & Feedback

Found a bug or want to suggest an improvement? Open an issue or pull request at:
[https://github.com/azubair313/talkatoo](https://github.com/azubair313/talkatoo)
