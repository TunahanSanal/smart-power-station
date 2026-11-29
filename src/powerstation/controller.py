"""Single-owner session worker. The UI submits intents and consumes immutable views."""
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from logging import getLogger
from threading import Condition, Thread
from time import perf_counter as monotonic
from typing import Callable
from uuid import uuid4

from .models import ERRORS, Link, Sample, Source, State
from .protocol import COMMANDS, SET_COMMANDS, Framer, ProtocolError, Request, UINT32, decode_get, decode_response, next_seq
from .transport import Transport

POLL_PERIOD = 0.1
TIMEOUT = 0.3
STALE = 0.5
LOCK_AGE = 1.0
logger = getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Event:
    time: str
    message: str


@dataclass(frozen=True, slots=True)
class View:
    link: Link = Link.DISCONNECTED
    sample: Sample | None = None
    last_valid: float | None = None
    pending: str = ""
    problem: str = ""
    session_id: str = ""
    source: Source | None = None


def allowed(command, view, now):
    if command == "STOP":
        return view.link != Link.DISCONNECTED
    if view.link != Link.ONLINE or view.sample is None:
        return False
    data = view.sample.telemetry
    if not data.valid or view.last_valid is None or now - view.last_valid >= LOCK_AGE:
        return False
    if command == "CLEAR":
        return data.state in (State.FAULT, State.ESTOP)
    if data.fault_bits:
        return False
    if command == "ARM":
        return data.state == State.DISARMED and now - view.last_valid < STALE
    states = {"START": State.ARMED, "SET_LOAD": State.RUNNING,
              "SET_REF": State.RUNNING, "RESET_E": State.DISARMED}
    return data.state == states.get(command)


