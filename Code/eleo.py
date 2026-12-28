"""Contrôleur Eleo. Le matériel et les jeux avancent sur une horloge commune."""

import argparse
import logging
import random
import signal
import time
from contextlib import nullcontext
from itertools import count
from pathlib import Path
from queue import Empty, PriorityQueue

import config as cfg
from audio_manager import Audio
from display_manager import DisplayManager
from games_manager import InteractiveGames
from hardware import Motion, RaspberryBoard, Sensors, SimulatedBoard
from maintenance import calibrate, diagnostic, robot_lock
from settings import Settings, settings_path
from voice_manager import VOICE_COMMANDS, VoiceManager, normalize

logger = logging.getLogger(__name__)


class EleoRobot:
    def __init__(
        self,
        *,
        simulate=False,
        voice=False,
        lcd=cfg.LCD_MODEL,
        clock=time.monotonic,
        settings=None,
        path=None,
        demo=False,
        silent=False,
    ):
        self.settings = settings or Settings()
        self.settings.validate()
        self.path = path
        self.demo = demo
        self.silent = silent
        self.last_touch = self.last_vibration = float("-inf")
        self.sleeping = False
        self.wake_at = None
        self.clock = clock
        self.commands = PriorityQueue()
        self.sequence = count()
        self.cancelled_through = -1
        self.running = False
        self.closed = False
        self.audio = Audio(simulate)
        self.audio.volume = self.settings.volume
        self.audio.muted = silent or self.settings.muted
        self.voice = VoiceManager(self.post_voice) if voice and not simulate else None
        self.board = SimulatedBoard() if simulate else RaspberryBoard(lcd, self.settings.calibrated)
        try:
            self.sensors = Sensors(self.board, self.settings.vibration_active_low and not simulate)
            self.motion = Motion(self.board, self.settings)
            self.display = DisplayManager(self.board, self.settings.brightness)
            self.games = InteractiveGames(self)
        except BaseException:
            self.board.close()
            raise

    @property
    def mode(self):
        return self.games.mode

    def start(self):
        if self.running or self.closed:
            return
        self.running = True
        now = self.clock()
        self.last_activity = now
        self.demo_index = 0
        self.react("bootup3", now, sound=False)
        if self.voice:
            self.voice.start()

    def post_voice(self, text, data=None):
        self.post(text, data, voice_epoch=self.voice.epoch)

    def post(self, text, data=None, *, voice_epoch=None):
        key = normalize(text)
        command = VOICE_COMMANDS.get(key, key)
        priority = 0 if command == "stop" else 1
        self.commands.put((priority, next(self.sequence), command, text, data, voice_epoch))

    def react(self, emotion, now, sound=True):
        logger.info("Expression %s", emotion)
        self.display.animate(emotion, now)
        self.motion.start(emotion, now)
        if sound:
            self.audio.sound(emotion)
        self.idle_at = now + cfg.IDLE_DELAY

    def finish_game(self, result, now):
        self.games.reset()
        self.last_activity = now
        self.motion.start("neutral", now)
        self.display.message(result)
        self.audio.say(result)
        self.idle_at = now + 4

    def _persist(self):
        try:
            self.settings.save(self.path)
        except OSError as exc:
            logger.warning("Réglages non enregistrés (%s)", exc)

    def _dispatch(self, command, text, data, now):
        self.last_activity = now
        self.demo = False
        self.wake_at = None
        sleeping, self.sleeping = self.sleeping, False
        if command == "stop":
            if self.voice:
                self.voice.cancel_pending()
            self.last_touch = self.last_vibration = float("-inf")
            self.games.reset()
            self.react("neutral", now)
        elif sleeping and command == "touche":
            self.react("blink", now, sound=False)
            self.wake_at = now + 0.65
        elif self.mode == "parrot":
            if command not in ("touche", "vibration"):
                self.games.handle(command, text, data, now)
        elif command in self.games.modes:
            self.motion.start("neutral", now)
            self.games.start(command, now)
            logger.info("Mode %s", self.mode)
        elif command in ("mute", "unmute"):
            self.settings.muted = command == "mute"
            self.audio.muted = self.silent or self.settings.muted
            self.audio.stop()
            self._persist()
            self.audio.say("Mode silencieux" if self.audio.muted else "Son activé")
        elif command in ("volume_up", "volume_down"):
            change = 10 if command == "volume_up" else -10
            self.audio.volume = min(100, max(0, self.audio.volume + change))
            self.settings.volume = self.audio.volume
            self._persist()
            self.audio.say(f"Volume {self.audio.volume} %")
        elif command in ("brightness_up", "brightness_down"):
            change = 10 if command == "brightness_up" else -10
            self.display.set_brightness(self.display.brightness + change)
            self.settings.brightness = self.display.brightness
            self._persist()
            self.audio.say(f"Luminosité {self.display.brightness} %")
        elif self.mode != "normal":
            self.games.handle(command, text, data, now)
        elif command == "greeting":
            self.audio.say("Bonjour ! Je suis Eleo.")
            self.react("happy", now, sound=False)
        elif command == "touche":
            self.react("excited" if now - self.last_touch < 2 else "happy", now)
            self.last_touch = now
        elif command == "vibration":
            self.react("angry" if now - self.last_vibration < 2 else "dizzy", now)
            self.last_vibration = now
        elif command in cfg.FRAME_COUNT:
            self.react(command, now)
        else:
            logger.info("Commande inconnue")

    def _idle(self, now):
        if self.demo:
            if not self.display.emotion:
                sequence = (
                    "happy",
                    "blink2",
                    "dizzy",
                    "angry",
                    "sad",
                    "excited",
                    "sleep",
                    "neutral",
                )
                self.react(sequence[self.demo_index], now)
                self.demo_index = (self.demo_index + 1) % len(sequence)
            return
        if self.wake_at is not None and now >= self.wake_at:
            self.wake_at = None
            self.react("happy", now)
        elif now - self.last_activity >= self.settings.sleep_after:
            if not self.sleeping:
                self.sleeping = True
                self.react("sleep", now)
        elif now >= self.idle_at and not self.display.emotion:
            emotion = random.choice(cfg.EMOTION_TYPES["NORMAL"])
            self.react(emotion, now, sound=False)
            if emotion == "blink2":
                self.motion.start(emotion, now, random.choice((-1, 1)))

    def step(self):
        if not self.running:
            return
        now = self.clock()
        holding = self.sensors.touch_since is not None
        self.sensors.poll(now, self.post, self.mode != "normal")
        # La phase au début du contact reste valable jusqu'à sa résolution.
        if self.mode != "shooting" or not holding:
            self.games.tick(now)
        while True:
            try:
                _, index, command, text, data, epoch = self.commands.get_nowait()
            except Empty:
                break
            if index <= self.cancelled_through or (epoch is not None and epoch != self.voice.epoch):
                continue
            if command == "stop":
                self.cancelled_through = index
            self._dispatch(command, text, data, now)
            break

        if self.mode == "normal":
            self._idle(now)
        self.motion.tick(now)
        self.display.tick(now)
        playing = self.audio.busy()
        if self.voice:
            self.voice.update_state(playing, self.mode == "dance")

    def shutdown(self):
        if self.closed:
            return
        self.running = False
        self.closed = True
        if self.voice:
            self.voice.stopped.set()
        try:
            self.audio.stop()
        finally:
            try:
                self.board.close()
            finally:
                if self.voice:
                    self.voice.close()


