from codecs import BOM_UTF8
import csv
from dataclasses import replace
import os
from pathlib import Path
from time import perf_counter

import pytest
from PyQt6.QtCore import QLocale, Qt
from PyQt6.QtWidgets import QFileDialog, QScrollArea, QScrollBar

from powerstation import logging_csv
from powerstation.config import Config
from powerstation.controller import View
from powerstation.logging_csv import HEADER, Recorder
from powerstation.models import Link, Sample, Source, State, Telemetry
from powerstation.ui.main_window import MainWindow

from test_controller_serial import WireTransport, wait_for


def click(qtbot, button):
    assert button.isEnabled()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


@pytest.fixture
def make_window(qtbot, tmp_path):
    windows = []

    def create(config=None, **kwargs):
        window = MainWindow(config or Config(), tmp_path / "ayarlar.json", **kwargs)
        qtbot.addWidget(window)
        windows.append(window)
        window.show()
        return window
    yield create
    for window in windows:
        window.close()


def on_sim(qtbot, window):
    click(qtbot, window.connect_button)
    qtbot.waitUntil(lambda: window.actions["ARM"].isEnabled(), timeout=3000)


def running(qtbot, window):
    on_sim(qtbot, window)
    click(qtbot, window.actions["ARM"])
    qtbot.waitUntil(lambda: window.actions["START"].isEnabled(), timeout=3000)
    click(qtbot, window.actions["START"])
    qtbot.waitUntil(lambda: window.load_input.button.isEnabled(), timeout=3000)


def sample(source=Source.SIM, valid=True):
    data = Telemetry(42, 5000, -114, -568, 5682, 1650, 250, 500, 500, State.RUNNING, 0, valid)
    return Sample(data, perf_counter(), 0.1, "2026-11-28T12:03:04.000+03:00", "session", source)


def test_t01_missing_logo_safe_start(make_window):
    window = make_window(Config(logo_path="missing.svg"))
    assert window.findChild(type(window.link_label), "logoPlate").text() == "ESOGÜ"
    assert window.view.link == Link.DISCONNECTED and window.session is None
    assert window.cards["avg_mA"].value.text() == "-"
    assert not any(button.isEnabled() for button in window.actions.values())


def test_t07_applied_polling_pause_and_fast_slider(qtbot, make_window):
    transport = WireTransport()
    window = make_window(sim_factory=lambda: transport)
    running(qtbot, window)
    for percentage in (0.1, 12.3, 33.3, 49.9, 50.0):
        window.load_input.spin.setValue(percentage)
    assert window.load_input.slider.value() == 500
    assert window.load_input.applied.text() == "Uygulanan 0.0 %"
    assert not any(req.command == "SET_LOAD" for req in transport.requests)
    click(qtbot, window.load_input.button)
    qtbot.waitUntil(lambda: window.load_input.applied.text() == "Uygulanan 50.0 %", timeout=3000)
    assert sum(req.command == "SET_LOAD" for req in transport.requests) == 1
    assert window.cards["avg_mA"].value.text() == "114"
    window.pause.setChecked(True)
    previous_render = tuple(window.charts.plots[0].line.get_xdata())
    previous_count = len(window.charts.points[0])
    qtbot.waitUntil(lambda: len(window.charts.points[0]) > previous_count + 3, timeout=3000)
    assert tuple(window.charts.plots[0].line.get_xdata()) == previous_render
    window.pause.setChecked(False)
    qtbot.waitUntil(lambda: not window.charts.dirty, timeout=3000)
    assert len(window.charts.plots[0].line.get_xdata()) > len(previous_render)
    qtbot.keyClick(window, Qt.Key.Key_F12)
    qtbot.waitUntil(lambda: window.actions["ARM"].isEnabled(), timeout=3000)
    assert window.view.sample.telemetry.load_permille == 0


def test_t14_ui_stale_and_invalid_data(qtbot, make_window):
    window = make_window()
    running(qtbot, window)
    window.session.inject("stale", True)
    qtbot.waitUntil(lambda: "Geçersiz" in window.cards["avg_mA"].detail.text(), timeout=3000)
    assert window.cards["avg_mA"].value.text() == "-"
    assert not window.load_input.isEnabled()
    assert window.actions["STOP"].isEnabled()
    qtbot.waitUntil(lambda: "STALE" in window.pending_label.text(), timeout=3000)
    assert any(point[1] != point[1] for point in window.charts.points[0])


