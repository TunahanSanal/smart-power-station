"""Ideal plant and CDC-compatible slave for hardware-free use."""
from collections import deque
from math import exp
from random import Random
from time import perf_counter as monotonic, sleep

from .models import State, Telemetry
from .protocol import Framer, ProtocolError, UINT32, decode_request, fields, number, wire


class Simulator:
    SAMPLE_PERIOD = 0.05
    WATCHDOG = 2.0
    SENSOR_STALE = 0.2

    def __init__(self, clock=monotonic, seed=0, noise=False):
        self.clock = clock
        self.random = Random(seed)
        self.noise = noise
        self.boot = self.updated = self.last_request = clock()
        self.next_sample = self.boot + self.SAMPLE_PERIOD
        self.state = State.DISARMED
        self.load = self.reference = self.faults = 0
        self.limit = 250
        self.ref_v = self.energy_j = 0.0
        self.stop_pressed = self.local = self.overcurrent = False
        self.stale_since = None
        self.over_samples = 0
        self.cached_seq = None
        self.cached_request = self.cached_response = b""

    @property
    def current_a(self):
        injected = 0.3 if self.overcurrent and self.state == State.RUNNING else 0
        return (5 / 22) * self.load / 1000 + injected

    @property
    def valid(self):
        return self.stale_since is None

    def _off(self, state):
        self.load = self.reference = 0
        self.over_samples = 0
        self.state = state

    def _trip(self, bit):
        self.faults |= bit
        self._off(State.ESTOP if self.faults & 1 else State.FAULT)

    def _integrate(self, until):
        dt = max(0.0, until - self.updated)
        target = 3.3 * self.reference / 1000
        self.ref_v = target + (self.ref_v - target) * exp(-dt / 0.010)
        # Current is constant between duty changes and injected load changes.
        power_before = power_after = 5 * self.current_a
        self.energy_j += (power_before + power_after) * dt / 2
        self.updated = until

    def advance(self):
        now = self.clock()
        while True:
            active = self.state in (State.ARMED, State.RUNNING)
            watchdog = self.last_request + self.WATCHDOG if active else float("inf")
            stale = (self.stale_since + self.SENSOR_STALE
                     if self.stale_since is not None and not self.faults & 8 else float("inf"))
            deadline = min(self.next_sample, watchdog, stale)
            if deadline > now + 1e-9:
                break
            self._integrate(min(deadline, now))
            if deadline == watchdog:
                self._trip(2)
            if deadline == stale:
                self._trip(8)
            if deadline == self.next_sample:
                self.next_sample += self.SAMPLE_PERIOD
                if self.valid and self.state == State.RUNNING:
                    self.over_samples = self.over_samples + 1 if 1000 * self.current_a > self.limit else 0
                    if self.over_samples >= 2:
                        self._trip(4)
        self._integrate(now)

    def inject(self, name, value):
        self.advance()
        if name == "limit":
            self.limit = max(0, min(250, int(value)))
            if self.limit == 0 and self.load:
                self._trip(4)
        elif name == "stop":
            self.stop_pressed = bool(value)
            if self.stop_pressed:
                self._trip(1)
        elif name == "local":
            self.local = bool(value)
            if self.local and self.state in (State.ARMED, State.RUNNING):
                self._off(State.DISARMED)
        elif name == "stale":
            if value:
                if self.stale_since is None:
                    self.stale_since = self.clock()
            else:
                self.stale_since = None
        elif name == "overcurrent":
            self.overcurrent = bool(value)
        else:
            raise ValueError(name)

    def snapshot(self):
        self.advance()
        current = self.current_a
        if self.noise:
            current += self.random.gauss(0, 0.0003)
        return Telemetry(
            int((self.clock() - self.boot) * 1000) & UINT32, 5000,
            round(current * 1000), round(current * 5000), round(self.energy_j * 1000),
            round(self.ref_v * 1000), self.limit, self.load, self.reference,
            self.state, self.faults, self.valid,
        )

    def _interlock(self, clearing=False):
        if self.stop_pressed or (self.faults & 1 and not clearing):
            return "ESTOP_ACTIVE"
        if not self.valid:
            return "SENSOR_INVALID"
        if self.local:
            return "LOCAL_MODE"
        injected = self.overcurrent and self.state != State.RUNNING
        if (self.faults and not clearing) or injected:
            return "FAULT_ACTIVE"
        return None

    def _execute(self, request):
        command, arg = request.command, request.arg
        if command in ("HELLO", "STOP"):
            state = State.ESTOP if self.faults & 1 else State.FAULT if self.faults else State.DISARMED
            self._off(state)
            return ("OK", "SPS", 1) if command == "HELLO" else ("OK",)
        if command == "GET":
            return ("OK", *self.snapshot().fields())
        if command in ("ARM", "START", "SET_LOAD", "SET_REF", "CLEAR"):
            error = self._interlock(command == "CLEAR")
            if error:
                return "ERR", error
        required = {
            "ARM": (State.DISARMED,), "START": (State.ARMED,),
            "SET_LOAD": (State.RUNNING,), "SET_REF": (State.RUNNING,),
            "CLEAR": (State.ESTOP, State.FAULT), "RESET_E": (State.DISARMED,),
        }
        if self.state not in required[command]:
            return "ERR", "BAD_STATE"
        if command == "ARM":
            self._off(State.ARMED)
        elif command == "START":
            self._off(State.RUNNING)
        elif command == "SET_LOAD":
            if arg and self.limit == 0:
                return "ERR", "RANGE"
            self.load = arg
        elif command == "SET_REF":
            self.reference = arg
        elif command == "CLEAR":
            self.faults = 0
            self._off(State.DISARMED)
        elif command == "RESET_E":
            self.energy_j = 0.0
        return ("OK",)

    def respond(self, line):
        self.advance()
        if line is None:
            self._trip(16)
            return b""
        try:
            request = decode_request(line)
        except ProtocolError as exc:
            try:
                seq = number(fields(line)[0], 1, 65535)
            except ProtocolError:
                return b""
            return wire(seq, "ERR", exc.code)
        if request.seq == self.cached_seq:
            if line == self.cached_request:
                self.last_request = self.clock()
                return self.cached_response
            return wire(request.seq, "ERR", "SEQ_CONFLICT")
        self.last_request = self.clock()
        response = wire(request.seq, *self._execute(request))
        self.cached_seq, self.cached_request, self.cached_response = request.seq, line, response
        return response


