"""Jeux pilotés par événements. Aucune attente bloquante entre les manches."""

import random

import config as cfg


class InteractiveGames:
    modes = frozenset({"menu", "left_right", "dance", "shooting", "parrot", "puppet"})

    def __init__(self, robot):
        self.robot = robot
        self.display = robot.display
        self.audio = robot.audio
        self.reset()

    def reset(self):
        self.mode = "normal"
        self.phase = None
        self.deadline = None
        self.score = 0
        self.round = 0

    def start(self, mode, now):
        self.reset()
        self.mode = mode
        if mode == "menu":
            self.display.message(
                "Choisis un jeu", "Gauche droite", "Danse / Tir", "Perroquet / Marionnette"
            )
            self.audio.say("Gauche droite, danse, tir, perroquet ou marionnette ?")
        elif mode == "left_right":
            self.audio.say("Mémorise le côté, puis réponds gauche ou droite.")
            self._next_round(now)
        elif mode == "shooting":
            self.audio.say("Touche la cible dès son apparition.")
            self._wait_for_target(now)
        elif mode == "dance":
            self.display.message("Danse", "Applaudis ou tapote", "30 secondes")
            self.audio.say("Donne-moi le rythme !")
            self.deadline = now + 30
        elif mode == "parrot":
            self.display.message("Perroquet", "Je répète tes phrases")
            self.audio.say("Je répète tes phrases.")
        elif mode == "puppet":
            self.display.message("Marionnette", "Dis une émotion")
            self.audio.say("Dis une émotion.")

    def _next_round(self, now):
        self.round += 1
        self.side = random.choice(("gauche", "droite"))
        self.display.target(75 if self.side == "gauche" else 245, 120, 25)
        self.phase = "memorize"
        self.deadline = now + 1.5

    def _wait_for_target(self, now):
        self.round += 1
        self.phase = "waiting"
        self.deadline = now + random.uniform(0.8, 2.0)
        self.display.message(f"Cible {self.round}/10", "Attends le signal")

    def _result(self, correct, now):
        self.score += int(correct)
        self.phase = "feedback"
        self.deadline = now + 1
        self.display.message("Bravo !" if correct else "Raté !", f"Score {self.score}/{self.round}")
        self.robot.motion.start("dance" if correct else "neutral", now)

    def handle(self, command, text, data, now):
        if self.mode == "parrot":
            self.audio.say(text)
            self.robot.react("happy", now, sound=False)
        elif self.mode == "puppet" and command in cfg.FRAME_COUNT:
            self.robot.react(command, now)
        elif self.mode == "left_right" and self.phase == "answer":
            if command in ("gauche", "droite"):
                self._result(command == self.side, now)
        elif self.mode == "dance" and command in ("clap", "vibration", "touche"):
            intensity = data if command == "clap" and data is not None else 0.8
            self.robot.motion.start("dance", now, intensity)
            self.display.animate("excited" if intensity > 0.7 else "happy", now)
        elif self.mode == "shooting" and command == "touche":
            if self.phase == "waiting":
                self._result(False, now)
            elif self.phase == "target":
                x, y, radius = self.target
                # Le TTP223 donne uniquement le moment du toucher. La souris donne aussi le point.
                hit = data is None or (data[0] - x) ** 2 + (data[1] - y) ** 2 <= radius**2
                self._result(hit, now)

    def tick(self, now):
        if self.deadline is None or now < self.deadline:
            return
        if self.mode == "dance":
            self.robot.finish_game("Danse terminée", now)
        elif self.phase == "memorize":
            self.display.message(f"Manche {self.round}/5", "Gauche ou droite ?")
            self.phase = "answer"
            self.deadline = now + 10
        elif self.phase == "waiting":
            self.target = (random.randint(30, 290), random.randint(30, 210), 25)
            self.display.target(*self.target)
            self.phase = "target"
            self.deadline = now + 3
        elif self.phase in ("answer", "target"):
            self._result(False, now)
        elif self.phase == "feedback":
            rounds = 5 if self.mode == "left_right" else 10
            if self.round == rounds:
                self.robot.finish_game(f"Score final {self.score}/{rounds}", now)
            elif self.mode == "left_right":
                self._next_round(now)
            else:
                self._wait_for_target(now)
