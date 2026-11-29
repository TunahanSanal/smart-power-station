import logging
from importlib.resources import as_file, files
from pathlib import Path
from threading import Thread
from time import perf_counter as monotonic

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QListWidget,
    QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from .. import __version__
from ..controller import STALE, Event, Session, View, allowed
from ..logging_csv import Recorder
from ..models import Link, Source, State, describe_faults
from ..serial_transport import SerialTransport, discover_ports
from ..simulator import SimulatorTransport
from .charts import Charts
from .metrics import enabled_metrics
from .theme import apply_theme, colors
from .widgets import DutyInput, MetricCard, label, layout_for, panel, set_role

logger = logging.getLogger(__name__)


class Bridge(QObject):
    view = pyqtSignal(object, object)
    sample = pyqtSignal(object, object)
    event_received = pyqtSignal(object, object)
    csv = pyqtSignal(str, str)
    ports = pyqtSignal(object, str)


class MainWindow(QMainWindow):
    def __init__(
        self, config, config_path, sim_factory=SimulatorTransport,
        real_factory=SerialTransport, enumerate_ports=discover_ports,
    ):
        super().__init__()
        self.config, self.config_path = config, config_path
        self.sim_factory, self.real_factory = sim_factory, real_factory
        self.enumerate_ports = enumerate_ports
        self.session = self.token = None
        self.view = View()
        self.pending_intent = ""
        self.shutting_down = self.switching = self.scanning = False
        self.csv_state = "idle"
        self.bridge = Bridge(self)
        self.bridge.view.connect(self._on_view)
        self.bridge.sample.connect(self._on_sample)
        self.bridge.event_received.connect(self._on_event)
        self.bridge.csv.connect(self._on_csv)
        self.bridge.ports.connect(self._on_ports)
        self.recorder = Recorder(self.bridge.csv.emit)

        self.setWindowTitle("Smart Power Station")
        self.setMinimumSize(960, 500)
        self.resize(config.width, config.height)
        apply_theme(self, config.theme)
        outer = QWidget()
        root = layout_for(outer, margin=0, spacing=0)
        root.addWidget(self._connection_panel())
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        root.addWidget(self.scroll, 1)
        page = QWidget()
        page.setObjectName("page")
        self.scroll.setWidget(page)
        body = layout_for(page, margin=16, spacing=12)
        metrics = enabled_metrics(config)
        self.cards = {metric.key: MetricCard(metric) for metric in metrics}
        card_row = QHBoxLayout()
        card_row.setSpacing(8)
        for card in self.cards.values():
            card_row.addWidget(card, 1)
        body.addLayout(card_row)

        main = QHBoxLayout()
        main.setSpacing(12)
        main.addWidget(self._chart_panel(metrics), 3)
        main.addWidget(self._control_panel(), 2)
        body.addLayout(main, 1)
        lower = QHBoxLayout()
        lower.setSpacing(12)
        lower.addWidget(self._event_panel(), 3)
        self.sim_panel = self._simulation_panel()
        lower.addWidget(self.sim_panel, 2)
        body.addLayout(lower)
        self.setCentralWidget(outer)

        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.port.currentIndexChanged.connect(self._render_status)
        self.refresh_ports.clicked.connect(self._refresh_ports)
        self.connect_button.clicked.connect(self._toggle_connection)
        self.timer = QTimer(self, interval=125)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self._render_status()

    def _connection_panel(self):
        widget = QWidget()
        layout = layout_for(widget, QHBoxLayout, margin=16, spacing=12)
        logo = label("ESOGÜ")
        logo.setObjectName("logoPlate")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(56, 56)
        logo.setAccessibleName("ESOGÜ Mühendislik-Mimarlık Fakültesi logosu")
        pixmap = QPixmap()
        try:
            if self.config.logo_path:
                configured = Path(self.config.logo_path).expanduser()
                path = configured if configured.is_absolute() else self.config_path.parent / configured
                pixmap.load(str(path))
            else:
                with as_file(files("powerstation.assets").joinpath("logo.png")) as path:
                    pixmap.load(str(path))
        except (OSError, ValueError):
            logger.exception("Logo yüklenemedi")
        if not pixmap.isNull():
            ratio = logo.devicePixelRatioF()
            edge = round(46 * ratio)
            scaled = pixmap.scaled(edge, edge, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            scaled.setDevicePixelRatio(ratio)
            logo.setPixmap(scaled)
        layout.addWidget(logo)
        identity = QVBoxLayout()
        identity.setSpacing(2)
        identity.addWidget(label("Smart Power Station", "title"))
        university = label("Eskişehir Osmangazi Üniversitesi Mühendislik-Mimarlık Fakültesi", "muted")
        identity.addWidget(university)
        identity.addWidget(label("Elektrik - Elektronik Mühendisliği", "muted"))
        layout.addLayout(identity, 1)
        connection = QVBoxLayout()
        connection.setSpacing(4)
        top = QHBoxLayout()
        self.link_label = label("Bağlantı Kesildi", "muted")
        self.mode = QComboBox()
        self.mode.setAccessibleName("Bağlantı modu")
        self.mode.addItem("Simülasyon", Source.SIM)
        self.mode.addItem("USB CDC", Source.REAL)
        top.addWidget(self.mode)
        top.addStretch()
        top.addWidget(self.link_label)
        connection.addLayout(top)
        bottom = QHBoxLayout()
        self.port = QComboBox()
        self.port.setMinimumWidth(150)
        self.port.setMinimumContentsLength(12)
        self.port.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.port.setAccessibleName("USB CDC Seri Portu")
        self.port.addItem("Port seçiniz", None)
        self.refresh_ports = QPushButton("Yenile")
        self.refresh_ports.setAccessibleName("Seri port listesini yenile")
        self.connect_button = QPushButton("Bağlan")
        self.connect_button.setObjectName("Connect")
        bottom.addWidget(self.port, 1)
        bottom.addWidget(self.refresh_ports)
        bottom.addWidget(self.connect_button)
        connection.addLayout(bottom)
        layout.addLayout(connection)
        return widget

    def _chart_panel(self, metrics):
        widget = panel()
        layout = layout_for(widget)
        head = QHBoxLayout()
        head.addWidget(label("Canlı Ölçüm", "section"))
        head.addStretch()
        head.addWidget(label("Zaman Penceresi", "muted"))
        self.range = QComboBox()
        self.range.setAccessibleName("Grafik Zaman Penceresi")
        for seconds in (10, 30, 60):
            self.range.addItem(f"{seconds} s", seconds)
        self.range.setCurrentIndex(self.range.findData(self.config.graph_seconds))
        self.range.currentIndexChanged.connect(self._set_range)
        self.pause = QCheckBox("Duraklat")
        self.pause.setToolTip("Yalnızca grafik çizimi durur. Haberleşme ve CSV kaydı sürer.")
        self.pause.toggled.connect(self._pause_chart)
        head.addWidget(self.range)
        head.addWidget(self.pause)
        layout.addLayout(head)
        self.charts = Charts(metrics, colors(self.config.theme), self.config.graph_seconds)
        layout.addWidget(self.charts, 1)
        return widget

    def _control_panel(self):
        widget = panel()
        layout = layout_for(widget)
        head = QHBoxLayout()
        head.addWidget(label("Cihaz Kontrolü", "section"))
        head.addStretch()
        self.device_state = label("-", "muted")
        head.addWidget(self.device_state)
        layout.addLayout(head)
        self.load_input = DutyInput("Yük PWM")
        self.ref_input = DutyInput("Referans PWM")
        self.load_input.apply.connect(lambda value: self._send("SET_LOAD", value))
        self.ref_input.apply.connect(lambda value: self._send("SET_REF", value))
        layout.addWidget(self.load_input)
        layout.addWidget(self.ref_input)
        row = QHBoxLayout()
        self.actions = {}
        for command in ("ARM", "START", "CLEAR", "STOP"):
            button = QPushButton(command)
            button.clicked.connect(lambda checked=False, cmd=command: self._send(cmd))
            row.addWidget(button, 2 if command == "STOP" else 1)
            self.actions[command] = button
        self.actions["STOP"].setObjectName("stop")
        self.actions["STOP"].setToolTip("Çıkışları sıfırlama isteği gönderir / F12")
        self.stop_shortcut = QShortcut(QKeySequence("F12"), self)
        self.stop_shortcut.activated.connect(lambda: self._send("STOP"))
        layout.addLayout(row)
        if self.config.show_energy:
            reset = QPushButton("RESET_E")
            reset.clicked.connect(lambda: self._send("RESET_E"))
            self.actions["RESET_E"] = reset
            layout.addWidget(reset)
        self.pending_label = label("Son geçerli veri -", "muted")
        layout.addWidget(self.pending_label)
        layout.addStretch()
        return widget

    def _event_panel(self):
        widget = panel()
        layout = layout_for(widget)
        top = QHBoxLayout()
        top.addWidget(label("Olay günlüğü", "section"))
        top.addStretch()
        self.csv_label = label("CSV kapalı", "muted")
        self.csv_button = QPushButton("CSV kaydet")
        self.csv_button.clicked.connect(self._toggle_csv)
        top.addWidget(self.csv_label)
        top.addWidget(self.csv_button)
        layout.addLayout(top)
        self.fault_label = QPlainTextEdit("Hata kodu -")
        self.fault_label.setReadOnly(True)
        self.fault_label.setFixedHeight(44)
        self.fault_label.setAccessibleName("Cihaz hata kodu ve açıklaması")
        layout.addWidget(self.fault_label)
        self.events = QListWidget()
        self.events.setUniformItemSizes(True)
        self.events.setMinimumHeight(48)
        self.events.setMaximumHeight(80)
        self.events.setAccessibleName("Zaman damgalı olay günlüğü")
        layout.addWidget(self.events)
        self.version = label(f"Uygulama {__version__}  ·  Protokol SPS v1", "muted")
        layout.addWidget(self.version)
        return widget

    def _simulation_panel(self):
        widget = panel()
        layout = layout_for(widget)
        layout.addWidget(label("Simülasyon · İdeal model", "section"))
        fields = QGridLayout()
        fields.setSpacing(6)
        for i, (name, text) in enumerate((
            ("stop", "Fiziksel stop"), ("local", "Yerel mod"),
            ("stale", "Sensör kesintisi"), ("overcurrent", "Aşırı akım"),
        )):
            checkbox = QCheckBox(text)
            checkbox.toggled.connect(lambda value, key=name: self._inject(key, value))
            fields.addWidget(checkbox, i // 2, i % 2)
        fields.addWidget(label("Pot limiti", "muted"), 2, 0)
        self.sim_limit = QSpinBox()
        self.sim_limit.setRange(0, 250)
        self.sim_limit.setValue(250)
        self.sim_limit.setSuffix(" mA")
        self.sim_limit.setAccessibleName("Simülasyon pot akım limiti")
        self.sim_limit.valueChanged.connect(lambda value: self._inject("limit", value))
        fields.addWidget(self.sim_limit, 2, 1)
        fields.addWidget(label("Cevap gecikmesi", "muted"), 3, 0)
        sim_delay = QSpinBox()
        sim_delay.setRange(0, 1000)
        sim_delay.setSuffix(" ms")
        sim_delay.setAccessibleName("Simülasyon cevap gecikmesi")
        sim_delay.valueChanged.connect(lambda value: self._inject("delay", value / 1000))
        fields.addWidget(sim_delay, 3, 1)
        self.sim_delay = sim_delay
        layout.addLayout(fields)
        row = QHBoxLayout()
        for name, text in (("unplug", "Kopar"), ("timeout", "Timeout"),
                           ("malformed", "Bozuk paket"), ("duplicate", "Yinelenen")):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, key=name: self._inject(key, True))
            row.addWidget(button)
        layout.addLayout(row)
        return widget

    def _inject(self, name, value):
        if self.session is not None and self.session.source == Source.SIM:
            self.session.inject(name, value)

    def _reset_sim_inputs(self):
        for widget in (*self.sim_panel.findChildren(QCheckBox), self.sim_limit, self.sim_delay):
            blocked = widget.blockSignals(True)
            if isinstance(widget, QCheckBox):
                widget.setChecked(False)
            else:
                widget.setValue(250 if widget is self.sim_limit else 0)
            widget.blockSignals(blocked)

    def _refresh_ports(self):
        if self.scanning or self.mode.currentData() != Source.REAL:
            return
        self.scanning = True
        self._render_status()

        def scan():
            try:
                self.bridge.ports.emit(self.enumerate_ports(), "")
            except (OSError, ValueError) as exc:
                self.bridge.ports.emit([], str(exc))

        Thread(target=scan, daemon=True, name="SPS-Ports").start()

    def _on_ports(self, ports, error):
        self.scanning = False
        selected = self.port.currentData()
        self.port.clear()
        self.port.addItem("Port seçin", None)
        for name, description in ports:
            self.port.addItem(f"{name} · {description}", name)
        self.port.setCurrentIndex(max(0, self.port.findData(selected)))
        if error:
            self._add_event(f"PORT_LIST · {error}")
        self._render_status()

    def _mode_changed(self):
        self._reset_requested()
        self.charts.clear_samples()
        if self.session is not None:
            self.switching = True
            self.session.disconnect()
        if self.mode.currentData() == Source.REAL:
            self.port.setCurrentIndex(0)
            self._refresh_ports()
        self._render_status()

    def _reset_requested(self):
        self.load_input.slider.setValue(0)
        self.ref_input.slider.setValue(0)
        self.pending_intent = ""

    def _toggle_connection(self):
        if self.session is not None:
            self.switching = True
            self.session.disconnect()
            self._render_status()
            return
        source = self.mode.currentData()
        port = self.port.currentData()
        if source == Source.REAL and not port:
            return
        self._reset_requested()
        self._reset_sim_inputs()
        self.token = token = object()
        factory = self.sim_factory if source == Source.SIM else lambda: self.real_factory(port)
        self.view = View(link=Link.CONNECTING, source=source)
        self.session = Session(
            factory, source,
            lambda view: self.bridge.view.emit(token, view),
            lambda event: self.bridge.event_received.emit(token, event),
            lambda sample: self._deliver_sample(token, sample),
        )
        self.session.start()
        self._render_status()

    def _deliver_sample(self, token, sample):
        self.recorder.sample(sample)
        self.bridge.sample.emit(token, sample)

    def _on_view(self, token, view):
        if token is not self.token:
            return
        previous = self.view
        if view.session_id != previous.session_id:
            self._reset_requested()
            self.charts.clear_samples()
        if (view.pending or view.link != Link.ONLINE) and self.pending_intent:
            self.pending_intent = ""
        self.view = view
        if self._controls_changed(previous, view):
            self._render_status()

    @staticmethod
    def _controls_changed(previous, current):
        if (previous.link, previous.pending, previous.problem, previous.session_id) != (
            current.link, current.pending, current.problem, current.session_id,
        ):
            return True
        before, now = previous.sample, current.sample
        if before is None or now is None:
            return before is not now
        old, new = before.telemetry, now.telemetry
        return (old.state, old.valid, old.fault_bits, old.load_permille, old.ref_permille) != (
            new.state, new.valid, new.fault_bits, new.load_permille, new.ref_permille,
        )

    def _on_sample(self, token, sample):
        if token is self.token and not self.switching:
            self.charts.add(sample)

    def _on_event(self, token, event):
        if token is self.token:
            if event.message == f"{self.pending_intent} · Güncel cihaz durumu komuta izin vermiyor":
                self.pending_intent = ""
                self._render_status()
            self._add_event(f"{self.view.source or self.mode.currentData()} · {event.message}", event)

    def _add_event(self, message, event=None):
        stamp = event.time if isinstance(event, Event) else ""
        logger.info(message)
        self.events.addItem(f"{stamp}  {message}" if stamp else message)
        if self.events.count() > 2000:
            self.events.takeItem(0)
        self.events.scrollToBottom()

    def _send(self, command, arg=None):
        if self.session is None or self.switching or not allowed(command, self.view, monotonic()):
            return
        if command != "STOP" and (self.view.pending or self.pending_intent):
            return
        if self.session.submit(command, arg):
            self.pending_intent = command
            self._render_status()

    def _set_range(self):
        self.config.graph_seconds = self.range.currentData()
        self.charts.seconds = self.config.graph_seconds
        self.charts.invalidate()

    def _pause_chart(self, paused):
        self.charts.paused = paused
        self.charts.invalidate()

    def _toggle_csv(self):
        if self.csv_state == "active":
            self.csv_state = "transition"
            self.recorder.stop()
        elif self.csv_state in ("idle", "error"):
            path, _ = QFileDialog.getSaveFileName(self, "CSV kaydı", "telemetri.csv", "CSV (*.csv)")
            if path:
                self.csv_state = "transition"
                self.recorder.start(path)
        self._render_csv()

    def _on_csv(self, state, detail):
        self.csv_state = state
        self.csv_label.setToolTip(detail)
        self._add_event(f"CSV · {detail or 'Kayıt kapatıldı'}")
        self._render_csv()

    def _render_csv(self):
        self.csv_label.setText({"active": "CSV kaydediliyor", "idle": "CSV kapalı",
                                "transition": "CSV bekleniyor", "error": "CSV yazma hatası"}[self.csv_state])
        set_role(self.csv_label, "danger" if self.csv_state == "error" else "muted")
        self.csv_button.setText("Kaydı durdur" if self.csv_state == "active" else "CSV kaydet")
        self.csv_button.setEnabled(self.csv_state != "transition")

    def _tick(self):
        if self.session is not None and not self.session.thread.is_alive():
            self.session = None
            self.switching = False
        self._render_status()
        self.charts.render()

    def _render_status(self, *_):
        real = self.mode.currentData() == Source.REAL
        live = self.session is not None
        now = monotonic()
        view = self.view
        age = None if view.last_valid is None else now - view.last_valid
        sample = view.sample
        has_snapshot = sample is not None and not self.switching and now - sample.received_at < STALE
        fresh = has_snapshot and sample.telemetry.valid and age is not None and age < STALE
        status = "Geçersiz veri" if has_snapshot else "Veri güncel değil" if sample else "Veri bekleniyor"
        source = "Real" if real else "Simülasyon"
        for card in self.cards.values():
            card.update_value(sample.telemetry if fresh else None, source if fresh else status)
        self.link_label.setText("AYRILIYOR" if self.switching else str(view.link))
        set_role(self.link_label, "danger" if view.link == Link.DEGRADED else "accent"
                 if view.link == Link.ONLINE else "muted")
        self.port.setEnabled(real and not live and not self.scanning)
        self.refresh_ports.setEnabled(real and not live and not self.scanning)
        self.connect_button.setText("Ayır" if live else "Bağlan")
        self.connect_button.setEnabled(not self.switching and (live or not real or bool(self.port.currentData())))
        if self.sim_panel.isHidden() != real:
            self.sim_panel.setVisible(not real)
        self.sim_panel.setEnabled(live and not self.switching)
        data = sample.telemetry if has_snapshot else None
        self.device_state.setText(str(data.state) if data else "-")
        set_role(self.device_state, "good" if data and data.state == State.RUNNING and fresh and
                 view.link == Link.ONLINE else "danger" if data and data.fault_bits else "muted")
        self.load_input.show_applied(data.load_permille if data else None)
        self.ref_input.show_applied(data.ref_permille if data else None)
        pending = self.pending_intent or view.pending
        for name, button in self.actions.items():
            button.setEnabled(live and not self.switching and allowed(name, view, now)
                              and (name == "STOP" or not pending))
        for name, controls in (("SET_LOAD", self.load_input), ("SET_REF", self.ref_input)):
            controls.setEnabled(live and not self.switching and not pending and allowed(name, view, now))
        age_text = "-" if age is None else f"{age * 1000:.0f} ms"
        suffix = " · STALE" if age is not None and age >= STALE else ""
        prefix = f"{pending} bekleniyor  ·  " if pending else ""
        self.pending_label.setText(f"{prefix}Son geçerli veri {age_text}{suffix}")
        set_role(self.pending_label, "warn" if pending or suffix else "muted")
        fault_data = sample.telemetry if sample is not None and not self.switching else None
        faults = ""
        if fault_data and fault_data.fault_bits:
            note = "" if has_snapshot else " · son bilinen"
            faults = f"0x{fault_data.fault_bits:08X} · {describe_faults(fault_data.fault_bits)}{note}"
        message = " / ".join(filter(None, (view.problem, faults)))
        message = message or "Hata kodu -"
        if self.fault_label.toPlainText() != message:
            self.fault_label.setPlainText(message)
        set_role(self.fault_label, "danger" if message != "Hata kodu -" else "muted")

    def closeEvent(self, event):
        if not self.shutting_down:
            self.shutting_down = True
            self.timer.stop()
            self.charts.stop_drawing()
            if self.session is not None:
                self.session.disconnect()
                if not self.session.join(1.25):
                    logger.error("Kapanışta haberleşme işçisi zaman sınırını aştı")
            if not self.recorder.close():
                logger.error("Kapanışta CSV işçisi zaman sınırını aştı")
            self.config.width, self.config.height = self.width(), self.height()
            try:
                self.config.save(self.config_path)
            except OSError:
                logger.exception("Ayarlar kaydedilemedi")
        event.accept()