class SimulatorTransport:
    def __init__(self, clock=monotonic, sleeper=sleep, seed=0, noise=False):
        self.clock, self.sleeper = clock, sleeper
        self.seed, self.noise = seed, noise
        self.sim = None
        self.framer = Framer()
        self.replies = deque()
        self.delay = 0.0
        self.drop = self.malformed = self.duplicate = 0
        self.connected = False

    def open(self):
        self.sim = Simulator(self.clock, self.seed, self.noise)
        self.framer = Framer()
        self.replies.clear()
        self.delay = 0.0
        self.drop = self.malformed = self.duplicate = 0
        self.connected = True

    def close(self):
        self.connected = False
        self.replies.clear()

    def inject(self, name, value):
        if name == "unplug":
            self.close()
        elif name == "timeout":
            self.drop = 2
        elif name in ("malformed", "duplicate"):
            setattr(self, name, 1)
        elif name == "delay":
            self.delay = max(0.0, float(value))
        else:
            self.sim.inject(name, value)

    def _check(self):
        if not self.connected:
            raise OSError("Simülasyon bağlantısı kesildi")

    def write(self, data):
        self._check()
        for line in self.framer.feed(data):
            response = self.sim.respond(line)
            if self.drop:
                self.drop -= 1
                continue
            if self.malformed:
                self.malformed -= 1
                response = b"1,OK,\xff\n"
            if self.duplicate:
                self.duplicate -= 1
                response += response
            if response:
                self.replies.append((self.clock() + self.delay, response))

    def read(self, size, timeout):
        self._check()
        now = self.clock()
        if not self.replies:
            self.sleeper(timeout)
            return b""
        due, response = self.replies[0]
        if due > now:
            self.sleeper(min(timeout, due - now))
        if self.clock() + 1e-9 < due:
            return b""
        self.replies.popleft()
        if len(response) > size:
            self.replies.appendleft((due, response[size:]))
        return response[:size]


