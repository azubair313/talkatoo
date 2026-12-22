from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


CONFIG_DIR = Path.home() / ".config" / "talkatoo"
CONFIG_PATH = CONFIG_DIR / "config.toml"
MODEL_DIR = Path.home() / ".local" / "share" / "talkatoo"


@dataclass
class Config:
    key_name: str = "KEY_RIGHTCTRL"
    audio_device: str = "default"
    language: str = "en"
    paste_command: str = "wtype"


def load() -> Config:
    if not CONFIG_PATH.exists():
        _write_default()
    with open(CONFIG_PATH, "rb") as f:
        data = tomllib.load(f)
    return _merge(data)


def _write_default():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    content = f"""\
# talkatoo configuration

[keybinding]
# evdev key name to hold while dictating
key_name = "KEY_RIGHTCTRL"

[audio]
# pw-record device (run `pw-cli list-objects | grep node.name` to list)
device = "default"

[model]
# Model size for faster-whisper (tiny, base, small, medium, large-v3)
# The .en variants (tiny.en, base.en, etc.) are English-only and slightly faster
# Models are auto-downloaded to {MODEL_DIR}
size = "base.en"
language = "en"

[paste]
command = "ydotool type -f -"
"""
    CONFIG_PATH.write_text(content)
    print(f"Created default config at {CONFIG_PATH}")


def _merge(data: dict) -> Config:
    cfg = Config()
    if kb := data.get("keybinding"):
        cfg.key_name = kb.get("key_name", cfg.key_name)
    if audio := data.get("audio"):
        cfg.audio_device = audio.get("device", cfg.audio_device)
    if model := data.get("model"):
        cfg.language = model.get("language", cfg.language)
    if paste := data.get("paste"):
        cfg.paste_command = paste.get("command", cfg.paste_command)
    return cfg
