from collections import deque
from dataclasses import replace
from threading import Event as ThreadEvent, get_ident
from time import perf_counter, sleep

import pytest
from serial import SerialException

from powerstation.controller import Session, View, allowed
from powerstation.models import Link, Source, State
from powerstation.protocol import decode_request, wire
from powerstation.serial_transport import SerialTransport
from powerstation.simulator import SimulatorTransport

from test_protocol_simulator import Clock


def wait_for(predicate, timeout=3):
    end = perf_counter() + timeout
    while perf_counter() < end:
        result = predicate()
        if result:
            return result
        sleep(0.005)
    assert predicate()


class WireTransport(SimulatorTransport):
    def __init__(self):
        super().__init__()
        self.requests = []
        self.raw = []
        self.chunks = deque()
        self.handler = None
        self.closed = False
        self.thread_ids = set()

    def open(self):
        self.thread_ids.add(get_ident())
        super().open()

    def close(self):
        self.thread_ids.add(get_ident())
        self.closed = True
        super().close()

    def write(self, data):
        self.thread_ids.add(get_ident())
        self._check()
        self.raw.append(data)
        request = decode_request(data)
        self.requests.append(request)
        default = self.sim.respond(data)
        response = default if self.handler is None else self.handler(request, default)
        if response:
            self.chunks.extend((response[:3], response[3:]) if len(response) > 3 else (response,))

    def read(self, size, timeout):
        self.thread_ids.add(get_ident())
        self._check()
        if not self.chunks:
            self.sleeper(timeout)
            return b""
        return self.chunks.popleft()


@pytest.fixture
def make_session():
    instances = []

    def create(transport, source=Source.SIM):
        views, events, samples = [], [], []
        session = Session(lambda: transport, source, views.append, events.append, samples.append)
        instances.append(session)
        session.start()
        return session, views, events, samples

    yield create
    for session in instances:
        session.disconnect()
        assert session.join(1.5)


def test_t02_wrong_hello_and_permitted_stop(make_session):
    transport = WireTransport()
    transport.handler = lambda req, reply: wire(req.seq, "OK", "SPS", 2) if req.command == "HELLO" else reply
    worker, views, events, _ = make_session(transport, Source.REAL)
    wait_for(lambda: views[-1].link == Link.DEGRADED)
    assert not allowed("ARM", views[-1], perf_counter())
    assert worker.submit("ARM")
    wait_for(lambda: any("komuta izin vermiyor" in event.message for event in events))
    assert worker.submit("STOP")
    wait_for(lambda: len(transport.requests) == 2)
    assert [req.command for req in transport.requests] == ["HELLO", "STOP"]
    assert any("SPS v1 doğrulanamadı" in event.message for event in events)


def test_t03_t05_wrong_seq_duplicate_and_fragmented_crlf(make_session):
    transport = WireTransport()

    def replies(req, correct):
        if req.command == "GET":
            correct = correct.replace(b"\n", b"\r\n")
            return wire(65535, "OK", "BAD") + correct + correct
        return correct

    transport.handler = replies
    worker, views, events, _ = make_session(transport)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    assert views[-1].sample.telemetry.bus_mV == 5000
    assert any("seq 65535" in e.message for e in events)
    assert any("yinelenen seq 2" in e.message for e in events)


@pytest.mark.parametrize("bad", [
    lambda seq: b"x" * 4097 + b"\n",
    lambda seq: f"{seq},OK,".encode() + b"\xff\n",
    lambda seq: wire(seq, "OK", 1, 5000),
    lambda seq: wire(seq, "OK", 1, 5000, 0, 0, 0, 0, 250, 0, 0, "DISARMED", 0, 1, 9),
])
def test_t04_malformed_fault_locks_control(make_session, bad):
    transport = WireTransport()
    transport.handler = lambda req, reply: bad(req.seq) if req.command == "GET" else reply
    worker, views, events, samples = make_session(transport)
    wait_for(lambda: any(req.command == "STOP" for req in transport.requests))
    assert not samples and not allowed("START", views[-1], perf_counter())
    assert any("PROTOCOL" in event.message for event in events)


