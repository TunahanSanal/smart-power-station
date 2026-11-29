from decimal import Decimal

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSlider,
    QVBoxLayout, QWidget,
)


def label(text="", role=None):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if role:
        widget.setProperty("role", role)
    return widget


def set_role(widget, role):
    if widget.property("role") != role:
        widget.setProperty("role", role)
        widget.style().unpolish(widget)
        widget.style().polish(widget)


def panel():
    widget = QFrame()
    widget.setProperty("panel", True)
    return widget


def layout_for(widget, layout_type=QVBoxLayout, margin=12, spacing=8):
    layout = layout_type(widget)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)
    return layout


class MetricCard(QFrame):
    def __init__(self, metric):
        super().__init__()
        self.metric = metric
        self.setProperty("panel", True)
        layout = layout_for(self, margin=12, spacing=2)
        layout.addWidget(label(metric.name, "muted"))
        line = QHBoxLayout()
        line.setSpacing(6)
        self.value = label("-", "value")
        self.value.setAccessibleName(metric.name)
        line.addWidget(self.value)
        line.addWidget(label(metric.unit, "accent"), 0, Qt.AlignmentFlag.AlignBottom)
        line.addStretch()
        layout.addLayout(line)
        self.detail = label("Bağlantı bekleniyor", "muted")
        layout.addWidget(self.detail)

    def update_value(self, measurement, status):
        tooltip = ""
        if measurement is None:
            value = "-"
        else:
            scaled = Decimal(getattr(measurement, self.metric.key)) / self.metric.scale
            exact = f"{scaled:.{self.metric.precision}f}"
            if len(exact) > 9:
                value = f"{scaled:.2E}"
                tooltip = f"{exact} {self.metric.unit}"
            else:
                value = exact
        self.value.setText(value)
        if self.value.toolTip() != tooltip:
            self.value.setToolTip(tooltip)
        self.detail.setText(status)


class DutyInput(QWidget):
    apply = pyqtSignal(int)

    def __init__(self, name):
        super().__init__()
        layout = layout_for(self, margin=0, spacing=4)
        heading = QHBoxLayout()
        heading.addWidget(label(name, "section"))
        heading.addStretch()
        self.applied = label("Uygulanan -", "muted")
        heading.addWidget(self.applied)
        layout.addLayout(heading)
        row = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setAccessibleName(f"{name} istenen değer kaydırıcısı")
        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(1)
        self.spin.setRange(0, 100)
        self.spin.setSingleStep(0.1)
        self.spin.setSuffix(" %")
        self.spin.setFixedWidth(78)
        self.spin.setAccessibleName(f"{name} istenen yüzde")
        self.button = QPushButton("Uygula")
        self.button.setAccessibleName(f"{name} uygula")
        self.slider.valueChanged.connect(lambda value: self.spin.setValue(value / 10))
        self.spin.valueChanged.connect(lambda value: self.slider.setValue(round(value * 10)))
        self.button.clicked.connect(self._send)
        row.addWidget(self.slider, 1)
        row.addWidget(self.spin)
        row.addWidget(self.button)
        layout.addLayout(row)

    def _send(self):
        self.spin.interpretText()
        self.apply.emit(self.slider.value())

    def show_applied(self, value):
        self.applied.setText("Uygulanan -" if value is None else f"Uygulanan {value / 10:.1f} %")


