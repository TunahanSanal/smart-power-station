from collections import deque
from math import isfinite, nan

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PyQt6.QtCore import QSize, QTimer
from PyQt6.QtWidgets import QSizePolicy, QTabWidget

from .theme import (
    MONO_FONT_MIN, PLOT_AXIS_FOOTER, PLOT_HEADROOM, PLOT_LEGEND_STRIP, PLOT_PREFERRED_HEIGHT,
    plot_line_style, scaled_pixel, size_rule,
    style_plot_axes, ui_scale,
)


class Plot(FigureCanvasQTAgg):
    def __init__(self, metric, colors):
        self.metric = metric
        self._colors = colors
        figure = Figure(figsize=(5, 1.8), facecolor=colors["panel"])
        super().__init__(figure)
        self.drawing_enabled = True
        self.idle_timer = QTimer(self)
        self.idle_timer.setSingleShot(True)
        self.idle_timer.timeout.connect(self._draw_idle)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        size_rule(self, "setMinimumSize", 300, 150)
        figure.subplots_adjust(left=0.13, right=0.98, bottom=0.27)
        self.axis = figure.add_subplot(facecolor=colors["plot"])
        self.axis.set_ylabel(metric.unit)
        self.axis.set_xlabel("Oturum süresi (s)", labelpad=8)
        self.axis.xaxis.set_major_locator(MaxNLocator(6, integer=True))
        self.axis.yaxis.set_major_locator(MaxNLocator(4))
        (self.line,) = self.axis.plot([], [], label=metric.name, **plot_line_style(colors))
        style_plot_axes(self.axis, colors)
        self.setAccessibleName(f"{metric.name} grafiği ({metric.unit})")

    def sizeHint(self):
        # The figure follows the allocated space. Its current size must not
        # become the preferred size used to measure the layout.
        s = ui_scale(self)
        return QSize(scaled_pixel(500, s), scaled_pixel(PLOT_PREFERRED_HEIGHT, s))

    def apply_presentation_scale(self, s):
        self.line.set_linewidth(plot_line_style(self._colors, s)["linewidth"])
        style_plot_axes(self.axis, self._colors, s)
        self._position_axes(s)
        self.draw_idle()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_axes(ui_scale(self))

    def _position_axes(self, s):
        height = max(1, self.height())
        strip = max(scaled_pixel(PLOT_LEGEND_STRIP, s), MONO_FONT_MIN + 6)
        footer = max(scaled_pixel(PLOT_AXIS_FOOTER, s), MONO_FONT_MIN * 4)
        top = max(0.58, 1 - strip / height)
        bottom = min(0.5, footer / height)
        self.figure.subplots_adjust(top=top, bottom=bottom)

    def draw_idle(self):
        # A canvas-owned timer cancels queued draws when Qt destroys the canvas.
        timer = getattr(self, "idle_timer", None)
        if timer is not None and self.drawing_enabled and not self._draw_pending and not self._is_drawing:
            self._draw_pending = True
            timer.start(0)

    def stop_drawing(self):
        self.drawing_enabled = False
        self.idle_timer.stop()
        self._draw_pending = False

    def refresh(self, points, seconds):
        end = points[-1][0] if points else 0
        left = max(0, end - seconds)
        visible = []
        for point in reversed(points):
            if point[0] < left:
                break
            visible.append(point)
        visible.reverse()
        if not visible:
            x, y = [], []
        else:
            x, y = zip(*visible)
        self.line.set_data(x, y)
        self.axis.set_xlim(left, max(end, seconds))
        self.axis.relim()
        self.axis.autoscale_view(scalex=False)
        low, high = self.axis.dataLim.intervaly
        if isfinite(high):
            lower, upper = self.axis.get_ylim()
            span = high - low or upper - lower
            self.axis.set_ylim(lower, max(upper, high + span * PLOT_HEADROOM), auto=True)
        else:
            self.axis.set_ylim(0, 1 + PLOT_HEADROOM, auto=True)
        self.draw_idle()


class Charts(QTabWidget):
    def __init__(self, metrics, colors, seconds):
        super().__init__()
        self.seconds = seconds
        self.paused = False
        self.dirty = True
        self.plots = [Plot(metric, colors) for metric in metrics if metric.chart]
        self.points = [deque(maxlen=6000) for _ in self.plots]
        for plot in self.plots:
            self.addTab(plot, plot.metric.name)
        self.currentChanged.connect(self.invalidate)

    def invalidate(self, *args):
        self.dirty = True

    def apply_presentation_scale(self, s):
        for plot in self.plots:
            plot.apply_presentation_scale(s)

    def stop_drawing(self):
        for plot in self.plots:
            plot.stop_drawing()

    def clear_samples(self):
        for plot, points in zip(self.plots, self.points):
            points.clear()
            plot.refresh(points, self.seconds)
        self.dirty = False

    def add(self, sample):
        for plot, points in zip(self.plots, self.points):
            data = sample.telemetry
            if points and sample.elapsed - points[-1][0] >= 0.5:
                points.append((points[-1][0] + 0.001, nan))
            value = getattr(data, plot.metric.key) / plot.metric.scale if data.valid else nan
            points.append((sample.elapsed, value))
        self.dirty = True

    def render(self):
        index = self.currentIndex()
        if index >= 0 and self.dirty and not self.paused:
            self.plots[index].refresh(self.points[index], self.seconds)
            self.dirty = False