def test_t06_one_retry_same_bytes_then_stop():
    clock = Clock()
    transport = SimulatorTransport(clock, clock.advance)
    transport.open()
    transport.drop = 2
    writes = []
    write = transport.write

    def record(data):
        writes.append(data)
        write(data)

    transport.write = record
    session = Session(lambda: transport, Source.SIM, lambda _: None, lambda _: None, clock=clock)
    session.transport = transport
    session.seq = 65535
    assert session._exchange("HELLO") is None
    assert writes == [b"1,HELLO\n"] * 2
    assert clock.now == pytest.approx(0.6)


def test_t07_state_confirmation_is_get_not_ack(make_session):
    transport = WireTransport()
    gate = ThreadEvent()

    def replies(req, reply):
        if req.command == "GET" and transport.sim.state == State.ARMED:
            gate.wait(0.2)
        return reply

    transport.handler = replies
    worker, views, events, _ = make_session(transport)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    worker.submit("ARM")
    wait_for(lambda: any("ARM · ACK" in e.message for e in events))
    assert views[-1].pending == "ARM" and views[-1].sample.telemetry.state == State.DISARMED
    gate.set()
    wait_for(lambda: views[-1].sample.telemetry.state == State.ARMED and not views[-1].pending)
    assert any("GET ile doğrulandı" in e.message for e in events)


def test_t14_stale_lock_and_stop_even_with_invalid_get(make_session):
    transport = WireTransport()
    worker, views, events, _ = make_session(transport)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    worker.inject("stale", True)
    wait_for(lambda: any("en az 500 ms" in event.message for event in events))
    assert not allowed("ARM", views[-1], perf_counter())
    wait_for(lambda: any(req.command == "STOP" for req in transport.requests))
    assert allowed("STOP", views[-1], perf_counter())
    assert not allowed("CLEAR", views[-1], perf_counter())
    worker.inject("stale", False)
    wait_for(lambda: allowed("CLEAR", views[-1], perf_counter()))
    assert sum(req.command == "STOP" for req in transport.requests) == 1


def test_t15_unplug_reconnect_without_replay(make_session):
    first = WireTransport()
    worker, views, _, _ = make_session(first)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    worker.submit("ARM")
    wait_for(lambda: allowed("START", views[-1], perf_counter()))
    worker.submit("START")
    wait_for(lambda: allowed("SET_LOAD", views[-1], perf_counter()))
    worker.inject("unplug")
    wait_for(lambda: views[-1].link == Link.DISCONNECTED)
    assert first.closed and views[-1].sample is None

    second = WireTransport()
    _, reconnected, _, _ = make_session(second)
    wait_for(lambda: reconnected[-1].link == Link.ONLINE)
    assert reconnected[-1].session_id != views[-1].session_id
    assert {req.command for req in second.requests} == {"HELLO", "GET"}
    assert reconnected[-1].sample.telemetry.state == State.DISARMED


def test_t16_stop_preempts_retry_clears_queue_lost_ack(make_session):
    transport = WireTransport()
    transport.handler = lambda req, reply: b"" if req.command in {"SET_LOAD", "STOP"} else reply
    worker, views, events, _ = make_session(transport)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    worker.submit("ARM")
    wait_for(lambda: allowed("START", views[-1], perf_counter()))
    worker.submit("START")
    wait_for(lambda: allowed("SET_LOAD", views[-1], perf_counter()))
    assert worker.submit("SET_LOAD", 600)
    wait_for(lambda: any(req.command == "SET_LOAD" for req in transport.requests))
    for value in range(8):
        assert worker.submit("SET_REF", value)
    assert worker.submit("STOP")
    wait_for(lambda: "STOP sonucu belirsiz" in views[-1].problem)
    commands = [req.command for req in transport.requests]
    index = commands.index("SET_LOAD")
    assert commands[index:index + 3] == ["SET_LOAD", "STOP", "STOP"]
    assert "SET_REF" not in commands and commands.count("SET_LOAD") == 1
    assert views[-1].link == Link.DEGRADED and "fiziksel stopu" in views[-1].problem
    assert transport.sim.load == 0
    assert not any("STOP · GET ile doğrulandı" in e.message for e in events)


