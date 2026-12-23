from functools import lru_cache
from importlib.resources import as_file, files
from math import ceil, floor, hypot
from pathlib import Path

from matplotlib.font_manager import FontProperties
from PyQt6.QtCore import QEvent, QObject, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QCheckBox, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QStyle, QStyleOptionButton, QWidget


BRAND = {
    "navy": "#011588", "navy_control": "#0E1F9E",
    "navy_control_hover": "#1E31B8", "navy_line": "#2A3CBA",
    "turquoise": "#17CAD3", "turquoise_soft": "#8FE6EB",
    "ground": "#E9EEF9", "card": "#FFFFFF", "ink": "#0A1252",
    "ink_muted": "#4A5688", "on_navy": "#FFFFFF",
    "on_navy_muted": "#C6D0FA", "on_navy_faint": "#A9B8F5",
    "divider": "#DCE5F7", "pill_hover": "#CBD8F2", "track": "#C5D3F0",
    "success": "#5BD38D", "danger": "#E5484D", "danger_ink": "#A42638",
    "danger_hover": "#C93542", "danger_pressed": "#AC2836", "warning": "#FFCF80",
    "disabled_light": "#E9EEF8", "disabled_navy": "#16268E",
}

UI_FONTS = "'Inter Tight', 'Inter', 'Segoe UI Variable', 'Segoe UI', 'DejaVu Sans', sans-serif"
MONO_FONTS = "'DM Mono', 'Cascadia Mono', 'Consolas', 'DejaVu Sans Mono', monospace"
FONT_FILES = ("InterTight.ttf", "DMMono-Regular.ttf", "DMMono-Medium.ttf")
AUTO_FIT = True
MIN_UI_SCALE = 0.60
MAX_UI_SCALE = 1.60
SCALE_STEP = 0.02
FIT_DELAY_MS = 80
PAGE_PADDING = 20
MONO_FONT_MIN = 11
BODY_FONT_MIN = 12
BUTTON_FONT_MIN = 13
HERO_GROUP_GAP = 24
READOUT_ROW_GAP = 5
GAUGE_HEIGHT_RATIO = 0.62
GAUGE_TEXT_CLEARANCE = 3
LOG_SPACING = 8
LOG_SCROLLBAR_WIDTH = 6
FAULT_LINE_HEIGHT = 32
BANNER_CONTROL_HEIGHT = 44
BANNER_PORT_WIDTH = 150
BANNER_PORT_TEXT_INSET = 72
DISABLED_KEY_OPACITY = 0.45
SIM_PANEL_PADDING = 18
SIM_PANEL_GAP = 7
SIM_FIELD_GAP = 4
SIM_FAULT_GAP = 6
PLOT_LEGEND_STRIP = 28
PLOT_HEADROOM = 0.12
PLOT_AXIS_FOOTER = 47
PLOT_PREFERRED_HEIGHT = 270


def fit_scale(available_height, natural_height):
    """Round down to the nearest fit step to leave room for pixel rounding."""
    units = floor(available_height / (natural_height * SCALE_STEP))
    return min(MAX_UI_SCALE, max(MIN_UI_SCALE, round(units * SCALE_STEP, 2)))


def scaled_pixel(value, s):
    if not value:
        return 0
    return max(1, round(value * s)) if value > 0 else min(-1, round(value * s))


def ui_scale(widget):
    return getattr(widget.window(), "_ui_scale", 1.0)


def bottom_row_stretches(simulation_visible):
    return 1, int(simulation_visible), 1


def layout_metrics(layout, *, spacing, margins=None):
    layout.setProperty("fitSpacing", spacing)
    layout.setSpacing(spacing)
    if margins is not None:
        layout.setProperty("fitMargins", list(margins))
        layout.setContentsMargins(*margins)


def size_rule(widget, setter, *dimensions):
    if not hasattr(widget, "_fit_sizes"):
        widget._fit_sizes = {}
    widget._fit_sizes[setter] = dimensions
    getattr(widget, setter)(*dimensions)


