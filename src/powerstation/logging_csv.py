"""Bounded asynchronous CSV recording in raw protocol units."""
import csv
import sys
from collections import deque
from threading import Condition, Thread
from time import monotonic

HEADER = (
    "host_time_iso8601", "session_id", "source", "tick_ms", "bus_mV", "avg_mA",
    "downstream_mW", "energy_mJ", "ref_mV", "limit_mA", "load_permille",
    "ref_permille", "state", "fault_bits", "valid",
)


def _csv_delimiter():
    if sys.platform != "win32":
        return ","

    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as settings:
            separator, _ = winreg.QueryValueEx(settings, "sList")
    except OSError:
        return ","
    if isinstance(separator, str) and len(separator) == 1 and separator not in '"\r\n\0':
        return separator
    return ","


def row(sample):
    fields = list(sample.telemetry.fields())
    if not sample.telemetry.valid:
        fields[1:7] = [""] * 6
    return (sample.host_time, sample.session_id, sample.source, *fields)


class Recorder:
    def __init__(self, notify, opener=open, capacity=1024):
        self.notify, self.opener, self.capacity = notify, opener, capacity
        self.condition = Condition()
        self.tasks = deque()
        self.accepting = self.closing = False
        self.thread = Thread(target=self._run, name="SPS-CSV", daemon=True)
        self.thread.start()

    def start(self, path):
        with self.condition:
            if self.closing or self.accepting:
                return
            self.tasks.append(("start", path))
            self.accepting = True
            self.condition.notify()

    def sample(self, sample):
        with self.condition:
            if not self.accepting:
                return
            if len(self.tasks) < self.capacity:
                self.tasks.append(("sample", sample))
            else:
                self.accepting = False
                self.tasks.append(("overflow", None))
            self.condition.notify()

    def stop(self):
        with self.condition:
            if self.accepting:
                self.accepting = False
                self.tasks.append(("stop", None))
                self.condition.notify()

    def close(self, timeout=1.0):
        with self.condition:
            self.accepting = False
            if not self.closing:
                self.closing = True
                self.tasks.append(("close", None))
                self.condition.notify()
        self.thread.join(timeout)
        return not self.thread.is_alive()

    def _run(self):
        handle = writer = None
        last_flush = monotonic()
        while True:
            with self.condition:
                self.condition.wait_for(lambda: bool(self.tasks), timeout=0.5)
                kind, value = self.tasks.popleft() if self.tasks else ("flush", None)
            try:
                if kind == "start":
                    handle = self.opener(value, "w", encoding="utf-8-sig", newline="")
                    writer = csv.writer(handle, delimiter=_csv_delimiter())
                    writer.writerow(HEADER)
                    handle.flush()
                    self.notify("active", str(value))
                elif kind == "sample" and writer is not None:
                    writer.writerow(row(value))
                elif kind in ("stop", "close", "overflow"):
                    if handle is not None:
                        handle.close()
                    handle = writer = None
                    if kind == "overflow":
                        self.notify("error", "Yazma kuyruğu dolduğu için kayıt durduruldu")
                    elif kind == "stop":
                        self.notify("idle", "")
                if handle is not None and monotonic() - last_flush >= 0.5:
                    handle.flush()
                    last_flush = monotonic()
            except (OSError, ValueError) as exc:
                if handle is not None:
                    try:
                        handle.close()
                    except OSError:
                        pass
                handle = writer = None
                with self.condition:
                    self.accepting = False
                    self.tasks = deque(task for task in self.tasks if task[0] == "close")
                self.notify("error", str(exc))
            if kind == "close":
                return

