import config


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
