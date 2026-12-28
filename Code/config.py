"""
Configuration du robot Eleo
Centralise tous les paramètres de configuration
"""

# Configuration des broches GPIO
TOUCH_PIN = 17
VIBRATION_PIN = 22

# Configuration de l'écran LCD
RST = 27
DC = 25
BL = 18
SPI_BUS = 0
SPI_DEVICE = 0

# Configuration des servomoteurs
SERVO_CHANNELS = 16
SERVO_RIGHT_CHANNEL = 5
SERVO_LEFT_CHANNEL = 11
SERVO_BASE_CHANNEL = 13

CHANNELS = {
    "droit": SERVO_RIGHT_CHANNEL,
    "gauche": SERVO_LEFT_CHANNEL,
    "base": SERVO_BASE_CHANNEL,
}

# Configuration des émotions
FRAME_COUNT = {
    "sleep": 112,
    "blink": 39,
    "happy": 45,
    "sad": 47,
    "dizzy": 67,
    "excited": 24,
    "neutral": 61,
    "happy2": 20,
    "angry": 20,
    "happy3": 26,
    "bootup3": 124,
    "blink2": 20,
}

# Émotions disponibles
EMOTION_TYPES = {"NORMAL": ["neutral", "blink2"]}

SENSOR_POLL_DELAY = 0.02
FRAME_DELAY = 0.05
IDLE_DELAY = 10.0
DISPLAY_SIZE = (320, 240)
LCD_MODEL = "2"
EMOTIONS_DIR = "emotions"
SOUNDS_DIR = "sound"