def test_t23_unknown_err_visible_without_crash(make_session):
    transport = WireTransport()
    transport.handler = lambda req, reply: wire(req.seq, "ERR", "OTHER_9") if req.command == "ARM" else reply
    worker, views, events, _ = make_session(transport)
    wait_for(lambda: views[-1].link == Link.ONLINE)
    worker.submit("ARM")
    wait_for(lambda: "OTHER_9" in views[-1].problem)
    assert views[-1].link == Link.ONLINE
    assert any("OTHER_9" in event.message for event in events)


def test_t24_wrap_preserves_session_reboot_handshakes(make_session):
    ticks = deque([2**32 - 200, 2**32 - 100, 1, 2000, 20, 30])
    transport = WireTransport()

    def replies(req, reply):
        if req.command != "GET":
            return reply
        parts = reply.split(b",")
        parts[2] = str(ticks.popleft() if ticks else 100).encode()
        return b",".join(parts)

    transport.handler = replies
    worker, views, events, samples = make_session(transport)
    wait_for(lambda: len(samples) >= 5)
    assert [sample.telemetry.tick_ms for sample in samples[:4]] == [2**32 - 200, 2**32 - 100, 1, 2000]
    assert len({sample.session_id for sample in samples[:4]}) == 1
    assert samples[4].session_id != samples[3].session_id
    assert sum(req.command == "HELLO" for req in transport.requests) == 2
    assert any("REBOOT" in event.message for event in events)
    assert not any(req.command == "START" for req in transport.requests)


class FakeSerial:
    def __init__(self, **options):
        self.options = options
        self.device = SimulatorTransport()
        self.thread_ids = set()
        self.in_waiting = 1
        self.closed = False
        self.reset = []

    def open(self):
        self.thread_ids.add(get_ident())
        if self.port == "COM_BUSY":
            raise SerialException("Access is denied")
        self.device.open()

    def reset_input_buffer(self):
        self.reset.append("input")

    def reset_output_buffer(self):
        self.reset.append("output")

    def write(self, data):
        self.thread_ids.add(get_ident())
        try:
            self.device.write(data)
        except OSError as exc:
            raise SerialException("Device disconnected") from exc
        return len(data)

    def read(self, size):
        self.thread_ids.add(get_ident())
        try:
            return self.device.read(size, self.timeout)
        except OSError as exc:
            raise SerialException("Device disconnected") from exc

    def close(self):
        self.thread_ids.add(get_ident())
        self.closed = True
        self.device.close()


@pytest.mark.parametrize("port", ["COM_TEST", "COM_BUSY"])
def test_t15_t22_serial_ownership_options_buffer_close_and_access_denied(port, make_session):
    devices = []

    def factory(**options):
        fake = FakeSerial(**options)
        devices.append(fake)
        return fake

    worker, views, events, _ = make_session(SerialTransport(port, factory), Source.REAL)
    wait_for(lambda: devices and (views[-1].link == Link.ONLINE or devices[0].closed))
    if port == "COM_TEST":
        assert devices[0].reset == ["input", "output"]
        assert devices[0].options["baudrate"] == 115200
        assert devices[0].options["bytesize"] == 8
        assert devices[0].dtr is devices[0].rts is False
        assert views[-1].sample.source == Source.REAL
        devices[0].device.close()
        wait_for(lambda: views[-1].link == Link.DISCONNECTED)
        assert any("Device disconnected" in event.message for event in events)
    else:
        assert any("Access is denied" in event.message for event in events)
    worker.disconnect()
    assert worker.join(1.25)
    assert devices[0].closed and len(devices[0].thread_ids) == 1 and get_ident() not in devices[0].thread_ids

