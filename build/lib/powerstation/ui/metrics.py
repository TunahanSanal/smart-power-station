from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Metric:
    key: str
    name: str
    unit: str
    scale: int
    precision: int
    chart: bool = False


METRICS = (
    Metric("bus_mV", "Bus gerilimi", "V", 1000, 3, True),
    Metric("avg_mA", "Ortalama akım", "mA", 1, 0, True),
    Metric("downstream_mW", "Güç", "W", 1000, 3, True),
    Metric("energy_mJ", "Enerji", "J", 1000, 3),
    Metric("ref_mV", "RC referansı", "V", 1000, 3),
    Metric("limit_mA", "Fiziksel limit", "mA", 1, 0),
)


def enabled_metrics(config):
    flags = {"downstream_mW": config.show_power, "energy_mJ": config.show_energy}
    return tuple(metric for metric in METRICS if flags.get(metric.key, True))