@pytest.mark.parametrize("delimiter", [",", ";"])
def test_t17_csv_file_invalid_rows_units_and_writer_failure(tmp_path, monkeypatch, delimiter):
    monkeypatch.setattr(logging_csv, "_csv_delimiter", lambda: delimiter)
    path = tmp_path / "Ölçümler.csv"
    notices = []
    recorder = Recorder(lambda *args: notices.append(args))
    recorder.start(path)
    recorder.sample(sample())
    recorder.sample(sample(Source.REAL, valid=False))
    recorder.stop()
    assert recorder.close()
    assert path.read_bytes().startswith(BOM_UTF8)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        header, valid, invalid = list(csv.reader(handle, delimiter=delimiter))
    assert tuple(header) == HEADER
    assert len(valid) == len(invalid) == len(HEADER)
    assert valid[2:10] == ["SIM", "42", "5000", "-114", "-568", "5682", "1650", "250"]
    assert invalid[2:10] == ["REAL", "42", "", "", "", "", "", ""]
    assert invalid[10:] == ["500", "500", "RUNNING", "0", "0"]

    def denied(*_args, **_kwargs):
        raise OSError("test disk dolu")

    failed = Recorder(lambda *args: notices.append(args), opener=denied)
    failed.start(path)
    wait_for(lambda: any(status == "error" and "dolu" in text for status, text in notices))
    assert failed.close()


def test_t17_csv_from_ui_and_path_error(qtbot, make_window, monkeypatch, tmp_path):
    window = make_window()
    path = tmp_path / "canli.csv"
    running(qtbot, window)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    click(qtbot, window.csv_button)
    qtbot.waitUntil(lambda: window.csv_state == "active", timeout=3000)
    qtbot.wait(300)
    click(qtbot, window.csv_button)
    qtbot.waitUntil(lambda: window.csv_state == "idle", timeout=3000)
    count = len(path.read_text(encoding="utf-8").splitlines())
    assert count > 1
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(tmp_path / "missing" / "x.csv"), ""))
    click(qtbot, window.csv_button)
    qtbot.waitUntil(lambda: window.csv_state == "error", timeout=3000)
    assert "yazma hatası" in window.csv_label.text()
    assert window.view.link == Link.ONLINE


@pytest.mark.parametrize("power,energy", [(True, False), (False, True), (False, False), (True, True)])
def test_t18_features_display_only(qtbot, make_window, power, energy):
    window = make_window(Config(show_power=power, show_energy=energy))
    on_sim(qtbot, window)
    assert ("downstream_mW" in window.cards) == power
    assert window.charts.count() == (3 if power else 2)
    assert ("energy_mJ" in window.cards) == ("RESET_E" in window.actions) == energy
    assert len(window.view.sample.telemetry.fields()) == 12


def test_t19_mode_explicit_port_session_boundary_and_no_replay(qtbot, make_window):
    real_ports = []
    sim = WireTransport()
    real = WireTransport()

    def open_real(port):
        real_ports.append(port)
        return real

    window = make_window(
        sim_factory=lambda: sim, real_factory=open_real,
        enumerate_ports=lambda: [("COM_FAKE", "Test portu")],
    )
    running(qtbot, window)
    first_session = window.view.session_id
    assert not real_ports and window.view.sample.source == Source.SIM
    window.mode.setCurrentIndex(1)
    qtbot.waitUntil(lambda: window.session is None and window.port.count() == 2, timeout=3000)
    assert not real_ports and not window.connect_button.isEnabled()
    assert not window.sim_panel.isVisible() and not any(window.charts.points)
    assert sim.closed and any(req.command == "STOP" for req in sim.requests)
    window.port.setCurrentIndex(1)
    click(qtbot, window.connect_button)
    qtbot.waitUntil(lambda: window.actions["ARM"].isEnabled(), timeout=3000)
    assert real_ports == ["COM_FAKE"] and window.view.session_id != first_session
    assert window.view.sample.source == Source.REAL and not window.actions["START"].isEnabled()
    assert set(req.command for req in real.requests) == {"HELLO", "GET"}
    window.close()
    assert real.closed and any(req.command == "STOP" for req in real.requests)


