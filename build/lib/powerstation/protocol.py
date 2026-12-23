"""Strict ASCII framing and validation shared by both ends of the simulator."""
import re
from dataclasses import dataclass

from .models import State, Telemetry

MAX_LINE = 128
UINT32 = 2**32 - 1
COMMANDS = frozenset(("HELLO", "GET", "ARM", "START", "SET_LOAD", "SET_REF",
                      "STOP", "CLEAR", "RESET_E"))
SET_COMMANDS = frozenset(("SET_LOAD", "SET_REF"))
TOKEN = re.compile(r"[A-Z][A-Z0-9_]*")
UNSIGNED = re.compile(r"[0-9]+")
SIGNED = re.compile(r"-?[0-9]+")


class ProtocolError(ValueError):
    def __init__(self, message, code="BAD_FORMAT"):
        super().__init__(message)
        self.code = code


def number(value, low, high):
    if not (SIGNED if low < 0 else UNSIGNED).fullmatch(value):
        raise ProtocolError("Geçersiz ondalık tam sayı")
    result = int(value)
    if not low <= result <= high:
        raise ProtocolError("Tam sayı aralık dışında", "RANGE")
    return result


class Framer:
    """Hold at most one line. None represents an overlong frame."""
    def __init__(self):
        self.buffer = bytearray()
        self.discard = False

    def feed(self, chunk):
        for byte in chunk:
            if self.discard:
                if byte == 10:
                    self.discard = False
                continue
            self.buffer.append(byte)
            if byte == 10:
                line = bytes(self.buffer)
                self.buffer.clear()
                yield line
            elif len(self.buffer) == MAX_LINE:
                self.buffer.clear()
                self.discard = True
                yield None


def fields(line):
    if not 1 <= len(line) <= MAX_LINE or not line.endswith(b"\n"):
        raise ProtocolError("Satır sınırı veya sonlandırıcı geçersiz")
    try:
        content = line[:-1].removesuffix(b"\r").decode("ascii", "strict")
    except UnicodeDecodeError as exc:
        raise ProtocolError("Satır ASCII değil") from exc
    result = content.split(",")
    if any(not field or not field.isprintable() for field in result):
        raise ProtocolError("Boş veya geçersiz alan")
    return result


@dataclass(frozen=True, slots=True)
class Request:
    seq: int
    command: str
    arg: int | None = None

    def encode(self):
        return wire(self.seq, self.command, *(() if self.arg is None else (self.arg,)))


@dataclass(frozen=True, slots=True)
class Response:
    seq: int
    status: str
    payload: tuple[str, ...]


def wire(*parts):
    return (",".join(map(str, parts)) + "\n").encode("ascii")


def decode_request(line):
    seq, *parts = fields(line)
    seq = number(seq, 1, 65535)
    if not parts or not TOKEN.fullmatch(parts[0]):
        raise ProtocolError("Komut biçimi geçersiz")
    command, *args = parts
    if command not in COMMANDS:
        raise ProtocolError("Komut tanınmadı", "UNKNOWN_CMD")
    if len(args) != int(command in SET_COMMANDS):
        raise ProtocolError("Komut alan sayısı geçersiz")
    arg = number(args[0], 0, 1000) if args else None
    return Request(seq, command, arg)


def decode_response(line):
    head, *parts = fields(line)
    seq = number(head, 1, 65535)
    if not parts or parts[0] not in ("OK", "ERR"):
        raise ProtocolError("Cevap durumu geçersiz")
    status, *payload = parts
    if status == "ERR" and (len(payload) != 1 or not TOKEN.fullmatch(payload[0])):
        raise ProtocolError("ERR alanları geçersiz")
    return Response(seq, status, tuple(payload))


def decode_get(payload):
    if len(payload) != 12:
        raise ProtocolError("GET alan sayısı 12 olmalı")
    tick, bus, current, power, energy, ref, limit, load, duty, state, faults, valid = payload
    try:
        state = State(state)
    except ValueError as exc:
        raise ProtocolError("Bilinmeyen cihaz durumu") from exc
    return Telemetry(
        number(tick, 0, UINT32), number(bus, 0, UINT32),
        number(current, -(2**31), 2**31 - 1), number(power, -(2**31), 2**31 - 1),
        number(energy, -(2**63), 2**63 - 1), number(ref, 0, UINT32),
        number(limit, 0, 250), number(load, 0, 1000), number(duty, 0, 1000),
        state, number(faults, 0, UINT32), bool(number(valid, 0, 1)),
    )


def next_seq(seq):
    return seq % 65535 + 1
