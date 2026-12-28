import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["eleo.py", "advanced_emo.py", "final.py"])
def test_console_simulation_from_other_directory(tmp_path, name):
    result = subprocess.run(
        [sys.executable, ROOT / "Code" / name, "--simulate"],
        cwd=tmp_path,
        env={**os.environ, "HOME": str(tmp_path)},
        text=True,
        input="touche\njeu\nmarionnette\ntriste\narrêt\nquitter\n",
        capture_output=True,
        timeout=5,
        check=True,
    )
    for response in (
        "Expression happy",
        "Mode menu",
        "Mode puppet",
        "Expression sad",
        "Expression neutral",
    ):
        assert response in result.stderr
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="écran X11 requis")
def test_window_keyboard_and_target():
    pytest.importorskip("tkinter")
    from advanced_emo import AdvancedEmoRobot
    from simulator import Window

    bot = AdvancedEmoRobot(simulate=True, clock=lambda: 0)
    bot.start()
    window = Window(bot)
    try:
        bot.step()
        window.update()
        assert (window.screen.winfo_width(), window.screen.winfo_height()) == (320, 240)
        window.entry.focus_force()
        window.update()
        window.entry.insert(0, "tir")
        window.entry.event_generate("<Return>")
        bot.step()
        assert bot.mode == "shooting"
        bot.clock = lambda: 2.1
        bot.step()
        window.update()
        x, y, _ = bot.games.target
        assert window.frame.get(x, y) == (204, 0, 0)  # centre rouge à 80 %
        assert window.frame.get(0, 0) != window.frame.get(x, y)
        window.screen.event_generate("<Button-1>", x=x, y=y)
        bot.step()
        assert bot.games.score == 1
        window.root.event_generate("<Escape>")
        assert not bot.running
    finally:
        bot.shutdown()
        window.close()


def test_install_preview(tmp_path):
    script = ROOT / "install_advanced.sh"
    default = subprocess.check_output([script, "--dry-run"], cwd=tmp_path, text=True)
    assert "systemctl" not in default and "--voice" not in default
    for unexpected in ("ufw", "apt upgrade", ".asoundrc", "/home/pi/"):
        assert unexpected not in default
    assert (
        subprocess.run(
            [script, "--dry-run", "--lcd", "3"], check=False, capture_output=True
        ).returncode
        == 2
    )

    preview = subprocess.check_output(
        [script, "--dry-run", "--service", "--voice", "--lcd", "2.4"], cwd=tmp_path, text=True
    )
    assert "systemctl enable emo-robot.service" in preview
    assert f"WorkingDirectory={ROOT}" in preview
    assert f'"{ROOT}/Code/eleo.py" --lcd 2.4 --voice' in preview
    if shutil.which("systemd-analyze"):
        # Vérifier le fichier sans installer de service ni créer le venv du Pi.
        unit = "[Unit]" + preview.split("[Unit]")[1].split("sudo systemctl")[0]
        path = tmp_path / "emo-robot.service"
        path.write_text(unit.replace(str(ROOT / ".venv-pi/bin/python"), sys.executable))
        subprocess.run(["systemd-analyze", "verify", path], check=True)
