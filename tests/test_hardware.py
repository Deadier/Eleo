import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import config as cfg
import pytest
from advanced_emo import AdvancedEmoRobot
from hardware import Motion, Sensors, SimulatedBoard


def test_sensor_edges_and_debounce():
    board = SimulatedBoard()
    board.read = Mock(side_effect=[(0, 0), (1, 0), (1, 1), (0, 1), (1, 1), (0, 0), (1, 0)])
    sensors = Sensors(board)
    commands = []
    for now in [0, 0.02, 0.04, 0.06, 0.1, 0.3]:
        sensors.poll(now, commands.append)
    assert commands == ["touche", "vibration", "touche"]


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
    motion.start("neutral", 0.2)
    motion.tick(0.2)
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
    bot = AdvancedEmoRobot(lcd=model)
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
        AdvancedEmoRobot()
    spi.close.assert_called_once()
    gpio.cleanup.assert_called_once()
    gpio.PWM.return_value.stop.assert_called_once()
