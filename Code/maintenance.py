"""Contrôles indépendants et calibration interactive, hors boucle normale."""

import socket
import subprocess
import time
from array import array
from contextlib import ExitStack, contextmanager

import config as cfg
from hardware import open_lcd


@contextmanager
def robot_lock():
    """Un verrou Linux commun au service et aux outils, libéré même en cas de panne."""
    with socket.socket(socket.AF_UNIX) as lock:
        try:
            lock.bind("\0eleo-hardware")
        except OSError as exc:
            raise RuntimeError("Matériel déjà réservé. Vérifier emo-robot.service.") from exc
        yield


def calibrate(settings, path, simulate):
    print("Calibration " + ("simulée" if simulate else "réelle, servos à vide, palonniers déposés"))
    print(
        "Sélectionner droit, gauche ou base. Puis activer, +, -, min, centre, max, sauver, libérer, quitter."
    )
    axis = None
    with ExitStack() as active:
        while True:
            try:
                cmd = input("Eleo > ").strip().lower()
            except EOFError:
                return
            if cmd == "quitter":
                return
            if cmd in cfg.CHANNELS or cmd in ("libérer", "liberer"):
                active.close()
                axis = cmd if cmd in cfg.CHANNELS else None
                if axis:
                    angle = settings.axes.get(axis, [0, 90, 180])[1]
                    marks = {}
                    servo = None
                    enabled = False
                    print(f"{axis}, canal {cfg.CHANNELS[axis]}. « activer » commandera {angle}°.")
                continue
            if not axis:
                print("Sélectionner un axe.")
                continue
            if cmd == "activer" and not enabled:
                if not simulate:
                    from adafruit_servokit import ServoKit

                    kit = ServoKit(channels=cfg.SERVO_CHANNELS)
                    servo = kit.servo[cfg.CHANNELS[axis]]
                    active.callback(setattr, servo, "angle", None)
                    servo.angle = angle
                enabled = True
            elif not enabled:
                print("Aucun mouvement. Utiliser « activer » pour commencer.")
                continue
            elif cmd in ("+", "-"):
                angle = max(0, min(180, angle + (1 if cmd == "+" else -1)))
                if servo is not None:
                    servo.angle = angle
            elif cmd in ("min", "centre", "max"):
                marks[cmd] = angle
            elif cmd == "sauver":
                if len(marks) != 3 or not marks["min"] < marks["centre"] < marks["max"]:
                    print("Relever trois angles distincts avec min < centre < max.")
                    continue
                settings.axes[axis] = [marks[k] for k in ("min", "centre", "max")]
                active.close()
                settings.save(path)
                print(f"{axis} enregistré dans {path}. Axe libéré.")
                axis = None
                continue
            else:
                print("Commande inconnue ou axe déjà actif.")
                continue
            print(f"{axis} {angle}° · {marks}")


def check_controller():
    from smbus2 import SMBus

    with SMBus(1) as bus:
        mode = bus.read_byte_data(0x40, 0)
    return f"réponse à 0x40, MODE1=0x{mode:02x} (identité à confirmer)"


def check_display(model):
    import RPi.GPIO as gpio
    from PIL import Image, ImageDraw

    try:
        with open_lcd(model) as lcd:
            image = Image.new("RGB", cfg.DISPLAY_SIZE)
            draw = ImageDraw.Draw(image)
            for i, color in enumerate(("red", "green", "blue", "white")):
                draw.rectangle((80 * i, 0, 80 * i + 79, 239), fill=color)
            lcd.ShowImage(image)
            time.sleep(3)
    finally:
        gpio.cleanup()
    return "trame SPI envoyée, vérifier visuellement rouge / vert / bleu / blanc"


def check_inputs(settings):
    import RPi.GPIO as gpio

    try:
        gpio.setmode(gpio.BCM)
        for pin in (cfg.TOUCH_PIN, cfg.VIBRATION_PIN):
            gpio.setup(pin, gpio.IN)
        print("Pendant 6 s, toucher puis relâcher le capteur et tapoter la base.", flush=True)
        end = time.monotonic() + 6
        last = None
        while time.monotonic() < end:
            state = (
                bool(gpio.input(cfg.TOUCH_PIN)),
                bool(gpio.input(cfg.VIBRATION_PIN)) != settings.vibration_active_low,
            )
            if last != state:
                print(f"Touche={int(state[0])} Vibration={int(state[1])} (1 = actif)", flush=True)
                last = state
            time.sleep(0.005)
    finally:
        gpio.cleanup()
    return "lecture terminée, vérifier les transitions des deux entrées"


def check_audio(microphone, test_audio):
    program = "arecord" if microphone else "aplay"
    result = subprocess.run([program, "-l"], text=True, capture_output=True, timeout=5, check=True)
    devices = [
        line for line in result.stdout.splitlines() if line and not line.startswith((" ", "*"))
    ]
    if not devices:
        raise RuntimeError("aucun périphérique ALSA")
    if not test_audio:
        return f"{devices[0]} (inventaire seul)"
    if microphone:
        print("Parler pendant deux secondes.", flush=True)
        data = subprocess.run(
            ["arecord", "-q", "-d", "2", "-t", "raw", "-r", "16000", "-f", "S16_LE", "-c", "1"],
            timeout=5,
            capture_output=True,
            check=True,
        ).stdout
        peak = max(map(abs, array("h", data)), default=0)
        if not peak:
            raise RuntimeError("signal nul")
        return f"crête locale {peak}/32768, vérifier le micro choisi"
    subprocess.run(["espeak-ng", "-v", "fr", "-a", "20", "Test audio Eleo"], timeout=5, check=True)
    return "lecture demandée, confirmer à l’oreille"


def diagnostic(settings, model, simulate, test_audio=False):
    probes = {
        "PCA9685": check_controller,
        "LCD": lambda: check_display(model),
        "Capteurs": lambda: check_inputs(settings),
        "Microphone": lambda: check_audio(True, test_audio),
        "Sortie audio": lambda: check_audio(False, test_audio),
    }
    faults = 0
    for name, probe in probes.items():
        if simulate:
            print(f"[SIMULATION] {name} · aucun périphérique ouvert")
            continue
        try:
            print(f"[INFO] {name} · {probe()}")
        except (ImportError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            faults += 1
            print(f"[ÉCHEC] {name} · {exc}")
    print(
        "Calibration enregistrée",
        ", ".join(settings.axes) or "aucun axe",
        "· aucun mouvement demandé",
    )
    return faults
