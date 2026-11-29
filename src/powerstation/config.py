from dataclasses import dataclass, fields
from pathlib import Path
import json


@dataclass(slots=True)
class Config:
    theme: str = "dark"
    width: int = 1280
    height: int = 720
    graph_seconds: int = 30
    logo_path: str = ""
    show_power: bool = True
    show_energy: bool = False

    @classmethod
    def load(cls, path):
        defaults = cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return defaults
        if not isinstance(raw, dict):
            return defaults
        for field in fields(cls):
            old = getattr(defaults, field.name)
            value = raw.get(field.name)
            if type(value) is type(old):
                setattr(defaults, field.name, value)
        if defaults.theme not in ("dark", "light"):
            defaults.theme = "dark"
        if defaults.graph_seconds not in (10, 30, 60):
            defaults.graph_seconds = 30
        defaults.width = min(3840, max(960, defaults.width))
        defaults.height = min(2160, max(500, defaults.height))
        return defaults

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        values = {field.name: getattr(self, field.name) for field in fields(self)}
        temporary.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

