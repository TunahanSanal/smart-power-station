import os
from time import perf_counter, process_time

import pytest
from PyQt6.QtCore import Qt, QTimer

from powerstation.config import Config
from powerstation.models import Link, State
from powerstation.ui.main_window import MainWindow


@pytest.mark.skipif(os.getenv("SPS_SOAK") != "1", reason="SPS_SOAK=1 ile gerçek zamanlı 30 dakika")
def test_t20_30_minute_live_ui(qtbot, tmp_path):
    window = MainWindow(Config(), tmp_path / "ayarlar.json")
    qtbot.addWidget(window)
    window.show()
    qtbot.mouseClick(window.connect_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.actions["ARM"].isEnabled(), timeout=4000)
    qtbot.mouseClick(window.actions["ARM"], Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.actions["START"].isEnabled(), timeout=4000)
    qtbot.mouseClick(window.actions["START"], Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.load_input.button.isEnabled(), timeout=4000)
    window.load_input.spin.setValue(50)
    qtbot.mouseClick(window.load_input.button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.load_input.applied.text().endswith("50.0 %"), timeout=4000)

    session = window.session
    deliver = session.on_sample
    last_worker = perf_counter()
    worker_count = 0
    worker_gap = 0.0
    worker_stalls = []
    start = perf_counter()

    def count(sample):
        nonlocal last_worker, worker_count, worker_gap
        now = perf_counter()
        worker_count += 1
        gap = now - last_worker
        worker_gap = max(worker_gap, gap)
        if gap > 0.5:
            worker_stalls.append((round(now - start, 3), round(gap, 3)))
        last_worker = now
        deliver(sample)

    session.on_sample = count
    last_pulse = perf_counter()
    last_cpu = process_time()
    gui_gap = 0.0
    gui_stalls = []
    state_errors = 0

    def pulse():
        nonlocal last_pulse, last_cpu, gui_gap, state_errors
        now = perf_counter()
        cpu = process_time()
        gap = now - last_pulse
        if gap > 0.5:
            gui_stalls.append((round(now - start, 3), round(gap, 3), round(cpu - last_cpu, 3)))
        gui_gap = max(gui_gap, gap)
        last_pulse = now
        last_cpu = cpu
        snapshot = window.view.sample
        if window.view.link != Link.ONLINE or snapshot is None or snapshot.telemetry.state != State.RUNNING:
            state_errors += 1

    timer = QTimer(window, interval=50)
    timer.timeout.connect(pulse)
    completed = QTimer(window, interval=1800000)
    completed.setTimerType(Qt.TimerType.PreciseTimer)
    completed.setSingleShot(True)
    timer.start()
    with qtbot.waitSignal(completed.timeout, timeout=1810000):
        completed.start()
    timer.stop()
    elapsed = perf_counter() - start
    buffers = [len(points) for points in window.charts.points]
    events = window.events.count()
    print(f"elapsed={elapsed:.3f}s ticks={worker_count} max_gui_gap={gui_gap:.3f}s "
          f"max_worker_gap={worker_gap:.3f}s state_errors={state_errors} "
          f"buffers={buffers} events={events}", flush=True)
    if gui_stalls or worker_stalls:
        print(f"gui_stalls (elapsed, gap, CPU)={gui_stalls}; "
              f"worker_stalls (elapsed, gap)={worker_stalls}", flush=True)
    qtbot.mouseClick(window.actions["STOP"], Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.actions["ARM"].isEnabled(), timeout=4000)
    assert window.view.sample.telemetry.load_permille == 0
    window.close()
    assert not session.thread.is_alive()
    assert elapsed >= 1800
    assert gui_gap < 1.0
    assert worker_count >= 16000 and state_errors == 0
    assert buffers and all(size == 6000 for size in buffers)
    assert events <= 2000
