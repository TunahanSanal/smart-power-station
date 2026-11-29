"""Prepare the Windows environment and start the application without a console."""
from hashlib import sha256
from importlib.util import find_spec
from importlib.metadata import PackageNotFoundError, version
from logging import INFO, getLogger
from logging.handlers import RotatingFileHandler
from pathlib import Path
import msvcrt
import os
import subprocess
import sys
from tomllib import loads

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
STAMP = VENV / ".sps-installed"
REQUIREMENTS = ROOT / "requirements.txt"
LOG = ROOT / "logs" / "launcher.log"
logger = getLogger("launcher")


def fingerprint():
    content = REQUIREMENTS.read_bytes() + (ROOT / "pyproject.toml").read_bytes()
    return sha256(content).hexdigest()


def verify_environment(check_import=True):
    for line in REQUIREMENTS.read_text(encoding="utf-8-sig").splitlines():
        line = line.partition("#")[0].strip()
        if line:
            package, expected = line.split("==")
            try:
                installed = version(package)
            except PackageNotFoundError:
                installed = None
            if installed != expected:
                raise RuntimeError(f"{package} eksik veya uyumsuz. baslat.bat --repair komutunu kullanin.")
    project = loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    if version("powerstation") != project["project"]["version"] or (
            check_import and find_spec("powerstation") is None):
        raise RuntimeError("Uygulama kurulumu uyumsuz. baslat.bat --repair komutunu kullanin.")


def run_step(arguments, environment, name):
    with subprocess.Popen([sys.executable, *arguments], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace", env=environment) as process:
        for line in process.stdout:
            logger.info(line.rstrip())
        code = process.wait()
        if code:
            raise RuntimeError(f"{name} hata kodu {code}. Ayrintilar: {LOG}")


def install(repair):
    STAMP.unlink(missing_ok=True)
    environment = dict(os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONUTF8="1")
    force = ["--force-reinstall"] if repair else []
    run_step(["-m", "pip", "install", *force, "-r", str(REQUIREMENTS)], environment, "pip")
    run_step(["-m", "pip", "install", "--no-build-isolation", "--no-deps", "-e", str(ROOT)],
             environment, "pip")
    verify_environment(check_import=False)
    # The editable .pth file is loaded on process startup.
    run_step(["-c", "import powerstation.ui.main_window"], environment, "Qt/uygulama")
    temporary = STAMP.with_suffix(".tmp")
    temporary.write_text(fingerprint(), encoding="ascii")
    temporary.replace(STAMP)


def launch(repair):
    if sys.version_info[:2] != (3, 12) or Path(sys.prefix).resolve() != VENV.resolve():
        raise RuntimeError("Ortam Python 3.12 ile olusturulmali. baslat.bat --repair komutunu kullanin.")
    if repair or not STAMP.is_file():
        install(repair)
    elif STAMP.read_text(encoding="ascii").strip() != fingerprint():
        raise RuntimeError("Kurulum dosyalari degisti. baslat.bat --repair komutunu kullanin.")
    else:
        verify_environment()
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    subprocess.Popen([str(pythonw), "-m", "powerstation"], cwd=ROOT, close_fds=True,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                     env=dict(os.environ, PYTHONUTF8="1"))
    logger.info("GUI islemi baslatildi")


def main():
    LOG.parent.mkdir(exist_ok=True)
    logger.addHandler(RotatingFileHandler(LOG, maxBytes=262144, backupCount=2, encoding="utf-8"))
    logger.setLevel(INFO)
    try:
        with (VENV / ".sps-launch.lock").open("a+b") as lock:
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("Baska bir Smart Power Station kurulumu devam ediyor.") from exc
            launch("--repair" in sys.argv[1:])
    except Exception as exc:
        logger.exception("Baslatma basarisiz")
        print(f"Smart Power Station baslatilamadi. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


