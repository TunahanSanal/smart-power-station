from pathlib import Path

import matplotlib
import pytest
from PyQt6.QtGui import QFontDatabase


@pytest.fixture(scope="session", autouse=True)
def qt_offscreen_fonts(qapp):
    # Windows offscreen exposes no system fonts. Use the installed Matplotlib
    # fonts so size assertions reflect text instead of missing-glyph boxes.
    if qapp.platformName() != "offscreen":
        return
    fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    for name in ("DejaVuSans", "DejaVuSans-Bold", "DejaVuSansMono", "DejaVuSansMono-Bold"):
        assert QFontDatabase.addApplicationFont(str(fonts / f"{name}.ttf")) >= 0
