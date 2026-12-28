"""
Tests unitaires pour le robot Eleo
Tests des principales fonctionnalités sans hardware
"""

from unittest.mock import Mock, patch

import config
import pytest
import utils


class TestConfig:
    """Tests de configuration"""

    def test_servo_channels_valid(self):
        assert config.SERVO_RIGHT_CHANNEL in range(config.SERVO_CHANNELS)
        assert config.SERVO_LEFT_CHANNEL in range(config.SERVO_CHANNELS)
        assert config.SERVO_BASE_CHANNEL in range(config.SERVO_CHANNELS)

    def test_frame_counts_positive(self):
        for emotion, count in config.FRAME_COUNT.items():
            assert count > 0, f"Frame count for {emotion} should be positive"

    def test_gpio_pins_valid(self):
        assert config.TOUCH_PIN > 0
        assert config.VIBRATION_PIN > 0
        assert config.TOUCH_PIN != config.VIBRATION_PIN


class TestUtils:
    """Tests des utilitaires"""

    def test_validate_servo_angle(self):
        assert utils.validate_servo_angle(-10) == 0
        assert utils.validate_servo_angle(90) == 90
        assert utils.validate_servo_angle(200) == 180

    def test_clear_queue(self):
        import multiprocessing
        from queue import Empty

        q = multiprocessing.Queue()
        q.put("test1")
        q.put("test2")

        utils.clear_queue(q)
        with pytest.raises(Empty):
            q.get(timeout=0.1)
        q.close()
        q.join_thread()

    @patch("pathlib.Path.exists")
    def test_validate_file_exists(self, mock_exists):
        mock_exists.return_value = True
        assert utils.validate_file_exists("test.txt") == True

        mock_exists.return_value = False
        assert utils.validate_file_exists("nonexistent.txt") == False


class TestProcessManager:
    """Tests du gestionnaire de processus"""

    def test_process_manager_init(self):
        pm = utils.ProcessManager()
        assert pm.processes == {}
        assert "p1" in pm.protected_names

    def test_add_process(self):
        pm = utils.ProcessManager()
        mock_process = Mock()
        pm.add_process("test", mock_process)
        assert "test" in pm.processes
