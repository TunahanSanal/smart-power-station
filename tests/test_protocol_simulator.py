from random import Random

import pytest

from powerstation.models import State, describe_faults
from powerstation.protocol import (
    Framer, ProtocolError, decode_get, decode_request, decode_response, next_seq, wire,
)
from powerstation.simulator import Simulator


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, duration):
        self.now += duration


def test_t03_fragmentation_and_crlf():
    framer = Framer()
    assert list(framer.feed(b"1,O")) == []
    assert list(framer.feed(b"K,SPS,1\r\n2,OK\n3,ERR")) == [b"1,OK,SPS,1\r\n", b"2,OK\n"]
    assert list(framer.feed(b",BUSY\n")) == [b"3,ERR,BUSY\n"]
    assert decode_response(b"1,OK,SPS,1\r\n").payload == ("SPS", "1")


@pytest.mark.parametrize("line", [
    b"1,OK,\xff\n", b"0,OK\n", b"65536,OK\n", b"1,,3\n", b"1,ERR,A,B\n",
    b"1,OK,\t\n", b"1,ERR,\n", b"1\r,OK\n", b"1,ERR, CODE\n",
])
def test_t04_reject_bad_response(line):
    with pytest.raises(ProtocolError):
        decode_response(line)


@pytest.mark.parametrize("line,code", [
    (b"1,SET_LOAD,1001\n", "RANGE"), (b"1,SET_REF,-1\n", "BAD_FORMAT"),
    (b"1,SET_LOAD,1.1\n", "BAD_FORMAT"), (b"1,SET_LOAD,1,1\n", "BAD_FORMAT"),
    (b"1,ARM,1\n", "BAD_FORMAT"), (b"1,ARM,\n", "BAD_FORMAT"),
    (b"1,FOO\n", "UNKNOWN_CMD"), (b"1,get\n", "BAD_FORMAT"),
])
def test_request_rejections(line, code):
    with pytest.raises(ProtocolError) as error:
        decode_request(line)
    assert error.value.code == code


def test_t04_bounds_fuzz_and_recovery():
    assert list(Framer().feed(b"x" * 127 + b"\n")) == [b"x" * 127 + b"\n"]
    framer = Framer()
    assert list(framer.feed(b"x" * 4097)) == [None]
    assert len(framer.buffer) == 0
    assert list(framer.feed(b"discard\n7,OK\n")) == [b"7,OK\n"]
    random = Random(17)
    for _ in range(2000):
        chunk = random.randbytes(random.randint(1, 300))
        for line in framer.feed(chunk):
            if line is not None:
                assert len(line) <= 128
                try:
                    decode_response(line)
                except ProtocolError:
                    pass
        assert len(framer.buffer) < 128


def test_telemetry_numeric_edges_and_unknown_fault():
    data = ("4294967295", "4294967295", "-2147483648", "-2147483648", "9223372036854775807",
            "4294967295", "250", "1000", "1000", "BOOT", "2147483659", "1")
    response = decode_response(wire(65535, "OK", *data))
    sample = decode_get(response.payload)
    assert sample.avg_mA == -(2**31) and sample.energy_mJ == 2**63 - 1
    assert sample.tick_ms == 2**32 - 1
    assert "0x80000000" in describe_faults(sample.fault_bits)
    for modified in (data[:-1], (*data, "0"), (*data[:-1], "2"), (*data[:6], "251", *data[7:])):
        with pytest.raises(ProtocolError):
            decode_get(modified)
    assert next_seq(65535) == 1


@pytest.fixture
def device():
    clock = Clock()
    sim = Simulator(clock)

    def send(command, *args):
        send.seq = next_seq(send.seq)
        return decode_response(sim.respond(wire(send.seq, command, *args)))

    send.seq = 0
    assert send("HELLO").payload == ("SPS", "1")
    return clock, sim, send


def running(send):
    assert send("ARM").status == "OK"
    assert send("START").status == "OK"


def test_t05_duplicate_and_conflict(device):
    clock, sim, send = device
    running(send)
    send("SET_LOAD", 500)
    original = wire(send.seq, "SET_LOAD", 500)
    assert sim.respond(original) == wire(send.seq, "OK")
    assert sim.respond(wire(send.seq, "SET_LOAD", 600)) == wire(send.seq, "ERR", "SEQ_CONFLICT")
    assert sim.load == 500
    send.seq = 65535
    assert send("STOP").seq == 1 and sim.load == 0


def test_t07_start_stop_and_reset(device):
    clock, sim, send = device
    running(send)
    assert (sim.load, sim.reference) == (0, 0)
    assert send("SET_LOAD", 650).status == send("SET_REF", 450).status == "OK"
    clock.advance(0.1)
    assert send("RESET_E").payload == ("BAD_STATE",)
    assert send("STOP").status == send("STOP").status == "OK"
    assert (sim.state, sim.load, sim.reference) == (State.DISARMED, 0, 0)
    assert sim.snapshot().energy_mJ > 0
    assert send("RESET_E").status == "OK"
    assert sim.snapshot().energy_mJ == 0


