from decimal import Decimal

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSlider,
    QVBoxLayout, QWidget,
)


from .theme import GaugeFace, layout_metrics, size_rule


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
    layout_metrics(layout, spacing=spacing, margins=(margin,) * 4)
    return layout


class ReadoutLine(QHBoxLayout):
    def setGeometry(self, rect):
        super().setGeometry(rect)
        if self.count() < 2:
            return
        labels = [self.itemAt(index).widget() for index in range(2)]
        ascent = max(label.fontMetrics().ascent() for label in labels)
        descent = max(label.fontMetrics().descent() for label in labels)
        baseline = rect.y() + (rect.height() - ascent - descent) // 2 + ascent
        for label in labels:
            label.setGeometry(label.x(), baseline - label.fontMetrics().ascent(),
                              label.width(), label.fontMetrics().height())


class MetricCard(QFrame):
    def __init__(self, metric, theme=None):
        super().__init__()
        self.metric = metric
        self.setProperty("panel", True)
        layout = layout_for(self, margin=0, spacing=2)
        self.gauge = GaugeFace(theme) if theme is not None and metric.key == "avg_mA" else None
        display = layout
        if self.gauge is not None:
            layout.addWidget(self.gauge, 1, Qt.AlignmentFlag.AlignHCenter)
            display = layout_for(self.gauge, margin=0, spacing=2)
            display.setAlignment(Qt.AlignmentFlag.AlignCenter)

        heading = label(metric.name, "muted")
        display.addWidget(heading)
        line = ReadoutLine()
        layout_metrics(line, spacing=6)
        self.value = label("-", "value")
        self.value.setAccessibleName(metric.name)
        line.addWidget(self.value)
        line.addWidget(label(metric.unit, "accent"))
        if self.gauge is None:
            line.addStretch()
        display.addLayout(line)
        self.detail = label("Bağlantı bekleniyor", "muted")
        display.addWidget(self.detail)
        if self.gauge is not None:
            heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.detail.setAlignment(Qt.AlignmentFlag.AlignCenter)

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
        if self.gauge is not None:
            limit = measurement.limit_mA if measurement is not None else 0
            self.gauge.set_fraction(measurement.avg_mA / limit if limit > 0 else 0.0)


class DutyInput(QWidget):
    apply = pyqtSignal(int)

    def __init__(self, name):
        super().__init__()
        layout = layout_for(self, margin=0, spacing=4)
        heading = QHBoxLayout()
        layout_metrics(heading, spacing=6)
        heading.addWidget(label(name, "section"))
        heading.addStretch()
        self.applied = label("Uygulanan -", "muted")
        self.applied.setProperty("tabular", True)
        heading.addWidget(self.applied)
        layout.addLayout(heading)
        row = QHBoxLayout()
        layout_metrics(row, spacing=6)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setAccessibleName(f"{name} istenen değer kaydırıcısı")
        self.spin = QDoubleSpinBox()
        self.spin.setDecimals(1)
        self.spin.setRange(0, 100)
        self.spin.setSingleStep(0.1)
        self.spin.setSuffix(" %")
        size_rule(self.spin, "setFixedWidth", 92)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.spin.setAccessibleName(f"{name} istenen yüzde")
        self.button = QPushButton("Uygula")
        self.button.setProperty("applyKey", True)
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