class Session:
    def __init__(
        self, factory: Callable[[], Transport], source: Source, on_view: Callable, on_event: Callable,
        on_sample: Callable = lambda sample: None, clock=monotonic,
    ):
        self.factory, self.source, self.clock = factory, source, clock
        self.on_view, self.on_event, self.on_sample = on_view, on_event, on_sample
        self.condition = Condition()
        self.commands = deque(maxlen=8)
        self.injections = deque(maxlen=32)
        self.stop_requested = self.closing = False
        self.thread = Thread(target=self.run, name=f"SPS-{source}", daemon=True)
        self.transport = None
        self.seq = 0
        self.framer = Framer()
        self.link = Link.CONNECTING
        self.sample = self.last_valid = None
        self.session_id = ""
        self.session_start = self.next_poll = self.clock()
        self.pending = self.problem = ""
        self.confirmation = None
        self.trusted = self.locked = self.stale_stop = self.stale_reported = False
        self.stop_attempted = False

    def start(self):
        self.thread.start()

    def join(self, timeout):
        self.thread.join(timeout)
        return not self.thread.is_alive()

    def submit(self, command, arg=None):
        if command not in COMMANDS or command in ("HELLO", "GET"):
            return False
        if command in SET_COMMANDS:
            if type(arg) is not int or not 0 <= arg <= 1000:
                return False
        elif arg is not None:
            return False
        with self.condition:
            if self.closing:
                return False
            if command == "STOP":
                self.commands.clear()
                self.stop_requested = True
            elif self.stop_requested or len(self.commands) == self.commands.maxlen:
                return False
            else:
                self.commands.append((command, arg))
            self.condition.notify()
            return True

    def inject(self, name, value=True):
        if self.source == Source.SIM:
            with self.condition:
                self.injections.append((name, value))
                self.condition.notify()

    def disconnect(self):
        with self.condition:
            self.commands.clear()
            self.injections.clear()
            self.stop_requested = self.closing = True
            self.condition.notify()

    def view(self):
        return View(self.link, self.sample, self.last_valid, self.pending,
                    self.problem, self.session_id, self.source)

    def publish(self):
        self.on_view(self.view())

    def event(self, message):
        self.on_event(Event(datetime.now().astimezone().strftime("%H:%M:%S"), message))

    def _apply_injections(self):
        while True:
            with self.condition:
                if not self.injections:
                    return
                name, value = self.injections.popleft()
            self.transport.inject(name, value)
            self.event(f"SIM · {name} = {value}")

    def _degrade(self, message, queue_stop=True):
        self.problem = message
        self.link = Link.DEGRADED
        self.locked = True
        self.event(message)
        with self.condition:
            self.commands.clear()
            if queue_stop:
                self.stop_requested = True
        self.publish()

    def _exchange(self, command, arg=None):
        self.seq = next_seq(self.seq)
        request = Request(self.seq, command, arg)
        for attempt in range(2):
            with self.condition:
                if attempt and (self.closing or (self.stop_requested and command != "STOP")):
                    break
            self.transport.write(request.encode())
            deadline = self.clock() + TIMEOUT
            while (remaining := deadline - self.clock()) > 0:
                if self.trusted and command != "STOP":
                    self._check_age()
                self._apply_injections()
                chunk = self.transport.read(512, min(0.02, remaining))
                accepted = None
                for line in self.framer.feed(chunk):
                    try:
                        if line is None:
                            raise ProtocolError("128 byte satır sınırı aşıldı")
                        response = decode_response(line)
                        if response.seq != request.seq or accepted is not None:
                            self.event(f"Beklenmeyen veya yinelenen seq {response.seq} · beklenen {request.seq}")
                            continue
                        result = response.payload
                        if response.status == "OK":
                            if command == "GET":
                                result = decode_get(result)
                            elif command != "HELLO" and result:
                                raise ProtocolError("ACK ek alan içeriyor")
                        accepted = (response.status, result)
                    except ProtocolError as exc:
                        self._degrade(f"PROTOCOL · {exc}",
                                      queue_stop=command != "STOP" and not self.stop_attempted)
                if accepted is not None:
                    return accepted
            self.event(f"TIMEOUT · {command} seq={request.seq} · deneme {attempt + 1}")
        return None

    def _new_session(self):
        self.session_id = uuid4().hex
        self.session_start = self.clock()
        self.sample = self.last_valid = self.confirmation = None
        self.pending = ""
        self.stale_stop = self.stale_reported = self.stop_attempted = False
        self.publish()

    def _handshake(self):
        self.trusted = False
        self.link = Link.CONNECTING
        self._new_session()
        response = self._exchange("HELLO")
        if response != ("OK", ("SPS", "1")):
            reason = "yanıt yok" if response is None else ",".join(response[1])
            self._degrade(f"HELLO · SPS v1 doğrulanamadı ({reason})", queue_stop=False)
            return
        self.trusted = True
        if self.locked:
            self.link = Link.DEGRADED
        self.next_poll = self.clock()
        self.event("HELLO · SPS v1 tanındı, GET bekleniyor")

    def _poll(self):
        self.next_poll = max(self.next_poll + POLL_PERIOD, self.clock())
        result = self._exchange("GET")
        if result is None:
            self._degrade("TIMEOUT · GET doğrulanamadı · fiziksel stopu kullanın",
                          queue_stop=not self.stop_attempted)
            self._end_confirmation()
            return
        if result[0] == "ERR":
            self._device_error("GET", result[1][0])
            self._degrade("GET · Telemetri doğrulanamadı", queue_stop=not self.stop_attempted)
            self._end_confirmation()
            return
        data = result[1]
        now = self.clock()
        if self.sample is not None and data.tick_ms < self.sample.telemetry.tick_ms:
            previous = self.sample.telemetry.tick_ms
            elapsed_ms = (now - self.sample.received_at) * 1000
            delta = (data.tick_ms - previous) & UINT32
            if abs(delta - elapsed_ms) > max(1000, elapsed_ms * 0.2):
                self.event("REBOOT · Cihaz uptime geriledi · yeniden HELLO ve ARM gerekli")
                with self.condition:
                    self.commands.clear()
                    stopping = self.stop_requested
                self.locked = self.locked or stopping
                self.problem = "" if not self.locked else self.problem
                self._handshake()
                return
        if self.link == Link.CONNECTING and not self.locked:
            if data.state in (State.ARMED, State.RUNNING):
                self._degrade("HELLO sonrasında cihaz çıkış durumu güvenli olarak doğrulanamadı")
            else:
                self.link = Link.ONLINE
        sample = Sample(data, now, now - self.session_start,
                        datetime.now().astimezone().isoformat(timespec="milliseconds"),
                        self.session_id, self.source)
        if self.sample is None or self.sample.telemetry.state != data.state:
            self.event(f"Cihaz durumu · {data.state}")
        self.sample = sample
        if data.valid:
            self.last_valid = now
            self.stale_reported = False
            self.stale_stop = False
            if not self.locked:
                self.stop_attempted = False
        if self.confirmation:
            command, target = self.confirmation
            actual = {
                "ARM": data.state == State.ARMED and not data.fault_bits,
                "START": data.state == State.RUNNING and not (data.load_permille or data.ref_permille),
                "SET_LOAD": data.state == State.RUNNING and data.load_permille == target,
                "SET_REF": data.state == State.RUNNING and data.ref_permille == target,
                "STOP": data.state not in (State.RUNNING, State.ARMED) and not (
                    data.load_permille or data.ref_permille),
                "CLEAR": data.state == State.DISARMED and not data.fault_bits,
                "RESET_E": data.valid and data.energy_mJ == 0,
            }[command]
            if actual:
                self.event(f"{command} · GET ile doğrulandı")
                if not self.locked:
                    self.problem = ""
            else:
                message = f"VERIFY · {command} sonucu beklenen cihaz durumuyla eşleşmedi"
                if command == "STOP":
                    self._degrade(message + " · fiziksel stopu kullanın", queue_stop=False)
                else:
                    self.problem = message
                    self.event(message)
            self._end_confirmation()
        self.on_sample(sample)
        self.publish()

    def _end_confirmation(self):
        self.confirmation = None
        self.pending = ""
        self.publish()

    def _device_error(self, command, code):
        self.problem = f"{code} · {ERRORS.get(code, 'Cihazın bildirdiği hata')} ({command})"
        self.event(self.problem)

    def _command(self, command, arg):
        if command != "STOP" and not allowed(command, self.view(), self.clock()):
            self.event(f"{command} · Güncel cihaz durumu komuta izin vermiyor")
            return
        if command == "STOP":
            self.stop_attempted = True
        self.pending = command
        self.confirmation = None
        self.publish()
        result = self._exchange(command, arg)
        if result is None:
            self._degrade(f"TIMEOUT · {command} sonucu belirsiz · fiziksel stopu kullanın",
                          queue_stop=command != "STOP")
            self._end_confirmation()
        elif result[0] == "ERR":
            self._device_error(command, result[1][0])
            if command == "STOP":
                self._degrade(self.problem + " · fiziksel stopu kullanın", queue_stop=False)
            self._end_confirmation()
            if self.trusted:
                self.next_poll = self.clock()
        else:
            self.event(f"{command} · ACK alındı")
            if self.trusted:
                self.confirmation = (command, arg)
                self.next_poll = self.clock()
            else:
                self._end_confirmation()

    def _check_age(self):
        origin = self.session_start if self.last_valid is None else self.last_valid
        age = self.clock() - origin
        if age >= STALE and not self.stale_reported:
            self.stale_reported = True
            self.event("STALE · Geçerli ölçüm en az 500 ms önce alındı veya henüz alınmadı")
        if age >= LOCK_AGE and not self.stale_stop:
            self.stale_stop = True
            self.submit("STOP")
            self.event("STALE · 1 s · ölçüme bağlı komut kilidi ve STOP isteği")

    def run(self):
        self.publish()
        try:
            self.transport = self.factory()
            self.transport.open()
            self._handshake()
            while True:
                self._apply_injections()
                if self.trusted:
                    self._check_age()
                with self.condition:
                    closing = self.closing
                    if self.stop_requested:
                        self.stop_requested = False
                        work = ("STOP", None)
                    elif self.commands and not self.confirmation and not closing:
                        work = self.commands.popleft()
                    else:
                        work = None
                if work:
                    self._command(*work)
                if closing:
                    if self.confirmation:
                        self._poll()
                    break
                if self.trusted and self.clock() >= self.next_poll:
                    if work:
                        # Re-evaluate STOP before scheduling a follow-up GET.
                        continue
                    self._poll()
                    continue
                with self.condition:
                    if not self.stop_requested and not self.commands and not self.injections:
                        wait = min(0.02, max(0, self.next_poll - self.clock())) if self.trusted else 0.02
                        self.condition.wait(wait)
        except Exception as exc:
            logger.exception("Haberleşme işçisi durdu")
            self._degrade(f"TRANSPORT · {exc} · gerçek yük varsa fiziksel stopu kullanın", False)
            if self.transport is not None and self.trusted:
                try:
                    self.transport.write(Request(next_seq(self.seq), "STOP").encode())
                except OSError:
                    pass
        finally:
            if self.transport is not None:
                try:
                    self.transport.close()
                except OSError as exc:
                    self.event(f"TRANSPORT · Port kapatma: {exc}")
            self.link = Link.DISCONNECTED
            self.sample = self.last_valid = None
            self.pending = ""
            self.publish()




