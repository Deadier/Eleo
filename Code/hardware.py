"""Accès aux périphériques, exclusivement depuis la boucle principale."""

import logging
from contextlib import ExitStack
from math import sin, tau

import config as cfg

logger = logging.getLogger(__name__)


class SimulatedBoard:
    def __init__(self):
        self.image = None
        self.angles = None
        self.closed = False

    def read(self):
        return False, False

    def show(self, image):
        self.image = image

    def backlight(self, value):
        self.brightness = value

    def move(self, angles):
        self.angles = angles

    def close(self):
        self.closed = True


class RaspberryBoard:
    def __init__(self, model):
        import RPi.GPIO as gpio
        import spidev
        from adafruit_servokit import ServoKit
        from lib import LCD_2inch, LCD_2inch4

        self.gpio = gpio
        self.servos = []
        driver = {"2": LCD_2inch.LCD_2inch, "2.4": LCD_2inch4.LCD_2inch4}[model]
        with ExitStack() as resources:
            gpio.setmode(gpio.BCM)
            resources.callback(gpio.cleanup)
            for pin in (cfg.TOUCH_PIN, cfg.VIBRATION_PIN):
                gpio.setup(pin, gpio.IN)
            spi = spidev.SpiDev(cfg.SPI_BUS, cfg.SPI_DEVICE)
            try:
                self.lcd = driver(spi=spi, rst=cfg.RST, dc=cfg.DC, bl=cfg.BL)
                self.lcd.Init()
            except Exception:
                spi.close()
                raise
            resources.callback(self.lcd.module_exit)
            self.kit = ServoKit(channels=cfg.SERVO_CHANNELS)
            for channel in (
                cfg.SERVO_RIGHT_CHANNEL,
                cfg.SERVO_LEFT_CHANNEL,
                cfg.SERVO_BASE_CHANNEL,
            ):
                servo = self.kit.servo[channel]
                self.servos.append(servo)
                resources.callback(setattr, servo, "angle", None)
            self.resources = resources.pop_all()

    def read(self):
        return self.gpio.input(cfg.TOUCH_PIN), self.gpio.input(cfg.VIBRATION_PIN)

    def show(self, image):
        self.lcd.ShowImage(image)

    def backlight(self, value):
        self.lcd.bl_DutyCycle(value)

    def move(self, angles):
        for servo, angle in zip(self.servos, angles):
            servo.angle = angle

    def close(self):
        self.resources.close()


class Sensors:
    """Un événement par front montant, même si le contact est maintenu."""

    def __init__(self, board):
        self.board = board
        self.previous = board.read()
        self.next_allowed = [0.0, 0.0]
        self.touch_since = None

    def poll(self, now, post, in_game=False):
        current = self.board.read()
        for i, command in enumerate(("touche", "vibration")):
            if current[i] and not self.previous[i] and now >= self.next_allowed[i]:
                post(command)
                self.next_allowed[i] = now + 0.2
        if not current[0] or not in_game:
            self.touch_since = None
        elif not self.previous[0]:
            self.touch_since = now
        elif self.touch_since is not None and now - self.touch_since >= 1.5:
            post("stop")
            self.touch_since = None
        self.previous = current


class Motion:
    """Trajectoires interruptibles, calculées sur l'horloge de la boucle."""

    def __init__(self, board):
        self.board = board
        self.previous = None
        self.start("neutral", 0)

    def start(self, name, now, intensity=1.0):
        self.name = name
        self.start_time = now
        self.intensity = intensity

    def tick(self, now):
        elapsed = now - self.start_time
        pos = cfg.SERVO_POSITIONS
        axes = ("RIGHT", "LEFT", "BASE")
        right, left, base = [pos[f"{axis}_MID"] for axis in axes]
        if self.name in {"happy", "excited", "dance"}:
            duration = 0.4 if self.name == "dance" else 2.4
            if elapsed < duration:
                cycles = 1 if self.name == "dance" else 5
                wave = 30 * self.intensity * sin(tau * elapsed * cycles / duration)
                right += wave
                left -= wave
                base -= wave
        elif self.name == "angry" and elapsed < 1:
            base += 18 * sin(tau * 4 * elapsed)
        elif self.name == "sad" and elapsed < 2:
            amount = sin(tau * elapsed / 4)
            right -= 55 * amount
            left += 55 * amount
            base -= 15 * amount
        angles = tuple(
            max(pos[f"{axis}_MIN"], min(pos[f"{axis}_MAX"], round(value)))
            for axis, value in zip(axes, (right, left, base))
        )
        if angles != self.previous:
            self.board.move(angles)
            self.previous = angles
            logger.debug("Servos %s", angles)