class FitToWindow(QObject):
    """Scale the presentation without writing to the top-level geometry."""

    def __init__(self, window, root, body, banner):
        super().__init__(window)
        self._window = window
        self._root, self._body, self._banner = root, body, banner
        self._window_handle = None
        self._screen = None
        self._applying = False
        self._timer = QTimer(self, interval=FIT_DELAY_MS, singleShot=True)
        self._timer.timeout.connect(self._fit)
        window._ui_scale = 1.0
        window.ensurePolished()
        use_tabular_figures(window)
        self._font_key = window.font().key()
        self._natural_height = self._measure()
        window.installEventFilter(self)

    def _measure(self):
        margins = self._root.contentsMargins()
        self._body.invalidate()
        return (margins.top() + margins.bottom() + self._root.spacing()
                + self._banner.sizeHint().height() + self._body.sizeHint().height())

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QEvent.Type.Show and self._window_handle is None:
            self._window_handle = self._window.windowHandle()
            if self._window_handle is not None:
                self._window_handle.screenChanged.connect(self._screen_changed)
                self._screen_changed(self._window_handle.screen())
        if kind in (QEvent.Type.Show, QEvent.Type.Resize, QEvent.Type.WindowStateChange,
                    QEvent.Type.FontChange, QEvent.Type.ApplicationFontChange,
                    QEvent.Type.DevicePixelRatioChange):
            self._schedule()
        return super().eventFilter(watched, event)

    def _screen_changed(self, screen):
        if self._screen is not None:
            try:
                self._screen.logicalDotsPerInchChanged.disconnect(self._schedule)
            except (RuntimeError, TypeError):
                pass
        self._screen = screen
        if screen is not None:
            screen.logicalDotsPerInchChanged.connect(self._schedule)
        self._schedule()

    def _schedule(self, *_):
        if AUTO_FIT and not self._applying:
            self._timer.start()

    def _fit(self):
        window = self._window
        if not window.isVisible() or window.isMinimized():
            return
        font_key = window.font().key()
        remeasure = font_key != self._font_key
        available = window.centralWidget().height()
        target = fit_scale(available, self._natural_height)
        if not remeasure and target == window._ui_scale:
            return
        self._applying = True
        window.setUpdatesEnabled(False)
        try:
            if remeasure:
                self._font_key = font_key
                self._apply(1.0)
                self._natural_height = self._measure()
                target = fit_scale(available, self._natural_height)
            if target != window._ui_scale:
                self._apply(target)
        finally:
            window.setUpdatesEnabled(True)
            self._applying = False

    def _apply(self, s):
        window = self._window
        window._ui_scale = s
        apply_theme(window, window.config.theme, s)
        use_tabular_figures(window)
        for item in window.findChildren(QObject):
            spacing = item.property("fitSpacing")
            if spacing is not None:
                # Round whitespace down so nested layouts do not accumulate
                # fractional pixels in the scroll area's minimum height.
                item.setSpacing(floor(spacing * s))
                margins = item.property("fitMargins")
                if margins is not None:
                    item.setContentsMargins(*(floor(value * s) for value in margins))
            for setter, dimensions in getattr(item, "_fit_sizes", {}).items():
                getattr(item, setter)(*(scaled_pixel(value, s) for value in dimensions))
        logo = window.findChild(QWidget, "logoPlate")
        if logo is not None:
            paint_logo(logo, s)
        fault = window.fault_label
        fault.document().setDocumentMargin(4 * s)
        inset = fault.document().documentMargin() + fault.frameWidth() + scaled_pixel(2, s)
        one_line = fault.fontMetrics().height() + 2 * inset
        fault.setFixedHeight(max(fault.height(), ceil(one_line)))
        for input_control in (window.load_input, window.ref_input):
            spin = input_control.spin
            spin.setFixedWidth(max(spin.width(), spin.minimumSizeHint().width()))
        window.charts.apply_presentation_scale(s)
        self._banner.reflow_controls()
        self._body.invalidate()
        self._root.invalidate()


def _font_asset(filename):
    bundled = files("powerstation.assets").joinpath("fonts", filename)
    if bundled.is_file():
        return bundled
    return Path(__file__).resolve().parents[3] / "assets" / "fonts" / filename


@lru_cache(maxsize=1)
def load_theme_fonts():
    for filename in FONT_FILES:
        asset = _font_asset(filename)
        if asset.is_file():
            with as_file(asset) as path:
                QFontDatabase.addApplicationFont(str(path))



