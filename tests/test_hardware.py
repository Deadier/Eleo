import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import config as cfg
import pytest
from advanced_emo import AdvancedEmoRobot
from hardware import Motion, Sensors, SimulatedBoard
from settings import Settings


def test_sensor_edges_and_debounce():
    board = SimulatedBoard()
    board.read = Mock(side_effect=[(0, 0), (1, 0), (1, 1), (0, 1), (1, 1), (0, 0), (1, 0)])
    sensors = Sensors(board)
    commands = []
    for now in [0, 0.02, 0.04, 0.06, 0.1, 0.3]:
        sensors.poll(now, commands.append)
    assert commands == ["touche", "touche"]


@pytest.mark.parametrize("name", ["sad", "angry", "happy", "excited", "dance"])
def test_servo_movement_interruptible_and_bounded(name):
    board = SimulatedBoard()
    motion = Motion(board)
    motion.start(name, 0)
    positions = set()
    for i in range(20):
        motion.tick(i / 100)
        assert all(0 <= angle <= 180 for angle in board.angles)
        positions.add(board.angles)
    assert len(positions) > 1
    last = board.angles
    motion.start("neutral", 0.2)
    motion.tick(0.2)
    assert board.angles == last
    motion.tick(0.45)
    assert board.angles == (90, 90, 90)


@pytest.fixture
def peripherals(monkeypatch):
    pytest.importorskip("numpy")
    gpio = Mock()
    gpio.input.return_value = 0
    spi = Mock()
    kit = SimpleNamespace(servo=[Mock() for _ in range(16)])
    factory = Mock(return_value=kit)
    for name, module in {
        "RPi": SimpleNamespace(GPIO=gpio),
        "RPi.GPIO": gpio,
        "spidev": SimpleNamespace(SpiDev=Mock(return_value=spi)),
        "adafruit_servokit": SimpleNamespace(ServoKit=factory),
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    from lib import lcdconfig

    monkeypatch.setattr(lcdconfig, "spidev", sys.modules["spidev"])
    return gpio, spi, factory


@pytest.mark.parametrize("model,orientation", [("2", 0x70), ("2.4", 0x78)])
def test_full_frame_and_cleanup(peripherals, model, orientation):
    gpio, spi, factory = peripherals
    bot = AdvancedEmoRobot(
        lcd=model, silent=True, settings=Settings(axes={k: [60, 90, 120] for k in cfg.CHANNELS})
    )
    try:
        spi.writebytes.reset_mock()
        bot.start()
        bot.step()
        calls = spi.writebytes.call_args_list
        assert calls[:2] == [call([0x36]), call([orientation])]
        assert sum(len(c.args[0]) for c in calls[13:]) == 320 * 240 * 2
        bot.post("luminosité plus")
        bot.step()
        gpio.PWM.return_value.ChangeDutyCycle.assert_called_with(90)
        for channel in (cfg.SERVO_RIGHT_CHANNEL, cfg.SERVO_LEFT_CHANNEL, cfg.SERVO_BASE_CHANNEL):
            assert factory.return_value.servo[channel].angle == 90
    finally:
        bot.shutdown()
        bot.shutdown()
    spi.close.assert_called_once()
    gpio.cleanup.assert_called_once()
    gpio.PWM.return_value.stop.assert_called_once()
    for channel in (5, 11, 13):
        assert factory.return_value.servo[channel].angle is None


def test_servo_failure_releases_display(peripherals):
    gpio, spi, factory = peripherals
    factory.side_effect = OSError("I2C")
    with pytest.raises(OSError, match="I2C"):
        AdvancedEmoRobot(settings=Settings(axes={k: [60, 90, 120] for k in cfg.CHANNELS}))
    spi.close.assert_called_once()
    gpio.cleanup.assert_called_once()
    gpio.PWM.return_value.stop.assert_called_once()


def test_uncalibrated_never_opens_kit(peripherals):
    _, _, factory = peripherals
    bot = AdvancedEmoRobot(settings=Settings(axes={"base": [50, 90, 120]}), silent=True)
    try:
        bot.start()
        bot.post("touche")
        bot.step()
    finally:
        bot.shutdown()
    factory.assert_not_called()


def test_calibrated_limits_and_amplitude():
    settings = Settings(
        axes={"droit": [76, 80, 81], "gauche": [90, 91, 92], "base": [39, 60, 90]}, speed=1.5
    )
    board = SimulatedBoard()
    motion = Motion(board, settings)
    motion.start("happy", 0)
    for t in range(100):
        motion.tick(t / 50)
        for angle, bounds in zip(board.angles, settings.axes.values()):
            assert bounds[0] <= angle <= bounds[2]
    settings.amplitude = 0
    motion.start("sad", 2)
    motion.tick(2.6)
    assert board.angles == (80, 91, 60)


def test_vibration_active_low():
    board = SimulatedBoard()
    board.read = Mock(side_effect=[(0, 1), (0, 0), (0, 0), (0, 1), (0, 0)])
    sensors = Sensors(board, True)
    events = []
    for t in (0, 0.1, 0.2, 0.3):
        sensors.poll(t, events.append)
    assert events == ["vibration", "vibration"]
