from pathlib import Path

import config
import pytest
from PIL import Image


@pytest.mark.parametrize("emotion,count", config.FRAME_COUNT.items())
def test_emotion_frame_counts(emotion, count):
    directory = Path(__file__).resolve().parents[1] / "Code" / "emotions" / emotion
    assert {p.name for p in directory.glob("*.png")} == {f"frame{i}.png" for i in range(count)}
    for path in directory.glob("*.png"):
        with Image.open(path) as image:
            image.load()
            assert image.size == (320, 240)
            assert image.mode == "RGB"


def test_complete_playback():
    from display_manager import DisplayManager
    from hardware import SimulatedBoard

    board = SimulatedBoard()
    display = DisplayManager(board)
    for name, count in config.FRAME_COUNT.items():
        display.animate(name, 0)
        for i in range(count):
            previous = board.image
            display.tick(i * 0.1)
            assert board.image is not previous
            assert board.image.size == config.DISPLAY_SIZE
        assert display.emotion is None