def colors(theme):
    ground = BRAND["ground"] if theme != "light" else "#F2F5FB"
    return BRAND | {
        "ground": ground, "panel": BRAND["navy"], "plot": BRAND["navy"],
        "edge": BRAND["navy_line"], "fg": BRAND["on_navy"],
        "muted": BRAND["on_navy_faint"], "accent": BRAND["turquoise"],
    }


def use_tabular_figures(window):
    tag = QFont.Tag.fromString("tnum")
    has_inter = "Inter Tight" in QFontDatabase.families()
    for value in window.findChildren(QLabel):
        if value.property("role") == "value":
            font = value.font()
            if has_inter:
                font.setFeature(tag, 1)
            else:
                font.setFamilies(["DM Mono", "Cascadia Mono", "Consolas", "DejaVu Sans Mono"])
            value.setFont(font)


def apply_theme(window, theme, s=1.0):
    def px(value):
        return f"{scaled_pixel(value, s)}px"

    def font(value, minimum=BODY_FONT_MIN):
        return f"{max(minimum, scaled_pixel(value, s))}px"

    # Qt drops a corner radius if the pair of radii exceeds the rounded size.
    logo_radius = scaled_pixel(104, s) // 2
    pill_radius = min(scaled_pixel(22, s), scaled_pixel(40, s) // 2 + scaled_pixel(2, s))
    thumb_radius = min(scaled_pixel(15, s), scaled_pixel(28, s) // 2 + scaled_pixel(1, s))
    load_theme_fonts()
    c = colors(theme)
    disabled_alpha = round(255 * DISABLED_KEY_OPACITY)
    disabled_stop = QColor(c["danger_hover"])
    disabled_command = QColor(c["navy_control"])
    icons = files("powerstation.assets")
    down = icons.joinpath("sps-style-down.png").as_posix()
    up = icons.joinpath("sps-style-up.png").as_posix()

    palette = QPalette()
    for role, key in (
        (QPalette.ColorRole.Window, "ground"), (QPalette.ColorRole.WindowText, "ink"),
        (QPalette.ColorRole.Base, "card"), (QPalette.ColorRole.Text, "ink"),
        (QPalette.ColorRole.Button, "divider"), (QPalette.ColorRole.ButtonText, "ink"),
        (QPalette.ColorRole.Highlight, "navy"), (QPalette.ColorRole.HighlightedText, "on_navy"),
        (QPalette.ColorRole.PlaceholderText, "ink_muted"),
    ):
        palette.setColor(role, QColor(c[key]))
    window.setPalette(palette)
    window.setStyleSheet(f"""
        QMainWindow, QWidget#page, QScrollArea {{
            background: {c['ground']}; border: 0;
        }}
        QLabel, QPushButton, QComboBox, QAbstractSpinBox, QCheckBox,
        QTabBar, QListWidget, QPlainTextEdit, QAbstractItemView, QToolTip {{
            color: {c['ink']}; font-family: {UI_FONTS}; font-size: {font(15)};
        }}
        QLabel[role="muted"] {{ color: {c['ink_muted']}; font-size: {font(13)}; }}
        QLabel[role="value"] {{ font-size: {font(42)}; font-weight: 300; }}
        QLabel[tabular="true"] {{ font-family: {MONO_FONTS}; }}
        QLabel[role="accent"] {{ color: {c['navy']}; font-size: {font(15)}; }}
        QLabel[role="title"] {{ font-size: {font(44)}; font-weight: 300; }}
        QLabel[role="section"] {{ font-size: {font(20)}; font-weight: 500; }}
        QLabel[role="danger"] {{ color: {c['danger_ink']}; }}
        QLabel[role="good"] {{ color: {c['navy']}; font-weight: 500; }}
        QLabel[role="warn"] {{ color: {c['danger_ink']}; }}
        QFrame[panel="true"] {{
            background: {c['card']}; border: 0; border-radius: {px(36)};
        }}
        MetricCard[insideHero="true"] {{ background: transparent; }}
        GaugeFace QLabel[role="value"] {{ font-size: {font(78)}; font-weight: 200; }}
        GaugeFace QLabel[role="muted"] {{ font-family: {MONO_FONTS}; font-size: {font(11, MONO_FONT_MIN)}; }}
        MetricCard QLabel[role="muted"] {{ font-family: {MONO_FONTS}; font-size: {font(11, MONO_FONT_MIN)}; }}
        MetricCard QLabel[role="accent"] {{ color: {c['ink_muted']}; font-size: {font(16)}; }}
        QWidget[tone="navy"] {{
            background: {c['navy']}; border: 0; border-radius: {px(36)};
        }}
        QWidget#esoguBanner {{ background: transparent; }}
        QLabel#logoPlate {{
            background: {c['card']}; color: {c['navy']}; border: {px(4)} solid {c['turquoise']};
            border-radius: {logo_radius}px; padding: {px(2)}; font-weight: 600;
        }}
        QLabel#esoguHeaderDivider {{ background: {c['navy_line']}; }}
        QWidget[tone="navy"] QLabel[eyebrow="true"] {{
            color: {c['turquoise_soft']}; font-family: {MONO_FONTS}; font-size: {font(11, MONO_FONT_MIN)};
        }}
        QFrame#esoguLinkStatus {{
            background: {c['navy_control']}; border-radius: {scaled_pixel(BANNER_CONTROL_HEIGHT, s) // 2}px;
        }}
        QWidget[tone="navy"] QFrame#esoguLinkStatus QLabel {{
            color: {c['on_navy']}; font-family: {MONO_FONTS}; font-size: {font(13, MONO_FONT_MIN)};
        }}
        QWidget[tone="navy"] QLabel {{ color: {c['on_navy']}; }}
        QWidget[tone="navy"] QLabel[role="muted"] {{ color: {c['on_navy_faint']}; }}
        QWidget[tone="navy"] QLabel[role="accent"] {{ color: {c['turquoise_soft']}; }}
        QWidget[tone="navy"] QLabel[role="danger"] {{ color: #FFB6BB; }}
        QWidget[tone="navy"] QLabel[role="good"] {{ color: {c['success']}; }}
        QWidget[tone="navy"] QLabel[role="warn"] {{ color: {c['warning']}; }}

        QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {{
            min-height: {px(40)}; border: {px(2)} solid transparent; border-radius: {pill_radius}px;
            background: {c['divider']}; color: {c['ink']};
        }}
        QPushButton {{ font-size: {font(14, BUTTON_FONT_MIN)}; font-weight: 500; padding: 0 {px(12)}; }}
        QComboBox {{ font-size: {font(15, BUTTON_FONT_MIN)}; padding: 0 {px(24)} 0 {px(12)}; }}
        QWidget#esoguBanner QPushButton, QWidget#esoguBanner QComboBox {{ min-height: 0; }}
        QSpinBox, QDoubleSpinBox {{
            background: {c['ground']}; border-radius: {px(14)}; padding-left: {px(7)};
            font-family: {MONO_FONTS}; font-size: {font(13)};
        }}
        QAbstractSpinBox QLineEdit {{ background: transparent; border: 0; }}
        QPushButton:hover:enabled, QComboBox:hover:enabled, QAbstractSpinBox:hover:enabled,
        QPushButton:pressed:enabled, QComboBox:on {{
            background: {c['pill_hover']};
        }}
        QPushButton:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {{
            background: {c['disabled_light']}; color: {c['ink_muted']};
        }}
        QWidget[tone="navy"] QPushButton, QWidget[tone="navy"] QComboBox,
        QWidget[tone="navy"] QAbstractSpinBox {{
            background: {c['navy_control']}; color: {c['on_navy']};
        }}
        QWidget[tone="navy"] QPushButton:hover:enabled,
        QWidget[tone="navy"] QComboBox:hover:enabled,
        QWidget[tone="navy"] QAbstractSpinBox:hover:enabled,
        QWidget[tone="navy"] QPushButton:pressed:enabled, QWidget[tone="navy"] QComboBox:on {{
            background: {c['navy_control_hover']};
        }}
        QWidget[tone="navy"] QPushButton:disabled, QWidget[tone="navy"] QComboBox:disabled,
        QWidget[tone="navy"] QAbstractSpinBox:disabled {{
            background: {c['disabled_navy']}; color: {c['on_navy_faint']};
        }}
        QWidget[tone="navy"] QComboBox QAbstractItemView {{
            background: {c['navy_control']}; color: {c['on_navy']};
            selection-background-color: {c['navy_control_hover']};
        }}
        QPushButton#Connect:enabled {{
            background: {c['turquoise']}; color: {c['navy']}; font-weight: 600;
        }}
        QPushButton#Connect:hover:enabled {{ background: {c['turquoise_soft']}; }}
        QPushButton[commandKey="true"] {{
            min-height: {px(52)}; border-radius: {px(18)};
            font-family: {MONO_FONTS}; font-size: {font(13, BUTTON_FONT_MIN)};
        }}
        QWidget[tone="navy"] QPushButton[commandKey="true"]:disabled {{
            background: rgba({disabled_command.red()}, {disabled_command.green()}, {disabled_command.blue()}, {disabled_alpha});
            color: {c['on_navy_faint']};
        }}
        QWidget[tone="navy"] QPushButton#stop:disabled {{
            background: rgba({disabled_stop.red()}, {disabled_stop.green()}, {disabled_stop.blue()}, {disabled_alpha});
        }}
        QWidget[tone="navy"] QPushButton[applyKey="true"]:enabled {{
            color: {c['turquoise']}; border-radius: {px(14)};
        }}
        QWidget[tone="navy"] QPushButton#stop:enabled {{
            background: {c['danger_hover']}; color: white; border-color: {c['danger']};
            font-weight: 600;
        }}
        QWidget[tone="navy"] QPushButton#stop:hover:enabled {{
            background: {c['danger_pressed']};
        }}
        QWidget[tone="navy"] QPushButton#stop:pressed:enabled {{
            background: {c['danger_ink']};
        }}

        QComboBox::drop-down {{
            subcontrol-origin: border; subcontrol-position: top right; width: {px(22)};
            background: transparent; border: 0;
        }}
        QComboBox::down-arrow {{ image: url("{down}"); width: {px(12)}; height: {px(12)}; }}
        QComboBox::down-arrow:on {{ image: url("{up}"); }}
        QComboBox QAbstractItemView {{
            border: {px(1)} solid {c['divider']}; border-radius: {px(12)};
            background: {c['card']}; selection-background-color: {c['divider']};
            selection-color: {c['ink']}; padding: {px(4)};
        }}
        QComboBox QAbstractItemView::item {{ min-height: {px(36)}; padding: {px(4)} {px(10)}; }}
        QSpinBox::up-button, QDoubleSpinBox::up-button,
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-origin: border; width: {px(18)}; height: {px(19)}; margin-right: {px(3)};
            background: transparent; border: 0;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button {{
            subcontrol-position: top right; margin-top: {px(2)};
        }}
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-position: bottom right; margin-bottom: {px(2)};
        }}
        QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{up}"); width: {px(10)}; height: {px(10)}; }}
        QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{down}"); width: {px(10)}; height: {px(10)}; }}

        QCheckBox {{ min-height: {px(40)}; spacing: {px(9)}; border: {px(2)} solid transparent; border-radius: {px(12)}; }}
        QCheckBox::indicator {{ width: {px(52)}; height: {px(32)}; background: transparent; }}
        QWidget[tone="navy"] QCheckBox {{ color: {c['on_navy']}; }}
        QCheckBox[settingRow="true"] {{
            border-bottom-color: {c['divider']}; border-radius: 0;
        }}
        QCheckBox:disabled {{ color: {c['ink_muted']}; }}
        QSlider {{ min-height: {px(40)}; border: {px(2)} solid transparent; border-radius: {px(10)}; }}
        QSlider::groove:horizontal {{ height: {px(10)}; background: {c['track']}; border-radius: {px(5)}; }}
        QWidget[tone="navy"] QSlider::groove:horizontal {{ background: {c['navy_line']}; }}
        QSlider::sub-page:horizontal {{ background: {c['turquoise']}; border-radius: {px(5)}; }}
        QSlider::handle:horizontal {{
            background: {c['card']}; border: {px(1)} solid {c['navy_line']};
            width: {px(28)}; margin: {px(-10)} 0; border-radius: {thumb_radius}px;
        }}
        QSlider::handle:horizontal:disabled {{ background: {c['on_navy_faint']}; }}
        QSlider::sub-page:horizontal:disabled {{ background: {c['navy_line']}; }}

        QTabWidget::pane, Plot {{ background: {c['navy']}; border: 0; }}
        QTabBar {{ background: {c['navy_control']}; border-radius: {px(19)}; }}
        QTabBar::tab {{
            background: transparent; color: {c['on_navy_muted']};
            border: {px(2)} solid transparent; border-radius: {px(17)};
            min-height: {px(34)}; padding: 0 {px(8)}; margin: {px(2)}; font-size: {font(13, BUTTON_FONT_MIN)};
        }}
        QTabBar::tab:selected {{ color: {c['navy']}; background: {c['card']}; }}
        QTabBar::tab:!selected:hover {{ background: {c['navy_control_hover']}; }}

        QPlainTextEdit, QListWidget {{
            background: transparent; border: {px(2)} solid transparent; border-radius: {px(10)};
            font-family: {MONO_FONTS}; font-size: {font(13)};
        }}
        QPlainTextEdit {{ color: {c['ink_muted']}; }}
        QPlainTextEdit[role="danger"] {{ color: {c['danger_ink']}; }}
        QListWidget::item {{ padding: {px(4)} {px(3)}; }}
        QListWidget::item:selected {{ background: {c['divider']}; color: {c['ink']}; }}
        QScrollBar:vertical {{ width: {px(8)}; background: transparent; margin: 0; }}
        QListWidget QScrollBar:vertical {{ width: {px(LOG_SCROLLBAR_WIDTH)}; }}
        QScrollBar::handle:vertical {{ background: {c['track']}; border-radius: {px(4)}; min-height: {px(32)}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        QToolTip {{ background: {c['navy_control']}; color: {c['on_navy']}; padding: {px(6)}; border: 0; }}

        QPushButton:focus:enabled, QComboBox:focus:enabled, QAbstractSpinBox:focus:enabled,
        QListWidget:focus, QSlider:focus:enabled, QCheckBox:focus:enabled,
        QPlainTextEdit:focus {{ border-color: {c['navy']}; }}
        QWidget[tone="navy"] QPushButton:focus:enabled, QWidget[tone="navy"] QComboBox:focus:enabled,
        QWidget[tone="navy"] QAbstractSpinBox:focus:enabled, QWidget[tone="navy"] QSlider:focus:enabled,
        QWidget[tone="navy"] QCheckBox:focus:enabled, QTabBar::tab:focus {{
            border-color: {c['turquoise']};
        }}
        QPushButton#Connect:focus:enabled {{ border-color: {c['on_navy']}; }}
        QComboBox:focus:enabled {{ border-color: {c['turquoise']}; }}
        QWidget[tone="navy"] QPushButton#stop:focus:enabled {{ border-color: {c['on_navy']}; }}
    """)

class Switch(QCheckBox):
    """Draw an on/off track over the native checkbox indicator."""

    def __init__(self, text, theme, *, navy=False):
        super().__init__(text)
        self._palette = colors(theme)
        self._navy = navy

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        track = QRectF(self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self))
        c = self._palette
        checked = self.isChecked()
        if self._navy:
            fill = c["turquoise"] if checked else c["navy_line"]
        else:
            fill = c["navy"] if checked else c["track"]

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setOpacity(1 if self.isEnabled() else 0.55)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(fill))
            painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)
            inset = 3 * ui_scale(self)
            diameter = track.height() - 2 * inset
            left = track.right() - diameter - inset if checked else track.left() + inset
            painter.setBrush(QColor(c["card"]))
            painter.drawEllipse(QRectF(left, track.top() + inset, diameter, diameter))

