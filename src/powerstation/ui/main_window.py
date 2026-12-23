import logging
from importlib.resources import as_file, files
from pathlib import Path
from threading import Thread
from time import perf_counter as monotonic

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QListWidget,
    QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QVBoxLayout, QWidget,
)

from .. import __version__
from ..controller import STALE, Event, Session, View, allowed
from ..logging_csv import Recorder
from ..models import Link, Source, State, describe_faults
from ..serial_transport import SerialTransport, discover_ports
from ..simulator import SimulatorTransport
from .charts import Charts
from .metrics import enabled_metrics
from .theme import (
    BANNER_CONTROL_HEIGHT, BANNER_PORT_WIDTH, FAULT_LINE_HEIGHT, HERO_GROUP_GAP, LOG_SPACING,
    PAGE_PADDING, READOUT_ROW_GAP,
    SIM_FAULT_GAP, SIM_FIELD_GAP, SIM_PANEL_GAP, SIM_PANEL_PADDING,
    Banner, FitToWindow, Switch, apply_theme, bottom_row_stretches,
    colors, layout_metrics, paint_logo,
    size_rule, status_chip, style_logo_badge,
)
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
        root = layout_for(outer, margin=PAGE_PADDING, spacing=16)
        banner = self._connection_panel()
        banner.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        root.addWidget(banner)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        root.addWidget(self.scroll, 1)
        page = QWidget()
        page.setObjectName("page")
        self.scroll.setWidget(page)
        body = layout_for(page, margin=0, spacing=20)
        metrics = enabled_metrics(config)
        self.cards = {metric.key: MetricCard(metric, config.theme) for metric in metrics}
        hero = panel()
        card_row = layout_for(hero, QHBoxLayout, margin=18, spacing=HERO_GROUP_GAP)
        readouts = QVBoxLayout()
        layout_metrics(readouts, spacing=READOUT_ROW_GAP)
        card_row.addStretch()
        for key, card in self.cards.items():
            card.setProperty("insideHero", True)
            if key == "avg_mA":
                card_row.addWidget(card)
            else:
                readouts.addWidget(card)
        card_row.addLayout(readouts)
        card_row.setAlignment(readouts, Qt.AlignmentFlag.AlignVCenter)
        card_row.addStretch()

        main = QHBoxLayout()
        layout_metrics(main, spacing=20)
        main.addWidget(hero, 1)
        main.addWidget(self._chart_panel(metrics), 1)
        body.addLayout(main, 13)
        lower = QHBoxLayout()
        self._bottom_row = lower
        layout_metrics(lower, spacing=20)
        control_panel = self._control_panel()
        event_panel = self._event_panel()
        self.sim_panel = self._simulation_panel()
        lower.addWidget(control_panel)
        lower.addWidget(self.sim_panel)
        lower.addWidget(event_panel)
        self._present_bottom_row(True)
        body.addLayout(lower, 10)
        self.setCentralWidget(outer)

        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.port.currentIndexChanged.connect(self._render_status)
        self.refresh_ports.clicked.connect(self._refresh_ports)
        self.connect_button.clicked.connect(self._toggle_connection)
        self.timer = QTimer(self, interval=125)
        self.timer.timeout.connect(self._tick)
        self.timer.start()
        self._render_status()
        self._fit = FitToWindow(self, root, body, banner)

    def _connection_panel(self):
        widget = Banner(self.config.theme)
        layout = layout_for(widget, QHBoxLayout, margin=22, spacing=16)
        logo = label("ESOGÜ")
        logo.setObjectName("logoPlate")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        style_logo_badge(logo, self.config.theme)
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
            logo._logo_source = pixmap
            paint_logo(logo, 1.0)
        layout.addWidget(logo)
        divider = label()
        divider.setObjectName("esoguHeaderDivider")
        size_rule(divider, "setFixedSize", 1, 72)
        layout.addWidget(divider, 0, Qt.AlignmentFlag.AlignVCenter)
        identity = QVBoxLayout()
        layout_metrics(identity, spacing=2)
        university = label("Eskişehir Osmangazi Üniversitesi Mühendislik-Mimarlık Fakültesi", "muted")
        university.setProperty("eyebrow", True)
        identity.addWidget(university)
        identity.addWidget(label("Smart Power Station", "title"))
        identity.addWidget(label("Elektrik - Elektronik Mühendisliği", "muted"))
        layout.addLayout(identity, 1)
        connection = QVBoxLayout()
        layout_metrics(connection, spacing=4)
        top = QHBoxLayout()
        layout_metrics(top, spacing=6)
        self.link_label = label("Bağlantı Kesildi", "muted")
        self.mode = QComboBox()
        self.mode.setAccessibleName("Bağlantı modu")
        self.mode.addItem("Simülasyon", Source.SIM)
        self.mode.addItem("USB CDC", Source.REAL)
        top.addWidget(self.mode)
        top.addStretch()
        status = status_chip(self.link_label, self.config.theme)
        top.addWidget(status)
        connection.addLayout(top)
        bottom = QHBoxLayout()
        layout_metrics(bottom, spacing=6)
        self.port = QComboBox()
        size_rule(self.port, "setMinimumWidth", BANNER_PORT_WIDTH)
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
        controls = self.mode, self.port, self.refresh_ports, self.connect_button, status
        for control in controls:
            size_rule(control, "setFixedHeight", BANNER_CONTROL_HEIGHT)
        widget.configure_controls(layout, identity, logo, divider, top, bottom, controls)
        self.port.currentIndexChanged.connect(widget.reflow_controls)
        return widget

    def _chart_panel(self, metrics):
        widget = panel()
        widget.setProperty("tone", "navy")
        layout = layout_for(widget, margin=24, spacing=12)
        head = QHBoxLayout()
        layout_metrics(head, spacing=6)
        head.addWidget(label("Canlı Ölçüm", "section"))
        head.addStretch()
        layout.addLayout(head)
        footer = QHBoxLayout()
        layout_metrics(footer, spacing=8)
        footer.addWidget(label("Zaman Penceresi", "muted"))
        self.range = QComboBox()
        self.range.setAccessibleName("Grafik Zaman Penceresi")
        for seconds in (10, 30, 60):
            self.range.addItem(f"{seconds} s", seconds)
        self.range.setCurrentIndex(self.range.findData(self.config.graph_seconds))
        self.range.currentIndexChanged.connect(self._set_range)
        self.pause = Switch("Duraklat", self.config.theme, navy=True)
        self.pause.setToolTip("Yalnızca grafik çizimi durur. Haberleşme ve CSV kaydı sürer.")
        self.pause.toggled.connect(self._pause_chart)
        footer.addWidget(self.range)
        footer.addStretch()
        footer.addWidget(self.pause)
        layout.addLayout(footer)
        self.charts = Charts(metrics, colors(self.config.theme), self.config.graph_seconds)
        layout.insertWidget(1, self.charts, 1)
        return widget

    def _control_panel(self):
        widget = panel()
        widget.setProperty("tone", "navy")
        layout = layout_for(widget, margin=20, spacing=14)
        head = QHBoxLayout()
        layout_metrics(head, spacing=6)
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
        layout.addStretch()
        row = QHBoxLayout()
        self._command_row = row
        layout_metrics(row, spacing=6)
        self.actions = {}
        for command in ("ARM", "START", "CLEAR", "STOP"):
            button = QPushButton(command)
            button.setProperty("commandKey", True)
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
        self.pending_label.setProperty("tabular", True)
        layout.addWidget(self.pending_label)
        return widget

    def _event_panel(self):
        widget = panel()
        layout = layout_for(widget, margin=20, spacing=LOG_SPACING)
        top = QHBoxLayout()
        layout_metrics(top, spacing=6)
        top.addWidget(label("Olay günlüğü", "section"))
        top.addStretch()
        self.csv_label = label("CSV kapalı", "muted")
        self.csv_button = QPushButton("CSV kaydet")
        self.csv_button.clicked.connect(self._toggle_csv)
        top.addWidget(self.csv_button)
        layout.addLayout(top)
        self.fault_label = QPlainTextEdit("Hata kodu -")
        self.fault_label.setReadOnly(True)
        size_rule(self.fault_label, "setFixedHeight", FAULT_LINE_HEIGHT)
        self.fault_label.setAccessibleName("Cihaz hata kodu ve açıklaması")
        layout.addWidget(self.fault_label)
        self.events = QListWidget()
        self.events.setUniformItemSizes(True)
        size_rule(self.events, "setMinimumHeight", 48)
        self.events.setAccessibleName("Zaman damgalı olay günlüğü")
        layout.addWidget(self.events, 1)
        self.version = label(f"Uygulama {__version__}  ·  Protokol SPS v1", "muted")
        footer = QVBoxLayout()
        layout_metrics(footer, spacing=3)
        footer.addWidget(self.csv_label)
        footer.addWidget(self.version)
        layout.addLayout(footer)
        return widget

    def _simulation_panel(self):
        widget = panel()
        layout = layout_for(widget, margin=SIM_PANEL_PADDING, spacing=SIM_PANEL_GAP)
        layout.addWidget(label("Simülasyon · İdeal model", "section"))
        fields = QGridLayout()
        layout_metrics(fields, spacing=SIM_FIELD_GAP)
        for i, (name, text) in enumerate((
            ("stop", "Fiziksel stop"), ("local", "Yerel mod"),
            ("stale", "Sensör kesintisi"), ("overcurrent", "Aşırı akım"),
        )):
            checkbox = Switch(text, self.config.theme)
            checkbox.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            checkbox.setProperty("settingRow", True)
            checkbox.toggled.connect(lambda value, key=name: self._inject(key, value))
            fields.addWidget(checkbox, i, 0, 1, 2)
        fields.addWidget(label("Pot limiti", "muted"), 4, 0)
        self.sim_limit = QSpinBox()
        self.sim_limit.setRange(0, 250)
        self.sim_limit.setValue(250)
        self.sim_limit.setSuffix(" mA")
        self.sim_limit.setAccessibleName("Simülasyon pot akım limiti")
        self.sim_limit.valueChanged.connect(lambda value: self._inject("limit", value))
        self.sim_limit.setAlignment(Qt.AlignmentFlag.AlignRight)
        fields.addWidget(self.sim_limit, 4, 1)
        fields.addWidget(label("Cevap gecikmesi", "muted"), 5, 0)
        sim_delay = QSpinBox()
        sim_delay.setRange(0, 1000)
        sim_delay.setSuffix(" ms")
        sim_delay.setAccessibleName("Simülasyon cevap gecikmesi")
        sim_delay.valueChanged.connect(lambda value: self._inject("delay", value / 1000))
        sim_delay.setAlignment(Qt.AlignmentFlag.AlignRight)
        fields.addWidget(sim_delay, 5, 1)
        self.sim_delay = sim_delay
        layout.addLayout(fields)
        row = QGridLayout()
        layout_metrics(row, spacing=SIM_FAULT_GAP)
        for index, (name, text) in enumerate((
            ("unplug", "Kopar"), ("timeout", "Timeout"),
            ("malformed", "Bozuk paket"), ("duplicate", "Yinelenen"),
        )):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, key=name: self._inject(key, True))
            row.addWidget(button, index // 2, index % 2)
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
            self._present_bottom_row(not real)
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

    def _present_bottom_row(self, simulation_visible):
        for column, stretch in enumerate(bottom_row_stretches(simulation_visible)):
            self._bottom_row.setStretch(column, stretch)
        for index in range(self._command_row.count()):
            stretch = (2 if index == 3 else 1) if simulation_visible else (13 if index == 3 else 10)
            self._command_row.setStretch(index, stretch)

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







