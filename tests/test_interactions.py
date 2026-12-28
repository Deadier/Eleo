from unittest.mock import Mock

import pytest
from advanced_emo import AdvancedEmoRobot
from voice_manager import VoiceManager


@pytest.fixture
def bot():
    robot = AdvancedEmoRobot(simulate=True, clock=lambda: 0)
    robot.start()
    yield robot
    robot.shutdown()


def tick(bot, now, touch=False, vibration=False):
    bot.clock = lambda: now
    bot.board.read = lambda: (touch, vibration)
    bot.step()


def test_hold_never_scores(bot):
    bot.post("tir")
    tick(bot, 0)
    tick(bot, 2.1, True)
    assert bot.games.phase == "target" and bot.games.score == 0
    tick(bot, 3.7, True)
    assert bot.mode == "normal"


def test_simultaneous(bot):
    tick(bot, 1, True, True)
    tick(bot, 1.1)
    assert bot.display.emotion == "happy"


def test_late_voice_after_stop(bot):
    recognizer = Mock()
    bot.voice = VoiceManager(bot.post)

    def delayed(*args, **kwargs):
        bot.post("arrêt")
        bot.step()
        return "danse"

    recognizer.recognize_google.side_effect = delayed
    bot.voice.stopped.is_set = Mock(side_effect=[False, False, False, True])
    bot.voice._listen(Mock(), recognizer, Mock())
    bot.step()
    assert bot.mode == "normal"


def test_sleep_and_wake(bot):
    tick(bot, 301)
    assert bot.display.emotion == "sleep"
    tick(bot, 302, True)
    assert bot.display.emotion == "blink"
    tick(bot, 303)
    assert bot.display.emotion == "happy"


def test_short_release_after_deadline_counts_press_time(bot):
    bot.post("tir")
    tick(bot, 0)
    tick(bot, 2.1)
    tick(bot, 5, True)
    assert bot.games.score == 0
    tick(bot, 5.25)
    assert bot.games.score == 1


def test_repeated_touches(bot):
    tick(bot, 1, True)
    assert bot.display.emotion == "happy"
    tick(bot, 1.1)
    tick(bot, 1.5, True)
    assert bot.display.emotion == "excited"
    tick(bot, 2)
    tick(bot, 5, True)
    assert bot.display.emotion == "happy"


def test_demo_is_interruptible(bot):
    bot.demo = True
    for i in range(130):
        tick(bot, i / 10)
    assert bot.display.emotion == "happy"
    bot.post("arrêt")
    tick(bot, 14)
    assert not bot.demo and bot.display.emotion == "neutral"


def test_cached_frame(bot):
    from display_manager import load_frame

    load_frame.cache_clear()
    for t in (0, 1):
        bot.post("triste")
        tick(bot, t)
    assert load_frame.cache_info().hits == 1


def test_reconnect_after_microphone_returns(monkeypatch):
    import sys
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    manager = VoiceManager(Mock())
    source = MagicMock()
    sr = SimpleNamespace(
        Recognizer=Mock(), Microphone=Mock(side_effect=[OSError("absent"), source])
    )
    monkeypatch.setitem(sys.modules, "speech_recognition", sr)
    manager.stopped.wait = Mock()
    manager._listen = Mock(side_effect=lambda *args: manager.stopped.set())
    manager._run()
    assert sr.Microphone.call_count == 2
    manager.stopped.wait.assert_called_once_with(1)
    manager._listen.assert_called_once()
