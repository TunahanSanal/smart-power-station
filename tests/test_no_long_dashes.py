from codecs import BOM_UTF16_BE, BOM_UTF16_LE
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git", ".pytest_cache", "__pycache__", "node_modules", "build", "dist", "logs",
    "fonts", "vendor", "third_party", "drivers", "middlewares",
}
MEDIA_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".svg", ".webp", ".tif", ".tiff",
    ".ttf", ".otf", ".woff", ".woff2",
}
LONG_DASHES = set(map(chr, range(0x2012, 0x2016)))


def test_project_text_has_no_long_dashes():
    violations = []
    for directory, subdirs, filenames in os.walk(ROOT):
        subdirs[:] = [
            name for name in subdirs
            if name.lower() not in EXCLUDED_DIRS
            and not name.lower().startswith(".venv")
            and not name.lower().endswith(".egg-info")
        ]
        for name in filenames:
            path = Path(directory) / name
            if name in {".git", "ayarlar.json"} or path.suffix.lower() in MEDIA_SUFFIXES:
                continue
            data = path.read_bytes()
            if data.startswith((BOM_UTF16_LE, BOM_UTF16_BE)):
                encoding = "utf-16"
            elif b"\0" in data:
                continue
            else:
                encoding = "utf-8-sig"
            try:
                text = data.decode(encoding)
            except UnicodeDecodeError:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                for dash in LONG_DASHES.intersection(line):
                    violations.append(f"{path.relative_to(ROOT)}:{lineno}: U+{ord(dash):04X}")

    assert not violations, "\n".join(sorted(violations))
