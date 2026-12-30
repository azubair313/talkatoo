"""Config loading, including files written by older versions."""
import tomllib

import pytest

from talkatoo import config


@pytest.fixture
def config_path(tmp_path, monkeypatch):
    path = tmp_path / "config.toml"
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "CONFIG_PATH", path)
    monkeypatch.setattr(config, "MODEL_DIR", tmp_path / "models")
    return path


def test_old_config_with_keybinding_section_still_loads(config_path):
    config_path.write_text(
        '[keybinding]\nkey_name = "KEY_RIGHTCTRL"\n\n'
        '[audio]\ndevice = "mic"\n\n'
        '[model]\nlanguage = "de"\n\n'
        '[paste]\ncommand = "wtype"\n'
    )
    assert config.load() == config.Config(
        audio_device="mic", language="de", paste_command="wtype"
    )


def test_generated_default_config_has_no_keybinding_section(config_path):
    config.load()
    assert set(tomllib.loads(config_path.read_text())) == {"audio", "model", "paste"}
