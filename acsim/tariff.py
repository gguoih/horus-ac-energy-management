"""موتور تعرفه برق — تعرفه تخت و نوارهای زمان‌به‌کار (TOU) کاربرساخته.

نوارهای TOU فقط از ورودی کاربر (برچسب ``USER_PROVIDED``) یا داده رسمی
مستند می‌توانند بیایند؛ این ماژول هیچ جدول تعرفه رسمی را جعل نمی‌کند.
هزینه از روی سری انرژی (kWh) و ساعت روز هر گام محاسبه می‌شود.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass


def _check_price(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} باید عدد باشد.")
    price = float(value)
    if not math.isfinite(price) or price < 0:
        raise ValueError(f"{name} باید متناهی و نامنفی باشد.")
    return price


@dataclass(frozen=True)
class TouBand:
    start_hour: float
    end_hour: float
    price_per_kwh: float

    def __post_init__(self) -> None:
        for name in ("start_hour", "end_hour"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} باید عدد باشد.")
            if not math.isfinite(float(value)):
                raise ValueError(f"{name} باید متناهی باشد.")
        if not (0.0 <= float(self.start_hour) < float(self.end_hour) <= 24.0):
            raise ValueError("نوار TOU باید ۰ ≤ شروع < پایان ≤ ۲۴ باشد.")
        _check_price(self.price_per_kwh, "price_per_kwh")

    def contains(self, hour_of_day: float) -> bool:
        return float(self.start_hour) <= hour_of_day < float(self.end_hour)


@dataclass
class TariffPlan:
    name: str = "flat"
    flat_per_kwh: float = 0.0
    tou_bands: tuple[TouBand, ...] = ()
    currency: str = "IRR"
    provenance: str = "ASSUMED"

    def __post_init__(self) -> None:
        self.flat_per_kwh = _check_price(self.flat_per_kwh, "flat_per_kwh")
        bands = tuple(self.tou_bands or ())
        for band in bands:
            if not isinstance(band, TouBand):
                raise TypeError("tou_bands باید فقط TouBand باشند.")
        ordered = sorted(bands, key=lambda b: float(b.start_hour))
        for prev, cur in itertools.pairwise(ordered):
            if float(cur.start_hour) < float(prev.end_hour):
                raise ValueError("نوارهای TOU نباید با هم هم‌پوشانی داشته باشند.")
        self.tou_bands = tuple(ordered)

    def price_at(self, hour_of_day: float) -> float:
        if isinstance(hour_of_day, bool) or not isinstance(hour_of_day, (int, float)):
            raise TypeError("hour_of_day باید عدد باشد.")
        if not math.isfinite(float(hour_of_day)):
            raise ValueError("hour_of_day باید متناهی باشد.")
        hour = float(hour_of_day) % 24.0
        for band in self.tou_bands:
            if band.contains(hour):
                return float(band.price_per_kwh)
        return float(self.flat_per_kwh)

    def cost_for_steps(
        self,
        hours_of_day: Sequence[float],
        energy_kwh: Sequence[float],
    ) -> float:
        return sum(row["cost"] for row in self.cost_breakdown(hours_of_day, energy_kwh))

    def cost_breakdown(
        self,
        hours_of_day: Sequence[float],
        energy_kwh: Sequence[float],
    ) -> list[dict[str, float]]:
        hours = list(hours_of_day)
        energies = list(energy_kwh)
        if len(hours) != len(energies):
            raise ValueError("طول hours_of_day و energy_kwh باید برابر باشد.")
        rows: list[dict[str, float]] = []
        for hour, energy in zip(hours, energies, strict=True):
            if isinstance(energy, bool) or not isinstance(energy, (int, float)):
                raise TypeError("energy_kwh باید عدد باشد.")
            energy_f = float(energy)
            if not math.isfinite(energy_f) or energy_f < 0:
                raise ValueError("energy_kwh باید متناهی و نامنفی باشد.")
            price = self.price_at(hour)
            rows.append(
                {
                    "hour_of_day": float(hour) % 24.0,
                    "energy_kwh": energy_f,
                    "price_per_kwh": price,
                    "cost": energy_f * price,
                }
            )
        return rows

    def flat_cost(self, total_kwh: float) -> float:
        if isinstance(total_kwh, bool) or not isinstance(total_kwh, (int, float)):
            raise TypeError("total_kwh باید عدد باشد.")
        total = float(total_kwh)
        if not math.isfinite(total) or total < 0:
            raise ValueError("total_kwh باید متناهی و نامنفی باشد.")
        return total * float(self.flat_per_kwh)
