"""Une seule sortie audio, interrompue au changement d'interaction."""

import logging
import subprocess
import time
from pathlib import Path

from config import SOUNDS_DIR

logger = logging.getLogger(__name__)


class Audio:
    def __init__(self, simulate):
        self.simulate = simulate
        self.volume = 80
        self.muted = False
        self.last_sound = None
        self.repeat_at = 0
        self.last_text = ""
        self.process = None
        self.quiet_until = 0
        self.sounds = Path(__file__).resolve().parent / SOUNDS_DIR

    def stop(self):
        if self.process is None:
            return
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.process = None
        self.quiet_until = time.monotonic() + 0.2

    def busy(self):
        if self.process is not None:
            if self.process.poll() is None:
                return True
            if self.process.returncode:
                logger.warning("Erreur de lecture audio (%s)", self.process.returncode)
            self.stop()
        return time.monotonic() < self.quiet_until

    def _play(self, args, text=None):
        self.stop()
        if self.simulate or self.muted or not self.volume:
            return
        try:
            self.process = subprocess.Popen(
                args, stdin=subprocess.PIPE if text else subprocess.DEVNULL
            )
            if text:
                with self.process.stdin as pipe:
                    pipe.write(text[:300].encode("utf-8"))
        except OSError as exc:
            logger.warning("Audio indisponible (%s) %s", args[0], exc)
            self.stop()

    def say(self, text):
        self.last_text = text
        if self.simulate:
            logger.info("Eleo dit « %s »", text)
        self._play(["espeak-ng", "-v", "fr", "-a", str(self.volume), "--stdin"], text)

    def sound(self, emotion):
        now = time.monotonic()
        if emotion == self.last_sound and now < self.repeat_at:
            return
        self.last_sound = emotion
        self.repeat_at = now + 3
        path = self.sounds / f"{emotion}.wav"
        if path.is_file():
            args = ["play", "-q", "-v", str(self.volume / 100), str(path)]
            if emotion in ("blink", "angry", "happy"):
                offset = {"blink": "0", "happy": "0.30", "angry": "0.45"}[emotion]
                args.extend(["trim", offset, "1.1", "fade", "t", "0.01", "1.1", "0.12"])
            self._play(args)
        else:
            self.stop()
