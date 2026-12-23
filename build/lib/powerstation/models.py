from dataclasses import dataclass
from enum import StrEnum


class State(StrEnum):
    BOOT = "BOOT"
    DISARMED = "DISARMED"
    ARMED = "ARMED"
    RUNNING = "RUNNING"
    FAULT = "FAULT"
    ESTOP = "ESTOP"


class Link(StrEnum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    ONLINE = "ONLINE"
    DEGRADED = "DEGRADED"


class Source(StrEnum):
    SIM = "SIM"
    REAL = "REAL"


@dataclass(frozen=True, slots=True)
class Telemetry:
    tick_ms: int
    bus_mV: int
    avg_mA: int
    downstream_mW: int
    energy_mJ: int
    ref_mV: int
    limit_mA: int
    load_permille: int
    ref_permille: int
    state: State
    fault_bits: int
    valid: bool

    def fields(self):
        return (
            self.tick_ms, self.bus_mV, self.avg_mA, self.downstream_mW,
            self.energy_mJ, self.ref_mV, self.limit_mA, self.load_permille,
            self.ref_permille, self.state, self.fault_bits, int(self.valid),
        )


@dataclass(frozen=True, slots=True)
class Sample:
    telemetry: Telemetry
    received_at: float
    elapsed: float
    host_time: str
    session_id: str
    source: Source


FAULTS = {
    1: "Fiziksel stop", 2: "Watchdog zaman aşımı", 4: "Ortalama akım limit üstü",
    8: "Sensör verisi eski veya I²C hatası", 16: "RX taşması",
}
ERRORS = {
    "BAD_FORMAT": "Paket biçimi geçersiz",
    "UNKNOWN_CMD": "Komut tanınmadı",
    "RANGE": "Değer izin verilen aralık dışında",
    "BAD_STATE": "Cihaz durumu bu komuta izin vermiyor",
    "FAULT_ACTIVE": "Cihaz arızası etkin",
    "ESTOP_ACTIVE": "Fiziksel stop etkin veya kilitli",
    "SENSOR_INVALID": "Sensör verisi geçersiz",
    "LOCAL_MODE": "Cihaz yerel modda",
    "UNSUPPORTED": "Komut desteklenmiyor",
    "BUSY": "Cihaz meşgul",
    "SEQ_CONFLICT": "Sıra numarası çakıştı",
}


def describe_faults(bits):
    names = [name for bit, name in FAULTS.items() if bits & bit]
    unknown = bits & ~sum(FAULTS)
    if unknown:
        names.append(f"Bilinmeyen bitler 0x{unknown:X}")
    return " · ".join(names)