class Banner(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.setObjectName("esoguBanner")
        self.setProperty("tone", "navy")
        self._palette = colors(theme)
        self._control_layouts = None
        self._inline = False

    def configure_controls(self, layout, identity, logo, divider, top, bottom, controls):
        self._control_layouts = layout, identity, logo, divider, top, bottom, controls

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow_controls()

    def reflow_controls(self):
        if self._control_layouts is None:
            return
        layout, identity, logo, divider, top, bottom, controls = self._control_layouts
        mode, port, refresh, connect, status = controls
        s = ui_scale(self)
        port_base = max(scaled_pixel(BANNER_PORT_WIDTH, s), port.minimumSizeHint().width())
        width = port_base + sum(max(item.minimumWidth(), item.minimumSizeHint().width())
                                for item in controls if item is not port)
        margins = layout.contentsMargins()
        required = (width + top.spacing() * (len(controls) - 1) + identity.minimumSize().width()
                    + logo.width() + divider.width() + layout.spacing() * (layout.count() - 1)
                    + margins.left() + margins.right())
        inline = self.width() >= required
        available = max(0, self.width() - required)
        desired = port.fontMetrics().horizontalAdvance(port.currentText()) + scaled_pixel(BANNER_PORT_TEXT_INSET, s)
        port.setMinimumWidth(min(port_base + available, max(port_base, desired)) if inline else port_base)
        if inline == self._inline:
            return
        self._inline = inline
        for row in (top, bottom):
            while row.count():
                row.takeAt(0)
        if inline:
            for control in controls:
                top.addWidget(control)
        else:
            top.addWidget(mode)
            top.addStretch()
            top.addWidget(status)
            bottom.addWidget(port, 1)
            bottom.addWidget(refresh)
            bottom.addWidget(connect)

    def paintEvent(self, event):
        c = self._palette
        frame = QRectF(self.rect())
        outline = QPainterPath()
        s = ui_scale(self)
        outline.addRoundedRect(frame, 36 * s, 36 * s)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(outline, QColor(c["navy"]))
            painter.setClipPath(outline)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for radius, color, alpha in ((250, "navy_line", 170), (190, "navy_line", 150), (130, "turquoise", 80)):
                radius *= s
                stroke = QColor(c[color])
                stroke.setAlpha(alpha)
                painter.setPen(QPen(stroke, 1.5 * s))
                painter.drawEllipse(QRectF(frame.right() - radius - 90 * s, -radius - 70 * s, 2 * radius, 2 * radius))
            painter.fillRect(QRectF(0, frame.height() - 6 * s, frame.width(), 6 * s), QColor(c["turquoise"]))


class StatusDot(QWidget):
    def __init__(self, label, theme):
        super().__init__()
        self._label = label
        self._palette = colors(theme)
        size_rule(self, "setFixedSize", 9, 9)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        label.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.DynamicPropertyChange and event.propertyName() == b"role":
            self.update()
        return super().eventFilter(watched, event)

    def paintEvent(self, event):
        c = self._palette
        state = {"accent": "success", "danger": "danger"}.get(self._label.property("role"), "on_navy_faint")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(c[state]))
            painter.drawEllipse(QRectF(self.rect()))


