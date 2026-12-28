import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import maintenance
import pytest
from advanced_emo import AdvancedEmoRobot
from settings import Settings, settings_path


@pytest.mark.parametrize(
    "data",
    [
        {"axes": {"base": [80, 80, 90]}},
        {"axes": {"base": [0, 90, 181]}},
        {"axes": {"x": [1, 2, 3]}},
        {"axes": {"base": [1, 2]}},
        {"volume": False},
        {"brightness": 0},
        {"speed": 0},
        {"amplitude": 2},
        {"vibration_active_low": 1},
        {"muted": "false"},
        {"sleep_after": 0},
        {"other": 123},
    ],
)
def test_invalid_settings(tmp_path, data):
    path = tmp_path / "test.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        Settings.load(path)


def test_persistence(tmp_path):
    path = tmp_path / "eleo" / "test.json"
    settings = Settings(axes={"base": [82, 85, 91]})
    bot = AdvancedEmoRobot(simulate=True, settings=settings, path=path)
    bot.start()
    for command in ["volume moins", "luminosité plus", "silence"]:
        bot.post(command)
        bot.step()
    bot.shutdown()
    saved = Settings.load(path)
    assert (saved.volume, saved.brightness, saved.muted) == (70, 90, True)
    assert saved.axes == {"base": [82, 85, 91]}
    assert settings_path(True) != settings_path(False)
    other = AdvancedEmoRobot(simulate=True, settings=saved)
    assert (other.audio.volume, other.board.brightness, other.audio.muted) == (70, 90, True)
    other.shutdown()


def test_calibrate_single_servo_and_release(tmp_path, monkeypatch):
    settings = Settings()
    history = []

    class Servo:
        @property
        def angle(self):
            return history[-1]

        @angle.setter
        def angle(self, value):
            history.append(value)

    kit = Mock(return_value=SimpleNamespace(servo={13: Servo()}))
    monkeypatch.setitem(sys.modules, "adafruit_servokit", SimpleNamespace(ServoKit=kit))
    path = tmp_path / "test.json"
    with patch("builtins.input", side_effect=["base", "+", "centre", "sauver", "quitter"]):
        maintenance.calibrate(settings, path, False)
    kit.assert_not_called()
    with patch(
        "builtins.input",
        side_effect=["base", "activer", "centre", "-", "min", "+", "+", "max", "sauver", "quitter"],
    ):
        maintenance.calibrate(settings, path, False)
    assert history == [90, 89, 90, 91, None]
    assert Settings.load(path).axes == {"base": [89, 90, 91]}
    assert not settings.calibrated
    with (
        patch("builtins.input", side_effect=["base", "activer", "-", KeyboardInterrupt]),
        pytest.raises(KeyboardInterrupt),
    ):
        maintenance.calibrate(settings, path, False)
    assert history[-1] is None
    assert Settings.load(path) == settings


def test_exclusive_access():
    with (
        maintenance.robot_lock(),
        pytest.raises(RuntimeError, match="réservé"),
        maintenance.robot_lock(),
    ):
        pytest.fail("deuxième ouverture acceptée")
    with maintenance.robot_lock():
        pass


def test_probe_failure_does_not_cancel_others(monkeypatch, capsys):
    gpio = Mock(return_value="OK")
    audio = Mock(return_value="OK")
    monkeypatch.setattr(maintenance, "check_controller", Mock(side_effect=OSError("I2C")))
    monkeypatch.setattr(maintenance, "check_display", Mock(side_effect=ImportError("SPI")))
    monkeypatch.setattr(maintenance, "check_inputs", gpio)
    monkeypatch.setattr(maintenance, "check_audio", audio)
    assert maintenance.diagnostic(Settings(), "2", True) == 0
    gpio.assert_not_called()
    audio.assert_not_called()
    assert maintenance.diagnostic(Settings(), "2", False) == 2
    assert "I2C" in capsys.readouterr().out
    gpio.assert_called_once()
    assert audio.call_count == 2


def test_simulation_cli_isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    cmd = [
        sys.executable,
        str(Path(__file__).resolve().parents[1] / "Code/advanced_emo.py"),
        "--simulate",
    ]
    output = subprocess.check_output([*cmd, "--diagnostic"], text=True, timeout=5)
    assert "SIMULATION" in output and "PCA9685" in output
    commands = "".join(
        axis + "\nactiver\ncentre\n-\nmin\n+\n+\nmax\nsauver\n"
        for axis in ["droit", "gauche", "base"]
    )
    subprocess.run([*cmd, "--calibrate"], input=commands, text=True, timeout=5, check=True)
    assert Settings.load(settings_path(True)).calibrated
    assert not settings_path(False).exists()
