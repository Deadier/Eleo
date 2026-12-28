"""Contrôleur Eleo. Le matériel et les jeux avancent sur une horloge commune."""

import argparse
import logging
import random
import signal
import time
from itertools import count
from queue import Empty, PriorityQueue

import config as cfg
from audio_manager import Audio
from display_manager import DisplayManager
from games_manager import InteractiveGames
from hardware import Motion, RaspberryBoard, Sensors, SimulatedBoard
from voice_manager import VOICE_COMMANDS, VoiceManager, normalize

logger = logging.getLogger(__name__)


class AdvancedEmoRobot:
    def __init__(self, *, simulate=False, voice=False, lcd=cfg.LCD_MODEL, clock=time.monotonic):
        self.clock = clock
        self.commands = PriorityQueue()
        self.sequence = count()
        self.cancelled_through = -1
        self.running = False
        self.closed = False
        self.audio = Audio(simulate)
        self.voice = VoiceManager(self.post) if voice and not simulate else None
        self.board = SimulatedBoard() if simulate else RaspberryBoard(lcd)
        try:
            self.sensors = Sensors(self.board)
            self.motion = Motion(self.board)
            self.display = DisplayManager(self.board)
            self.games = InteractiveGames(self)
        except Exception:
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
        self.react("bootup3", now, sound=False)
        if self.voice:
            self.voice.start()

    def post(self, text, data=None):
        key = normalize(text)
        command = VOICE_COMMANDS.get(key, key)
        priority = 0 if command == "stop" else 1
        self.commands.put((priority, next(self.sequence), command, text, data))

    def react(self, emotion, now, sound=True):
        logger.info("Expression %s", emotion)
        self.display.animate(emotion, now)
        self.motion.start(emotion, now)
        if sound:
            self.audio.sound(emotion)
        self.idle_at = now + cfg.IDLE_DELAY

    def finish_game(self, result, now):
        self.games.reset()
        self.motion.start("neutral", now)
        self.display.message(result)
        self.audio.say(result)
        self.idle_at = now + 4

    def _dispatch(self, command, text, data, now):
        if command == "stop":
            self.games.reset()
            self.react("neutral", now)
        elif self.mode == "parrot":
            if command not in ("touche", "vibration"):
                self.games.handle(command, text, data, now)
        elif command in self.games.modes:
            self.motion.start("neutral", now)
            self.games.start(command, now)
            logger.info("Mode %s", self.mode)
        elif command in ("volume_up", "volume_down"):
            change = 10 if command == "volume_up" else -10
            self.audio.volume = min(100, max(0, self.audio.volume + change))
            self.audio.say(f"Volume {self.audio.volume} %")
        elif command in ("brightness_up", "brightness_down"):
            change = 10 if command == "brightness_up" else -10
            self.display.set_brightness(self.display.brightness + change)
            self.audio.say(f"Luminosité {self.display.brightness} %")
        elif self.mode != "normal":
            self.games.handle(command, text, data, now)
        elif command == "greeting":
            self.audio.say("Bonjour ! Je suis Eleo.")
            self.react("happy", now, sound=False)
        elif command == "touche":
            self.react("happy", now)
        elif command == "vibration":
            self.react(random.choice(cfg.EMOTION_TYPES["TRIGGERED"]), now)
        elif command in cfg.FRAME_COUNT:
            self.react(command, now)
        else:
            logger.info("Commande inconnue")

    def step(self):
        if not self.running:
            return
        now = self.clock()
        self.sensors.poll(now, self.post, self.mode != "normal")
        self.games.tick(now)
        while True:
            try:
                _, index, command, text, data = self.commands.get_nowait()
            except Empty:
                break
            if index <= self.cancelled_through:
                continue
            if command == "stop":
                self.cancelled_through = index
            self._dispatch(command, text, data, now)
            break

        if self.mode == "normal" and now >= self.idle_at and not self.display.emotion:
            self.react(random.choice(cfg.EMOTION_TYPES["NORMAL"]), now, sound=False)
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
    args = parser.parse_args()
    if args.window and not args.simulate:
        parser.error("--window nécessite --simulate")
    if args.simulate and args.voice:
        parser.error("Le simulateur est local. Saisissez les commandes vocales au clavier.")
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s"
    )
    try:
        robot = AdvancedEmoRobot(simulate=args.simulate, voice=args.voice, lcd=args.lcd)
    except (ImportError, OSError, RuntimeError, ValueError, NotImplementedError) as exc:
        parser.exit(
            1,
            f"Initialisation impossible ({exc}). Pour essayer sans matériel, utilisez --simulate.\n",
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

            try:
                ui = Window(robot) if args.window else Console(robot)
            except (ImportError, RuntimeError) as exc:
                parser.exit(1, f"Interface de simulation indisponible ({exc}).\n")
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