@pytest.mark.parametrize("width,height", [(1024, 600), (1280, 720)])
def test_t21_layout_scroll_focus_and_readability(qtbot, make_window, width, height):
    window = make_window(Config(width=width, height=height, show_energy=True))
    running(qtbot, window)
    assert (window.width(), window.height()) == (width, height)
    assert window.scroll.horizontalScrollBar().maximum() == 0
    for widget in (window.connect_button, window.actions["STOP"], window.sim_limit, window.csv_button):
        window.scroll.ensureWidgetVisible(widget)
        assert widget.isVisible()
        assert widget.width() >= widget.minimumSizeHint().width()
    window.actions["STOP"].setFocus()
    assert window.actions["STOP"].hasFocus()
    assert window.findChild(QScrollArea) is window.scroll
    assert isinstance(window.scroll.verticalScrollBar(), QScrollBar)


def test_t22_close_thread_during_delayed_get(qtbot, make_window):
    window = make_window()
    running(qtbot, window)
    session = window.session
    session.inject("delay", 0.25)
    window.close()
    assert not session.thread.is_alive() and not window.recorder.thread.is_alive()
    assert not any(plot.idle_timer.isActive() for plot in window.charts.plots)


def test_t23_ui_unknown_fault_and_negative_sample(make_window):
    window = make_window()
    data = sample()
    data = replace(data, telemetry=replace(data.telemetry, fault_bits=2**31 + 5))
    window.view = View(Link.ONLINE, data, data.received_at, problem="FUTURE_ERR · Cihazın bildirdiği hata")
    window._render_status()
    assert "-114" in window.cards["avg_mA"].value.text()
    assert "0x80000000" in window.fault_label.toPlainText()
    assert "Fiziksel stop" in window.fault_label.toPlainText()
    assert "FUTURE_ERR" in window.fault_label.toPlainText()


def test_config_invalid_fields_and_roundtrip(tmp_path):
    path = tmp_path / "ayarlar.json"
    path.write_text("not JSON", encoding="utf-8")
    assert Config.load(path) == Config()
    path.write_text('{"width":10,"show_energy":true,"show_power":0,"graph_seconds":9,"theme":"bad"}',
                    encoding="utf-8")
    config = Config.load(path)
    assert config.theme == "dark" and config.graph_seconds == 30
    assert config.show_power and config.show_energy
    config.theme = "light"
    config.save(path)
    assert Config.load(path) == config


@pytest.mark.skipif(not os.getenv("SPS_CAPTURE_DIR"), reason="SPS_CAPTURE_DIR ayarlanırsa çalışan GUI kaydedilir")
def test_capture_live_ui(qtbot, make_window, qapp):
    qapp.setStyle("Fusion")
    QLocale.setDefault(QLocale(QLocale.Language.Turkish, QLocale.Country.Turkey))
    window = make_window()
    running(qtbot, window)
    window.charts.setCurrentIndex(1)
    window.ref_input.spin.setValue(50)
    click(qtbot, window.ref_input.button)
    qtbot.waitUntil(lambda: window.load_input.isEnabled(), timeout=3000)
    for percent in (25, 50, 75, 50):
        window.load_input.spin.setValue(percent)
        click(qtbot, window.load_input.button)
        qtbot.waitUntil(lambda: window.load_input.isEnabled(), timeout=3000)
        qtbot.wait(1350)
    window.scroll.verticalScrollBar().setValue(0)
    qtbot.wait(150)
    out = Path(os.environ["SPS_CAPTURE_DIR"])
    out.mkdir(parents=True, exist_ok=True)
    assert window.grab().save(str(out / "simulasyon-1280x720.png"))
    window.resize(1024, 600)
    window.scroll.verticalScrollBar().setValue(0)
    qtbot.wait(150)
    assert window.grab().save(str(out / "simulasyon-1024x600.png"))


def test_large_int64_energy_is_readable_and_has_exact_value(make_window):
    window = make_window(Config(width=1024, height=600, show_energy=True))
    data = sample()
    data = replace(data, telemetry=replace(data.telemetry, energy_mJ=2**63 - 1))
    window.view = View(Link.ONLINE, data, data.received_at)
    window._render_status()
    card = window.cards["energy_mJ"]
    assert card.value.text() == "9.22E+15"
    assert card.value.toolTip() == "9223372036854775.807 J"


def test_t22_destroying_canvas_cancels_queued_render(qtbot):
    from PyQt6 import sip
    from powerstation.ui.charts import Plot
    from powerstation.ui.metrics import METRICS
    from powerstation.ui.theme import colors

    fired = []

    class ObservedPlot(Plot):
        def _draw_idle(self):
            fired.append(True)
            super()._draw_idle()

    canvas = ObservedPlot(METRICS[0], colors("dark"))
    canvas.draw_idle()
    assert canvas.idle_timer.isActive()
    sip.delete(canvas)
    qtbot.wait(30)
    assert not fired