def status_chip(label, theme):
    chip = QFrame()
    chip.setObjectName("esoguLinkStatus")
    layout = QHBoxLayout(chip)
    layout_metrics(layout, spacing=7, margins=(12, 0, 12, 0))
    layout.addWidget(StatusDot(label, theme))
    layout.addWidget(label)
    return chip


def style_logo_badge(logo, theme):
    size_rule(logo, "setFixedSize", 104, 104)
    shadow = QGraphicsDropShadowEffect(logo)
    tint = QColor(colors(theme)["ink"])
    tint.setAlpha(115)
    shadow.setColor(tint)
    shadow.setBlurRadius(25)
    shadow.setOffset(0, 7)
    logo.setGraphicsEffect(shadow)


def paint_logo(logo, s):
    logo.graphicsEffect().setBlurRadius(25 * s)
    logo.graphicsEffect().setOffset(0, 7 * s)
    if hasattr(logo, "_logo_source"):
        logo.setPixmap(round_logo(logo._logo_source, s))


def round_logo(pixmap, s):
    # A supersampled source keeps the mask sharp when Qt maps it to the screen.
    size = 2 * scaled_pixel(92, s)
    result = QPixmap(size, size)
    result.fill(Qt.GlobalColor.transparent)
    scaled = pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
    mask = QPainterPath()
    mask.addEllipse(QRectF(0, 0, size, size))
    with QPainter(result) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipPath(mask)
        painter.drawPixmap((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    result.setDevicePixelRatio(2)
    return result


class GaugeFace(QWidget):
    """Read-only presentation of the current-to-limit ratio."""

    def __init__(self, theme):
        super().__init__()
        self._palette = colors(theme)
        self._fraction = 0.0
        size_rule(self, "setMinimumSize", 224, 224)
        size_rule(self, "setMaximumSize", 340, 340)

    def sizeHint(self):
        size = scaled_pixel(320, ui_scale(self))
        return QSize(size, size)

    def set_fraction(self, ratio):
        fraction = max(0.0, min(ratio, 1.0))
        if fraction != self._fraction:
            self._fraction = fraction
            self.update()

    def paintEvent(self, event):
        c = self._palette
        center = QRectF(self.rect()).center()
        s = ui_scale(self)
        text_radius = 0
        for label in self.findChildren(QLabel):
            metrics = label.fontMetrics()
            width = metrics.horizontalAdvance(label.text())
            text_center = label.x() + (label.width() if label.alignment() & Qt.AlignmentFlag.AlignHCenter else width) / 2
            dx = abs(text_center - center.x()) + width / 2
            dy = abs(label.geometry().center().y() - center.y()) + metrics.height() / 2
            text_radius = max(text_radius, hypot(dx, dy))
        card = self.parentWidget() or self
        preferred = card.height() * GAUGE_HEIGHT_RATIO
        text_safe = (text_radius + GAUGE_TEXT_CLEARANCE * s) / ((.74 - .063) / 2)
        diameter = min(self.width(), self.height(), max(preferred, text_safe))
        ticks = QRectF(center.x() - diameter * .45, center.y() - diameter * .45, diameter * .9, diameter * .9)
        ring = QRectF(center.x() - diameter * .37, center.y() - diameter * .37, diameter * .74, diameter * .74)
        thickness = diameter * .063
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            dot = QPen(QColor(c["track"]), 2 * ui_scale(self), Qt.PenStyle.CustomDashLine)
            dot.setDashPattern([1, 4])
            painter.setPen(dot)
            painter.drawEllipse(ticks)
            painter.setPen(QPen(QColor(c["divider"]), thickness))
            painter.drawEllipse(ring)
            if self._fraction:
                painter.setPen(QPen(QColor(c["turquoise"]), thickness, Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap))
                painter.drawArc(ring, 90 * 16, -round(360 * 16 * self._fraction))


def style_plot_axes(axis, c, s=1.0):
    """Style static Matplotlib artists without changing scaling or navigation."""
    dm_mono = _font_asset("DMMono-Regular.ttf")
    logical_dpi = axis.figure.dpi / axis.figure.canvas.device_pixel_ratio
    points = max(8.25 * s, MONO_FONT_MIN * 72 / logical_dpi)
    if isinstance(dm_mono, Path) and dm_mono.is_file():
        font = FontProperties(fname=str(dm_mono), size=points)
    else:
        font = FontProperties(family="monospace", size=points)

    axis.tick_params(colors=c["on_navy_faint"], labelsize=points, length=0, pad=3.5 * s)
    axis.xaxis.labelpad = 8 * s
    axis.yaxis.labelpad = 4 * s
    for label in (*axis.get_xticklabels(), *axis.get_yticklabels(), axis.xaxis.label, axis.yaxis.label,
                  axis.xaxis.get_offset_text(), axis.yaxis.get_offset_text()):
        label.set_fontproperties(font)
        label.set_color(c["on_navy_faint"])
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.grid(axis="y", color=c["navy_line"], linewidth=0.75 * s, linestyle=(0, (2, 6)))
    axis.legend(loc="lower right", bbox_to_anchor=(1, 1), borderaxespad=0, borderpad=0.15,
                frameon=False, labelcolor=c["on_navy_faint"], prop=font)


def plot_line_style(c, s=1.0):
    return {"color": c["turquoise"], "linewidth": 2.6 * s, "solid_capstyle": "round",
            "solid_joinstyle": "round"}
