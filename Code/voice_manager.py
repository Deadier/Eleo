"""La reconnaissance en ligne est facultative. Le micro ne pilote aucun périphérique."""

import logging
import time
from array import array
from threading import Event, Lock, Thread

logger = logging.getLogger(__name__)


VOICE_COMMANDS = {
    "salut": "greeting",
    "bonjour": "greeting",
    "hello": "greeting",
    "triste": "sad",
    "colère": "angry",
    "en colère": "angry",
    "excité": "excited",
    "content": "happy",
    "heureux": "happy",
    "neutre": "neutral",
    "cligne": "blink",
    "jeu": "menu",
    "gauche droite": "left_right",
    "tir": "shooting",
    "danse": "dance",
    "perroquet": "parrot",
    "marionnette": "puppet",
    "arrêt": "stop",
    "stop": "stop",
    "silence": "mute",
    "son": "unmute",
    "volume plus": "volume_up",
    "volume moins": "volume_down",
    "luminosité plus": "brightness_up",
    "luminosité moins": "brightness_down",
}


def normalize(text):
    return " ".join(text.lower().strip(" .!?,\n").replace("-", " ").split())


class VoiceManager:
    def __init__(self, post):
        self.post = post
        self.stopped = Event()
        self.muted = Event()
        self.dancing = Event()
        self.playback_id = 0
        self.lock = Lock()
        self.epoch = 0
        self.thread = Thread(target=self._run, name="microphone", daemon=True)

    def start(self):
        self.thread.start()

    def update_state(self, playing, dancing):
        # Si la lecture a commencé et fini pendant listen(), rejeter aussi cette capture.
        if playing and not self.muted.is_set():
            self.playback_id += 1
        if playing:
            self.muted.set()
        else:
            self.muted.clear()
        if dancing:
            self.dancing.set()
        else:
            self.dancing.clear()

    def cancel_pending(self):
        with self.lock:
            self.epoch += 1

    def close(self):
        self.stopped.set()
        if self.thread.is_alive():
            self.thread.join(timeout=5)

    def _run(self):
        try:
            import speech_recognition as sr
        except ImportError as exc:
            logger.warning("Reconnaissance non installée (%s)", exc)
            return
        delay = 1
        while not self.stopped.is_set():
            try:
                recognizer = sr.Recognizer()
                recognizer.operation_timeout = 3
                with sr.Microphone() as source:
                    if source.stream is None:
                        raise OSError("ouverture du flux audio impossible")
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    delay = 1
                    self._listen(sr, recognizer, source)
            except (ImportError, AttributeError) as exc:
                logger.warning("Dépendance du microphone indisponible (%s)", exc)
                return
            except (OSError, RuntimeError, ValueError, AssertionError) as exc:
                logger.warning("Microphone indisponible (%s), nouvel essai dans %s s", exc, delay)
                self.stopped.wait(delay)
                delay = min(30, delay * 2)

    def _listen(self, sr, recognizer, source):
        last_beat = 0.0
        while not self.stopped.is_set():
            if self.muted.is_set() or self.dancing.is_set():
                # Lire aussi pendant la restitution pour ne pas accumuler d'écho.
                chunk = source.stream.read(source.CHUNK)
                if self.muted.is_set() or not self.dancing.is_set():
                    continue
                peak = max(map(abs, array("h", chunk)), default=0)
                now = time.monotonic()
                if peak > max(3500, recognizer.energy_threshold * 4) and now - last_beat > 0.25:
                    self.post("clap", min(1.0, peak / 20000))
                    last_beat = now
                continue
            try:
                epoch = self.epoch
                playback_id = self.playback_id
                audio = recognizer.listen(source, timeout=0.5, phrase_time_limit=3)
                if (
                    self.stopped.is_set()
                    or self.muted.is_set()
                    or self.dancing.is_set()
                    or epoch != self.epoch
                    or playback_id != self.playback_id
                ):
                    continue
                text = recognizer.recognize_google(
                    audio,
                    language="fr-FR",
                    endpoint="https://www.google.com/speech-api/v2/recognize",
                )
                with self.lock:
                    if (
                        not self.stopped.is_set()
                        and epoch == self.epoch
                        and playback_id == self.playback_id
                    ):
                        self.post(text)
            except (sr.WaitTimeoutError, sr.UnknownValueError):
                continue
            except (sr.RequestError, TimeoutError) as exc:
                logger.warning("Reconnaissance indisponible (%s)", exc)
                self.stopped.wait(1)
