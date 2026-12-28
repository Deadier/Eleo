"""Accès aux périphériques, exclusivement depuis la boucle principale."""

import logging
from contextlib import ExitStack, contextmanager
from math import sin, tau

import config as cfg
from settings import Settings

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


@contextmanager
def open_lcd(model):
    import spidev
    from lib import LCD_2inch, LCD_2inch4

    driver = {"2": LCD_2inch.LCD_2inch, "2.4": LCD_2inch4.LCD_2inch4}[model]
    spi = spidev.SpiDev(cfg.SPI_BUS, cfg.SPI_DEVICE)
    lcd = None
    try:
        lcd = driver(spi=spi, rst=cfg.RST, dc=cfg.DC, bl=cfg.BL)
        lcd.Init()
        yield lcd
    finally:
        if lcd is not None and hasattr(lcd, "_pwm"):
            lcd.module_exit()
        else:
            spi.close()


class RaspberryBoard:
    def __init__(self, model, calibrated=False):
        import RPi.GPIO as gpio

        self.gpio = gpio
        self.servos = []
        with ExitStack() as resources:
            gpio.setmode(gpio.BCM)
            resources.callback(gpio.cleanup)
            for pin in (cfg.TOUCH_PIN, cfg.VIBRATION_PIN):
                gpio.setup(pin, gpio.IN)
            self.lcd = resources.enter_context(open_lcd(model))
            if calibrated:
                from adafruit_servokit import ServoKit

                self.kit = ServoKit(channels=cfg.SERVO_CHANNELS)
                for channel in cfg.CHANNELS.values():
                    servo = self.kit.servo[channel]
                    self.servos.append(servo)
                    resources.callback(setattr, servo, "angle", None)
            else:
                logger.warning("Mouvements désactivés. Calibrer les trois axes avec --calibrate.")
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
    """Front actif au repos, appui court validé au relâchement pendant un jeu."""

    def __init__(self, board, active_low=False):
        self.board = board
        self.active_low = active_low
        self.previous = self.read()
        self.next_touch = self.next_vibration = 0.0
        self.touch_since = None

    def read(self):
        touch, vibration = self.board.read()
        return bool(touch), bool(vibration) != self.active_low

    def poll(self, now, post, in_game=False):
        touch, vibration = self.read()
        if not in_game:
            self.touch_since = None
        if touch and not self.previous[0] and now >= self.next_touch:
            self.next_touch = now + 0.2
            if in_game:
                self.touch_since = now
            else:
                post("touche")

        if self.touch_since is not None:
            if now - self.touch_since >= 1.5:
                self.touch_since = None
                post("stop")
            elif not touch:
                self.touch_since = None
                post("touche")

        if vibration and not self.previous[1] and now >= self.next_vibration:
            if not touch and not self.previous[0]:
                post("vibration")
            self.next_vibration = now + 0.2
        self.previous = touch, vibration


class Motion:
    """Trajectoires interpolées depuis la dernière consigne, bornées par axe."""

    def __init__(self, board, settings=None):
        self.board = board
        self.settings = settings or Settings()
        self.bounds = [self.settings.axes.get(k, [0, 90, 180]) for k in cfg.CHANNELS]
        self.center = tuple(mid for _, mid, _ in self.bounds)
        self.previous = None
        self.start("neutral", 0)

    def start(self, name, now, intensity=1.0):
        self.name = name
        self.start_time = now
        self.origin = self.previous or self.center
        self.intensity = intensity

    def offsets(self, elapsed):
        if self.name in {"happy", "excited", "dance"}:
            duration, cycles = {"happy": (2.4, 4), "excited": (2.0, 5), "dance": (0.5, 1)}[
                self.name
            ]
            phase = min(1, elapsed / duration)
            wave = 30 * self.intensity * sin(tau * cycles * phase) * sin(tau / 2 * phase) ** 0.5
            return wave, -wave, -wave
        if self.name in ("angry", "dizzy"):
            t = min(1, elapsed / 1.5)
            return 0, 0, 18 * sin(tau * (5 if self.name == "angry" else 2) * t) * sin(tau / 2 * t)
        if self.name == "sad":
            amount = sin(tau * min(2, elapsed) / 4) ** 2
            return -55 * amount, 55 * amount, -15 * amount
        if self.name in ("blink2", "sleep"):
            return 0, 0, (-6 if self.name == "sleep" else 6) * self.intensity
        return 0, 0, 0

    def tick(self, now):
        elapsed = max(0, now - self.start_time) * self.settings.speed
        t = min(1, elapsed / 0.25)
        blend = t * t * (3 - 2 * t)
        angles = []
        for origin, (low, mid, high), delta in zip(self.origin, self.bounds, self.offsets(elapsed)):
            goal = mid + delta * self.settings.amplitude
            angles.append(max(low, min(high, round(origin + blend * (goal - origin)))))
        angles = tuple(angles)
        if angles != self.previous:
            self.board.move(angles)
            self.previous = angles
            logger.debug("Servos %s", angles)
