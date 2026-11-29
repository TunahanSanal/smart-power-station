"""Exercise cmd.exe, a fresh venv, pip and the real pythonw entry point in isolation."""
import ctypes
import json
import os
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
import subprocess
import sys
from tempfile import TemporaryDirectory

import pytest

from test_controller_serial import wait_for

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("SPS_WINDOWS_LAUNCH") != "1",
    reason="SPS_WINDOWS_LAUNCH=1 ile Windows başlatıcı kabul testleri",
)

PROBE = r"""
import json
import os
from pathlib import Path
import sys

if Path(sys.executable).name.lower() == "pythonw.exe":
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication

    original_exec = QApplication.exec

    def execute():
        from powerstation.models import Link, State
        from powerstation.ui.main_window import MainWindow

        report = {"pid": os.getpid()}
        window = next(w for w in QApplication.topLevelWidgets() if isinstance(w, MainWindow))
        report["startup_disconnected"] = window.view.link == Link.DISCONNECTED and window.session is None
        report["startup_no_controls"] = not any(b.isEnabled() for b in window.actions.values())
        report["source"] = str(window.mode.currentData())
        window.connect_button.click()
        session = window.session
        if session is None:
            raise RuntimeError("Simulation did not start")
        timer = QTimer(window)
        timer.setInterval(40)
        trials = 0

        def check():
            nonlocal trials
            trials += 1
            if window.view.link != Link.ONLINE and trials < 100:
                return
            timer.stop()
            data = window.view.sample.telemetry if window.view.sample else None
            report["sim_disarmed"] = data is not None and data.state == State.DISARMED
            report["duty_zero"] = data is not None and data.load_permille == data.ref_permille == 0
            window.close()
            report["session_closed"] = not session.thread.is_alive()
            report["csv_closed"] = not window.recorder.thread.is_alive()
            target = Path("probe.json")
            stage = Path("probe.tmp")
            stage.write_text(json.dumps(report), encoding="utf-8")
            stage.replace(target)

        timer.timeout.connect(check)
        timer.start()
        return original_exec()

    QApplication.exec = staticmethod(execute)
"""


@pytest.fixture
def staged():
    # Keep the test prefix short enough for Qt's deepest installed QML names on
    # Windows installations that still enforce MAX_PATH.
    with TemporaryDirectory(prefix="sps-") as temporary:
        path = Path(temporary) / "Gömülü Sistemler - Ölçüm"
        path.mkdir()
        for filename in ("baslat.bat", "requirements.txt", "pyproject.toml"):
            copy2(ROOT / filename, path / filename)
        for name in ("assets", "src", "tools"):
            copytree(ROOT / name, path / name, ignore=ignore_patterns("__pycache__", "*.egg-info"))
        yield path

def run_bat(path, arguments=(), **overrides):
    env = dict(os.environ, SPS_NO_PAUSE="1", QT_QPA_PLATFORM="windows", **overrides)
    return subprocess.run(
        [str(Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"), "/d", "/c", "baslat.bat", *arguments],
        cwd=path, env=env, capture_output=True, text=True, errors="replace", timeout=240,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def load_probe(marker):
    wait_for(marker.is_file, timeout=30)
    report = json.loads(marker.read_text(encoding="utf-8"))
    pid = report.pop("pid")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if handle:
        try:
            assert kernel32.WaitForSingleObject(handle, 10000) == 0
        finally:
            kernel32.CloseHandle(handle)
    return report


def test_t28_t30_t32_windows_clean_unicode_install_and_no_rearm(staged, monkeypatch):
    monkeypatch.setenv("PYTHONPATH", str(staged))
    (staged / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
    stamp = staged / ".venv" / ".sps-installed"
    marker = staged / "probe.json"
    assert not stamp.exists()
    result = run_bat(staged)
    assert result.returncode == 0, result.stdout + result.stderr
    first = load_probe(marker)
    assert first == {
        "startup_disconnected": True, "startup_no_controls": True, "source": "SIM",
        "sim_disarmed": True, "duty_zero": True, "session_closed": True, "csv_closed": True,
    }
    assert stamp.is_file()
    log = staged / "logs" / "launcher.log"
    before = log.read_text(encoding="utf-8")
    time_before = stamp.stat().st_mtime_ns
    assert "Successfully installed powerstation" in before
    marker.unlink()

    # An existing environment must launch without contacting any package index.
    result = run_bat(staged, PIP_NO_INDEX="1", PIP_CONFIG_FILE=os.devnull)
    assert result.returncode == 0, result.stdout + result.stderr
    assert load_probe(marker) == first
    assert stamp.stat().st_mtime_ns == time_before
    assert log.read_text(encoding="utf-8").removeprefix(before) == "GUI islemi baslatildi\n"

    # Explicit repair is required after a requirements change.
    with (staged / "requirements.txt").open("a", encoding="utf-8") as handle:
        handle.write("\n# test change\n")
    marker.unlink()
    result = run_bat(staged, PIP_NO_INDEX="1")
    assert result.returncode != 0 and "--repair" in result.stderr
    assert stamp.stat().st_mtime_ns == time_before and not marker.exists()

    # Repair installs the pinned requirements, acknowledges the new fingerprint,
    # then starts the same safe, disconnected UI.
    result = run_bat(staged, arguments=("--repair",))
    assert result.returncode == 0, result.stdout + result.stderr
    assert load_probe(marker) == first
    assert stamp.stat().st_mtime_ns > time_before


def test_t31_python_missing_and_no_stamp(staged):
    result = run_bat(staged, PATH=str(Path(os.environ["SystemRoot"]) / "System32"))
    assert result.returncode != 0 and "Python 3.12 bulunamadi" in result.stdout
    assert "Python 3.12 bulunamadi" in (staged / "logs" / "bootstrap.log").read_text()
    assert not (staged / ".venv" / ".sps-installed").exists()


def test_t31_pip_failure_and_no_gui(staged):
    result = run_bat(staged, PIP_NO_INDEX="1", PIP_CONFIG_FILE=os.devnull, PIP_FIND_LINKS="")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "pip hata kodu" in result.stderr
    log = (staged / "logs" / "launcher.log").read_text(encoding="utf-8")
    assert "Baslatma basarisiz" in log and "GUI islemi baslatildi" not in log
    assert not (staged / ".venv" / ".sps-installed").exists()
    assert not (staged / "logs" / "application.log").exists()



