import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def report_error(message, app=None):
    if app is not None:
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(None, "Smart Power Station", message)
    elif sys.platform == "win32":
        from ctypes import windll
        windll.user32.MessageBoxW(None, message, "Smart Power Station", 0x10)
    elif sys.stderr is not None:
        print(message, file=sys.stderr)


def main():
    log_path = Path("logs") / "application.log"
    app = None
    try:
        log_path.parent.mkdir(exist_ok=True)
        logging.basicConfig(
            handlers=[RotatingFileHandler(log_path, maxBytes=524288, backupCount=2, encoding="utf-8")],
            level=logging.INFO, format="%(asctime)s %(levelname)s %(threadName)s %(message)s",
        )
        from PyQt6.QtCore import QLocale, QtMsgType, qInstallMessageHandler
        from PyQt6.QtWidgets import QApplication
        from .config import Config
        from .ui.main_window import MainWindow

        def qt_message(kind, _context, message):
            if kind == QtMsgType.QtFatalMsg:
                logging.critical("Qt: %s", message)
                report_error(f"Qt uygulamayı durdurdu. Ayrıntılar: {log_path.resolve()}")
            elif kind in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg):
                logging.warning("Qt: %s", message)

        qInstallMessageHandler(qt_message)
        app = QApplication(sys.argv)
        app.setApplicationName("Smart Power Station")
        app.setStyle("Fusion")
        QLocale.setDefault(QLocale(QLocale.Language.Turkish, QLocale.Country.Turkey))

        def unhandled(exc_type, exception, trace):
            logging.critical("Yakalanmamış uygulama hatası", exc_info=(exc_type, exception, trace))
            report_error(f"Uygulama hatası. Ayrıntılar: {log_path.resolve()}", app)
            app.closeAllWindows()
            app.exit(1)

        sys.excepthook = unhandled
        config_path = Path.cwd() / "ayarlar.json"
        window = MainWindow(Config.load(config_path), config_path)
        window.show()
        logging.info("Ana pencere bağlantısız durumda gösterildi")
        return app.exec()
    except Exception:
        logging.exception("Başlangıç başarısız")
        report_error(f"Uygulama başlatılamadı. Ayrıntılar: {log_path.resolve()}", app)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())