def test_t08_interlocks_local_and_zero_limit(device):
    clock, sim, send = device
    assert send("SET_LOAD", 100).payload == ("BAD_STATE",)
    assert send("SET_REF", 100).payload == ("BAD_STATE",)
    sim.inject("local", True)
    assert send("ARM").payload == ("LOCAL_MODE",)
    sim.inject("local", False)
    assert send("ARM").status == "OK"
    assert send("SET_REF", 100).payload == ("BAD_STATE",)
    assert send("START").status == "OK"
    sim.inject("limit", 0)
    assert send("SET_LOAD", 1).payload == ("RANGE",)
    assert sim.load == 0


@pytest.mark.parametrize("duty,current,power", [
    (0, 0, 0), (250, 56.82, 0.284), (500, 113.64, 0.568),
    (750, 170.45, 0.852), (1000, 227.27, 1.136),
])
def test_t09_ideal_load(device, duty, current, power):
    _, _, send = device
    running(send)
    assert send("SET_LOAD", duty).status == "OK"
    data = decode_get(send("GET").payload)
    assert data.avg_mA == pytest.approx(current, abs=0.51)
    assert data.downstream_mW / 1000 == pytest.approx(power, abs=0.001)


def test_t10_integral_and_t11_reference(device):
    clock, _, send = device
    running(send)
    send("SET_LOAD", 500)
    for _ in range(100):
        clock.advance(0.1)
        data = decode_get(send("GET").payload)
    assert data.energy_mJ == pytest.approx(5682, abs=1)
    for duty in (0, 250, 500, 750, 1000):
        send("SET_REF", duty)
        clock.advance(0.1)
        assert decode_get(send("GET").payload).ref_mV == pytest.approx(3.3 * duty, abs=1)


def test_t12_overcurrent_trip_on_second_valid_sample(device):
    clock, sim, send = device
    sim.inject("limit", 100)
    running(send)
    assert send("SET_LOAD", 1000).status == "OK"
    clock.advance(0.05)
    assert sim.snapshot().state == State.RUNNING
    clock.advance(0.05)
    data = decode_get(send("GET").payload)
    assert data.state == State.FAULT and data.fault_bits == 4
    assert data.load_permille == data.ref_permille == 0
    assert send("CLEAR").status == "OK"
    assert sim.state == State.DISARMED


def test_t13_physical_stop_latched(device):
    _, sim, send = device
    running(send)
    sim.inject("stop", True)
    data = decode_get(send("GET").payload)
    assert data.state == State.ESTOP and data.fault_bits == 1
    assert send("STOP").status == "OK"
    assert send("CLEAR").payload == ("ESTOP_ACTIVE",)
    sim.inject("stop", False)
    assert send("CLEAR").status == "OK"
    assert send("START").payload == ("BAD_STATE",)


def test_t14_watchdog_and_sensor_stale(device):
    clock, sim, send = device
    running(send)
    send("SET_LOAD", 500)
    clock.advance(2.01)
    data = decode_get(send("GET").payload)
    assert (data.state, data.fault_bits, data.load_permille) == (State.FAULT, 2, 0)
    assert send("CLEAR").status == "OK"
    running(send)
    send("SET_REF", 500)
    sim.inject("stale", True)
    clock.advance(0.201)
    data = decode_get(send("GET").payload)
    assert (data.state, data.fault_bits, data.valid, data.ref_permille) == (State.FAULT, 8, False, 0)
    assert send("CLEAR").payload == ("SENSOR_INVALID",)


def test_injected_transport_response_modes_with_fake_clock():
    from powerstation.simulator import SimulatorTransport

    clock = Clock()
    transport = SimulatorTransport(clock, clock.advance)
    transport.open()
    transport.inject("delay", 0.15)
    transport.inject("duplicate", True)
    transport.write(b"1,HELLO\n")
    assert transport.read(128, 0.1) == b""
    assert transport.read(128, 0.1) == b"1,OK,SPS,1\n1,OK,SPS,1\n"
    transport.inject("delay", 0)
    transport.inject("malformed", True)
    transport.write(b"2,GET\n")
    with pytest.raises(ProtocolError):
        decode_response(transport.read(128, 0.05))
    transport.inject("timeout", True)
    for _ in range(2):
        transport.write(b"3,GET\n")
        assert transport.read(128, 0.3) == b""
    transport.inject("unplug", True)
    with pytest.raises(OSError):
        transport.write(b"4,GET\n")
    transport.open()
    transport.write(b"1,HELLO\n")
    assert transport.read(128, 0.05) == b"1,OK,SPS,1\n"


def test_simulator_overflow_preserves_fault_across_stop(device):
    _, sim, send = device
    running(send)
    assert sim.respond(None) == b""
    assert send("STOP").status == "OK"
    data = decode_get(send("GET").payload)
    assert data.fault_bits == 16 and data.state == State.FAULT
