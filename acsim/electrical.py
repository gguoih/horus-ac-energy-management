"""مدل الکتریکی کولر گازی — جریان، توان راکتیو، افت ولتاژ کابل و انرژی.

ولتاژ نامی تک‌فاز ۲۲۰ ولت و مقاومت مخصوص مس در ۲۰ درجه سانتی‌گراد
(0.0175 Ω·mm²/m) فرض‌های پیش‌فرض با برچسب ``ASSUMED`` هستند و باید با
مشخصات واقعی محل نصب جایگزین شوند. تولید معکوس (تزریق توان به شبکه)
در این مدل پشتیبانی نمی‌شود.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

DEFAULT_VOLTAGE_V = 220.0
COPPER_RESISTIVITY_OHM_MM2_PER_M = 0.0175
DEFAULT_POWER_FACTOR = 0.85


def _number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} باید عدد باشد.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} باید متناهی باشد.")
    return number


def _power_factor(power_factor: float) -> float:
    pf = _number(power_factor, "power_factor")
    if not (0.0 < pf <= 1.0):
        raise ValueError("power_factor باید در بازه (۰، ۱] باشد.")
    return pf


def _non_negative_power(active_w: float) -> float:
    power = _number(active_w, "active_w")
    if power < 0:
        raise ValueError("active_w نباید منفی باشد (تزریق توان پشتیبانی نمی‌شود).")
    return power


@dataclass(frozen=True)
class ElectricalPoint:
    active_power_w: float
    apparent_power_va: float
    reactive_power_var: float
    current_a: float
    power_factor: float


def electrical_point(
    active_w: float,
    voltage_v: float = DEFAULT_VOLTAGE_V,
    power_factor: float = DEFAULT_POWER_FACTOR,
    phases: int = 1,
) -> ElectricalPoint:
    power = _non_negative_power(active_w)
    voltage = _number(voltage_v, "voltage_v")
    if voltage <= 0:
        raise ValueError("voltage_v باید مثبت باشد.")
    pf = _power_factor(power_factor)
    if phases not in (1, 3):
        raise ValueError("phases باید ۱ یا ۳ باشد.")
    apparent = power / pf
    reactive = power * math.tan(math.acos(pf)) if pf < 1.0 else 0.0
    if phases == 1:
        current = apparent / voltage
    else:
        current = apparent / (math.sqrt(3.0) * voltage)
    return ElectricalPoint(
        active_power_w=power,
        apparent_power_va=apparent,
        reactive_power_var=reactive,
        current_a=current,
        power_factor=pf,
    )


def current_from_power(
    active_w: float,
    voltage_v: float = DEFAULT_VOLTAGE_V,
    power_factor: float = DEFAULT_POWER_FACTOR,
    phases: int = 1,
) -> float:
    return electrical_point(active_w, voltage_v, power_factor, phases).current_a


def cable_resistance_ohm(
    length_m: float,
    cross_section_mm2: float,
    resistivity_ohm_mm2_per_m: float = COPPER_RESISTIVITY_OHM_MM2_PER_M,
) -> float:
    length = _number(length_m, "length_m")
    section = _number(cross_section_mm2, "cross_section_mm2")
    resistivity = _number(resistivity_ohm_mm2_per_m, "resistivity_ohm_mm2_per_m")
    if length < 0:
        raise ValueError("length_m نباید منفی باشد.")
    if section <= 0:
        raise ValueError("cross_section_mm2 باید مثبت باشد.")
    if resistivity <= 0:
        raise ValueError("resistivity باید مثبت باشد.")
    return resistivity * length / section


def voltage_drop_v(
    current_a: float,
    length_m: float,
    cross_section_mm2: float,
    resistivity_ohm_mm2_per_m: float = COPPER_RESISTIVITY_OHM_MM2_PER_M,
) -> float:
    current = _number(current_a, "current_a")
    if current < 0:
        raise ValueError("current_a نباید منفی باشد.")
    one_way = cable_resistance_ohm(
        length_m, cross_section_mm2, resistivity_ohm_mm2_per_m
    )
    return current * 2.0 * one_way


def integrate_energy_kwh(
    power_w: Sequence[float],
    dt_hours: float | Sequence[float],
) -> float:
    powers = [_non_negative_power(p) for p in power_w]
    if isinstance(dt_hours, bool):
        raise TypeError("dt_hours نباید bool باشد.")
    if isinstance(dt_hours, (int, float)):
        steps = [float(dt_hours)] * len(powers)
    else:
        steps = [_number(d, "dt_hours") for d in dt_hours]
    if len(steps) != len(powers):
        raise ValueError("طول power_w و dt_hours باید برابر باشد.")
    if any(d < 0 for d in steps):
        raise ValueError("dt_hours نباید منفی باشد.")
    return sum(p * d for p, d in zip(powers, steps, strict=True)) / 1000.0


def peak_demand_kw(power_w: Sequence[float]) -> float:
    powers = [_non_negative_power(p) for p in power_w]
    if not powers:
        return 0.0
    return max(powers) / 1000.0


def load_summary(
    power_w: Sequence[float],
    dt_hours: float | Sequence[float],
    voltage_v: float = DEFAULT_VOLTAGE_V,
    power_factor: float = DEFAULT_POWER_FACTOR,
    cable_length_m: float | None = None,
    cable_cross_section_mm2: float | None = None,
) -> dict[str, float]:
    powers = [_non_negative_power(p) for p in power_w]
    energy_kwh = integrate_energy_kwh(powers, dt_hours)
    peak_kw = peak_demand_kw(powers)
    peak_point = electrical_point(peak_kw * 1000.0, voltage_v, power_factor)
    summary: dict[str, float] = {
        "energy_kwh": energy_kwh,
        "peak_power_kw": peak_kw,
        "peak_current_a": peak_point.current_a,
        "peak_apparent_power_va": peak_point.apparent_power_va,
        "peak_reactive_power_var": peak_point.reactive_power_var,
    }
    if cable_length_m is not None and cable_cross_section_mm2 is not None:
        summary["peak_voltage_drop_v"] = voltage_drop_v(
            peak_point.current_a, cable_length_m, cable_cross_section_mm2
        )
    return summary
