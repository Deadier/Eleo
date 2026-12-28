import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from advanced_emo import AdvancedEmoRobot
from audio_manager import Audio
from voice_manager import VOICE_COMMANDS, VoiceManager


@pytest.mark.parametrize("phrase,action", VOICE_COMMANDS.items())
def test_every_phrase(phrase, action):
    bot = AdvancedEmoRobot(simulate=True)
    try:
        bot.start()
        if action == "stop":
            bot.post("jeu")
            bot.step()
        bot.post(phrase.upper() + " !")
        bot.step()
        if action == "stop":
            assert bot.mode == "normal" and bot.display.emotion == "neutral"
        elif action == "greeting":
            assert "Bonjour" in bot.audio.last_text and bot.display.emotion == "happy"
        elif action.startswith("brightness"):
            assert bot.board.brightness == (90 if action == "brightness_up" else 70)
        elif action.startswith("volume"):
            assert bot.audio.volume == (90 if action == "volume_up" else 70)
        elif action in ("mute", "unmute"):
            assert bot.audio.muted == (action == "mute")
        elif action in bot.games.modes:
            assert bot.mode == action
        else:
            assert bot.display.emotion == action
    finally:
        bot.shutdown()


def test_no_microphone_does_not_prevent_touch(monkeypatch):
    sr = SimpleNamespace(Recognizer=Mock(), Microphone=Mock(side_effect=OSError("micro")))
    monkeypatch.setitem(sys.modules, "speech_recognition", sr)
    bot = AdvancedEmoRobot(simulate=True)
    bot.voice = VoiceManager(bot.post)
    try:
        bot.start()
        assert bot.voice.thread.is_alive()
        bot.post("touche")
        bot.step()
        assert bot.display.emotion == "happy"
    finally:
        bot.shutdown()
    assert not bot.voice.thread.is_alive()


def test_retry_network():
    class Offline(Exception):
        pass

    sr = SimpleNamespace(
        RequestError=Offline, WaitTimeoutError=TimeoutError, UnknownValueError=ValueError
    )
    recognizer = Mock()
    recognizer.recognize_google.side_effect = [Offline(), "bonjour"]
    post = Mock()
    voice = VoiceManager(post)
    voice.stopped.wait = Mock()
    post.side_effect = lambda text: voice.stopped.set()
    voice._listen(sr, recognizer, Mock())
    post.assert_called_once_with("bonjour")
    assert recognizer.recognize_google.call_args.kwargs["endpoint"].startswith("https://")
    voice.stopped.wait.assert_called_once()


def test_dance_detects_sound_locally():
    post = Mock()
    voice = VoiceManager(post)
    post.side_effect = lambda *args: voice.stopped.set()
    voice.dancing.set()
    source = Mock()
    source.stream.read.return_value = b"\x00\x40" * 100
    recognizer = Mock(energy_threshold=100)
    voice._listen(Mock(), recognizer, source)
    post.assert_called_once_with("clap", pytest.approx(16384 / 20000))
    recognizer.recognize_google.assert_not_called()


def test_audio_degrades_without_program(monkeypatch):
    play = Mock(side_effect=FileNotFoundError())
    monkeypatch.setattr("subprocess.Popen", play)
    audio = Audio(simulate=False)
    audio.say("Bonjour")
    audio.sound("happy")
    audio.sound("sad")
    audio.sound("absent")
    assert play.call_count == 3
    assert not audio.busy()


def test_simulation_never_opens_microphone():
    bot = AdvancedEmoRobot(simulate=True, voice=True)
    assert bot.voice is None
    bot.shutdown()


def test_no_echo_after_playback():
    voice = VoiceManager(Mock())
    recognizer = Mock()

    def listen(*args, **kwargs):
        voice.update_state(True, False)
        voice.update_state(False, False)
        return b"echo"

    voice.stopped.is_set = Mock(side_effect=[False, False, True])
    recognizer.listen.side_effect = listen
    voice._listen(Mock(), recognizer, Mock())
    recognizer.recognize_google.assert_not_called()


def test_stop_reaps_hung_audio(monkeypatch):
    from subprocess import TimeoutExpired

    process = Mock()
    process.poll.return_value = None
    process.wait.side_effect = [TimeoutExpired("play", 0.25), 0]
    monkeypatch.setattr("subprocess.Popen", Mock(return_value=process))
    audio = Audio(simulate=False)
    audio.sound("happy")
    audio.stop()
    process.terminate.assert_called_once()
    process.kill.assert_called_once()
    assert process.wait.call_count == 2 and audio.process is None


def test_audio_effects_and_repeat_guard(monkeypatch):
    import shutil
    import subprocess

    audio = Audio(simulate=False)
    play = Mock()
    monkeypatch.setattr(audio, "_play", play)
    for label in ("happy", "angry", "blink", "sleep", "sad", "excited", "dizzy"):
        play.reset_mock()
        audio.sound(label)
        audio.sound(label)
        play.assert_called_once()
        args = play.call_args.args[0]
        if shutil.which("sox"):
            # PCM mono explicite pour les Python sans WAV extensible.
            pcm = subprocess.check_output(
                ["sox", args[4], "-t", "s16", "-c", "1", "-r", "24000", "-", *args[5:]], timeout=5
            )
            assert 0.4 < len(pcm) / (2 * 24000) <= 1.11
            assert any(pcm)


def test_silent_without_persistence(monkeypatch):
    play = Mock()
    monkeypatch.setattr("subprocess.Popen", play)
    audio = Audio(simulate=False)
    audio.muted = True
    audio.say("Bonjour")
    audio.sound("sad")
    play.assert_not_called()