def main():
    parser = argparse.ArgumentParser(description="Eleo, robot compagnon")
    parser.add_argument("--simulate", action="store_true", help="Simulation locale au clavier")
    parser.add_argument("--window", action="store_true", help="Afficher le simulateur graphique")
    parser.add_argument(
        "--voice", action="store_true", help="Envoyer les phrases du micro à Google"
    )
    parser.add_argument("--lcd", choices=("2", "2.4"), default=cfg.LCD_MODEL)
    parser.add_argument("--verbose", action="store_true", help="Journaliser aussi les angles")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--diagnostic", action="store_true", help="Tester chaque périphérique sans mouvement"
    )
    mode.add_argument(
        "--calibrate", action="store_true", help="Calibrer les servos interactivement"
    )
    mode.add_argument("--demo", action="store_true", help="Présenter les expressions en boucle")
    parser.add_argument(
        "--test-audio", action="store_true", help="Diagnostic local avec capture et lecture"
    )
    parser.add_argument(
        "--silent", action="store_true", help="Couper la sortie audio pendant cette session"
    )
    args = parser.parse_args()
    if args.test_audio and (not args.diagnostic or args.silent):
        parser.error("--test-audio nécessite --diagnostic sans --silent")
    if (args.diagnostic or args.calibrate) and (args.window or args.voice):
        parser.error("Maintenance en console sans reconnaissance vocale")
    if args.window and not args.simulate:
        parser.error("--window nécessite --simulate")
    if args.simulate and args.voice:
        parser.error("Le simulateur est local. Saisissez les commandes vocales au clavier.")
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s"
    )

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    path = settings_path(args.simulate)
    try:
        with nullcontext() if args.simulate else robot_lock():
            if not args.simulate:
                model = Path("/proc/device-tree/model")
                if not model.is_file() or b"Raspberry Pi" not in model.read_bytes():
                    parser.exit(
                        1, "Raspberry Pi non détecté. Utiliser --simulate sur ordinateur.\n"
                    )
            settings = Settings.load(path)
            if not path.exists() and not args.simulate:
                settings.save(path)
            if args.diagnostic:
                if diagnostic(settings, args.lcd, args.simulate, args.test_audio):
                    parser.exit(1)
            elif args.calibrate:
                calibrate(settings, path, args.simulate)
            else:
                run(args, settings, path)
    except KeyboardInterrupt:
        parser.exit(130)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        parser.exit(
            1, f"Eleo indisponible ({exc}). Pour essayer sans matériel, utilisez --simulate.\n"
        )


def run(args, settings, path):
    robot = EleoRobot(
        simulate=args.simulate,
        voice=args.voice,
        lcd=args.lcd,
        settings=settings,
        path=path,
        demo=args.demo,
        silent=args.silent,
    )

    def stop(signum, frame):
        robot.running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    ui = None
    try:
        robot.start()
        if args.simulate:
            from simulator import Console, Window

            ui = Window(robot) if args.window else Console(robot)
        while robot.running:
            start = time.monotonic()
            robot.step()
            if ui:
                ui.update()
            time.sleep(max(0, cfg.SENSOR_POLL_DELAY - (time.monotonic() - start)))
    finally:
        robot.shutdown()
        if ui:
            ui.close()


if __name__ == "__main__":
    main()
