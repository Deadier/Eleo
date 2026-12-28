"""Préférences du compte local. Une calibration simulée reste séparée du matériel."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile

import config as cfg


@dataclass
class Settings:
    volume: int = 80
    brightness: int = 80
    muted: bool = False
    vibration_active_low: bool = False
    speed: float = 1.0
    amplitude: float = 1.0
    sleep_after: int = 300
    axes: dict[str, list[int]] = field(default_factory=dict)

    @property
    def calibrated(self):
        return self.axes.keys() == cfg.CHANNELS.keys()

    def validate(self):
        for key, low, high in [
            ("volume", 0, 100),
            ("brightness", 10, 100),
            ("sleep_after", 30, 86400),
            ("amplitude", 0, 1),
            ("speed", 0.25, 1.5),
        ]:
            value = getattr(self, key)
            types = (int, float) if key in ("speed", "amplitude") else (int,)
            if type(value) not in types or not low <= value <= high:
                raise ValueError(f"{key} doit être compris entre {low} et {high}")
        if type(self.muted) is not bool or type(self.vibration_active_low) is not bool:
            raise ValueError("muted et vibration_active_low doivent être des booléens")
        if not isinstance(self.axes, dict) or self.axes.keys() - cfg.CHANNELS.keys():
            raise ValueError("Axe inconnu")
        for axis, angles in self.axes.items():
            if not (
                isinstance(angles, list)
                and len(angles) == 3
                and all(type(a) is int for a in angles)
                and 0 <= angles[0] < angles[1] < angles[2] <= 180
            ):
                raise ValueError(f"Calibration invalide pour {axis} (minimum, centre, maximum)")

    @classmethod
    def load(cls, path):
        if path is None or not path.exists():
            return cls()
        try:
            settings = cls(**json.loads(path.read_text(encoding="utf-8")))
            settings.validate()
            return settings
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Configuration invalide dans {path} ({exc})") from exc

    def save(self, path):
        self.validate()
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as file:
            tmp = Path(file.name)
            try:
                json.dump(asdict(self), file, indent=2)
                file.write("\n")
                file.close()
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)


def settings_path(simulate):
    return Path.home() / ".config" / "eleo" / ("simulation.json" if simulate else "config.json")
