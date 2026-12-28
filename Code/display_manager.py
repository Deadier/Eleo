"""Rendu plein écran partagé par le LCD et le simulateur."""

import logging
from functools import lru_cache
from pathlib import Path

import config as cfg
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)


@lru_cache(maxsize=96)
def load_frame(path):
    with Image.open(path) as source:
        image = source.convert("RGB")
        return image if image.size == cfg.DISPLAY_SIZE else image.resize(cfg.DISPLAY_SIZE)


class DisplayManager:
    def __init__(self, board, brightness=80):
        self.board = board
        self.base = Path(__file__).resolve().parent / cfg.EMOTIONS_DIR
        self.emotion = None
        self.index = 0
        self.brightness = brightness
        self.board.backlight(self.brightness)
        try:
            self.font = ImageFont.truetype("DejaVuSans.ttf", 20)
        except OSError:
            self.font = ImageFont.load_default()

    def set_brightness(self, value):
        value = max(10, min(100, value))
        self.board.backlight(value)
        self.brightness = value

    def animate(self, emotion, now):
        self.emotion = emotion
        self.index = 0
        self.next_frame = now

    def tick(self, now):
        if not self.emotion or now < self.next_frame:
            return
        path = self.base / self.emotion / f"frame{self.index}.png"
        try:
            image = load_frame(path)
        except OSError:
            logger.exception("Image illisible %s", path)
            self.emotion = None
            return
        self.board.show(image)
        self.index += 1
        self.next_frame = now + cfg.FRAME_DELAY
        if self.index == cfg.FRAME_COUNT[self.emotion]:
            self.emotion = None

    def message(self, *lines):
        logger.info("Écran · %s", " / ".join(lines))
        self.emotion = None
        image = Image.new("RGB", cfg.DISPLAY_SIZE, "#0b172a")
        draw = ImageDraw.Draw(image)
        for i, line in enumerate(lines):
            y = 120 + (i - (len(lines) - 1) / 2) * 34
            draw.text(
                (160, y), line, font=self.font, anchor="mm", fill="#80f2d3" if i == 0 else "white"
            )
        self.board.show(image)

    def target(self, x, y, radius):
        logger.info("Cible à %s", "gauche" if x < 160 else "droite")
        self.emotion = None
        image = Image.new("RGB", cfg.DISPLAY_SIZE, "#0b172a")
        draw = ImageDraw.Draw(image)
        for size, color in [(radius, "red"), (radius * 2 // 3, "white"), (radius // 3, "red")]:
            draw.ellipse((x - size, y - size, x + size, y + size), fill=color)
        self.board.show(image)
