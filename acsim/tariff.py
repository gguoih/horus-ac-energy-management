"""موتور تعرفه برق — تعرفه تخت و نوارهای زمان‌به‌کار (TOU) کاربرساخته.

نوارهای TOU فقط از ورودی کاربر (برچسب ``USER_PROVIDED``) یا داده رسمی
مستند می‌توانند بیایند؛ این ماژول هیچ جدول تعرفه رسمی را جعل نمی‌کند.
هزینه از روی سری انرژی (kWh) و ساعت روز هر گام محاسبه می‌شود.

تعرفه پلکانی خانگی ۱۴۰۵ برای بازه «تا الگوی مصرف» (جداول ۱-۱ ابلاغیه) در
این ماژول پیاده شده و با برچسب ``REFERENCE_DATA`` ارائه می‌شود. جداول
«پرمصرف» (بند ۱-۲ ابلاغیه) هنوز پیاده نشده‌اند؛ ضریب‌های اعمال تعرفه آن‌ها
بین آینه‌های متن ابلاغیه یکسان نیست و تا تطبیق با متن رسمی، مصرف بالاتر
از حد بالای جدول زیر الگو صریحاً خطا می‌دهد (فاز 5c)، نه اینکه حدس زده شود.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass

IRAN_1405_SUPPLY_COST_IRR_PER_KWH = 13256.0
IRAN_1405_TARIFF_EFFECTIVE_DATE = "1405-02-01"
IRAN_1405_TARIFF_CIRCULAR_NUMBER = "1404/110406/100"
IRAN_1405_TARIFF_PROVENANCE = "REFERENCE_DATA"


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


def iran_tavanir_supply_cost_1405() -> TariffPlan:
    """Tavanir 1405 electricity supply-cost base price (IRR/kWh).

    Returns a flat ``TariffPlan`` at the official supply cost from the
    Ministry of Energy circular ``1404/110406/100`` (dated 1404/12/26,
    effective 1405/02/01), labeled ``REFERENCE_DATA``.

    This is the base supply cost only — NOT a final residential bill.
    Household bills apply volume-step multipliers (consumption-pattern
    tiers and hot-region tables) on top of this base; see
    ``household_tariff_1405`` for the up-to-pattern stepped tables.
    """
    return TariffPlan(
        name="tavanir-supply-cost-1405",
        flat_per_kwh=IRAN_1405_SUPPLY_COST_IRR_PER_KWH,
        currency="IRR",
        provenance=IRAN_1405_TARIFF_PROVENANCE,
    )


HOUSEHOLD_REGIONS_1405 = ("ordinary", "hot1", "hot2", "hot3", "hot4")


@dataclass(frozen=True)
class HouseholdBand1405:
    """One up-to-pattern monthly-consumption band of the 1405 circular."""

    lower_kwh: float
    upper_kwh: float
    multiplier: float

    def __post_init__(self) -> None:
        for name in ("lower_kwh", "upper_kwh", "multiplier"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} باید عدد باشد.")
            if not math.isfinite(float(value)):
                raise ValueError(f"{name} باید متناهی باشد.")
        if not (0.0 <= float(self.lower_kwh) < float(self.upper_kwh)):
            raise ValueError("باند مصرف باید ۰ ≤ پایین < بالا باشد.")
        if float(self.multiplier) <= 0:
            raise ValueError("multiplier باید مثبت باشد.")


_HOUSEHOLD_BANDS_1405: dict[str, tuple[HouseholdBand1405, ...]] = {
    "ordinary": (
        HouseholdBand1405(0.0, 100.0, 0.146),
        HouseholdBand1405(100.0, 200.0, 0.17),
        HouseholdBand1405(200.0, 300.0, 0.365),
    ),
    "hot4": (
        HouseholdBand1405(0.0, 100.0, 0.128),
        HouseholdBand1405(100.0, 200.0, 0.151),
        HouseholdBand1405(200.0, 300.0, 0.26),
        HouseholdBand1405(300.0, 450.0, 0.42),
    ),
    "hot3": (HouseholdBand1405(0.0, 600.0, 0.122),),
    "hot2": (
        HouseholdBand1405(0.0, 1000.0, 0.107),
        HouseholdBand1405(1000.0, 1500.0, 0.25),
    ),
    "hot1": (
        HouseholdBand1405(0.0, 1000.0, 0.048),
        HouseholdBand1405(1000.0, 2000.0, 0.054),
        HouseholdBand1405(2000.0, 2500.0, 0.06),
    ),
}


def _household_bands_1405(
    region: str, hot_season: bool
) -> tuple[HouseholdBand1405, ...]:
    if region not in HOUSEHOLD_REGIONS_1405:
        raise ValueError(
            f"منطقه خانگی نامعتبر است: {region!r} (مجاز: {HOUSEHOLD_REGIONS_1405})."
        )
    if region == "ordinary" or not hot_season:
        return _HOUSEHOLD_BANDS_1405["ordinary"]
    return _HOUSEHOLD_BANDS_1405[region]


def household_tariff_1405(
    region: str, hot_season: bool, monthly_kwh: float
) -> dict[str, object]:
    """2025/1405 household bill up to the consumption pattern (bands 1-1).

    Args:
        region: One of ``HOUSEHOLD_REGIONS_1405``. Hot-region tables apply
            only in hot months; in non-hot months hot regions use the
            ordinary table (circular section 1-1-1), as does the ordinary
            region in every month.
        hot_season: True during the hot months of the region.
        monthly_kwh: Average monthly consumption in kWh/month.

    Returns:
        Breakdown dict with per-band kWh, price (IRR/kWh = multiplier x
        supply cost) and cost, plus ``total_cost_irr`` and provenance
        ``REFERENCE_DATA``.

    Raises:
        ValueError: Unknown region, negative/non-finite consumption, or
            consumption above the up-to-pattern table. The over-pattern
            (high-consumption) tables of circular section 1-2 are Phase 5c
            and are never extrapolated.
    """
    if not isinstance(hot_season, bool):
        raise TypeError("hot_season باید bool باشد.")
    if isinstance(monthly_kwh, bool) or not isinstance(monthly_kwh, (int, float)):
        raise TypeError("monthly_kwh باید عدد باشد.")
    total = float(monthly_kwh)
    if not math.isfinite(total) or total < 0:
        raise ValueError("monthly_kwh باید متناهی و نامنفی باشد.")
    bands = _household_bands_1405(region, hot_season)
    table_limit = bands[-1].upper_kwh
    if total > table_limit:
        raise ValueError(
            f"مصرف ماهانه {total} بالاتر از حد جدول زیر الگو ({table_limit}) "
            "است؛ جداول پرمصرف بند ۱-۲ ابلاغیه هنوز پیاده نشده‌اند (فاز 5c)."
        )
    rows: list[dict[str, float]] = []
    cost_total = 0.0
    for band in bands:
        in_band = max(0.0, min(total, band.upper_kwh) - band.lower_kwh)
        if in_band <= 0.0:
            continue
        price = band.multiplier * IRAN_1405_SUPPLY_COST_IRR_PER_KWH
        cost = in_band * price
        cost_total += cost
        rows.append(
            {
                "lower_kwh": band.lower_kwh,
                "upper_kwh": band.upper_kwh,
                "kwh_in_band": in_band,
                "multiplier": band.multiplier,
                "price_per_kwh_irr": price,
                "cost_irr": cost,
            }
        )
    return {
        "region": region,
        "hot_season": hot_season,
        "monthly_kwh": total,
        "supply_cost_irr_per_kwh": IRAN_1405_SUPPLY_COST_IRR_PER_KWH,
        "effective_date": IRAN_1405_TARIFF_EFFECTIVE_DATE,
        "bands": rows,
        "total_cost_irr": cost_total,
        "provenance": IRAN_1405_TARIFF_PROVENANCE,
    }


def household_monthly_cost_1405(
    region: str, hot_season: bool, monthly_kwh: float
) -> float:
    """Total 1405 household bill in IRR for one average month."""
    result = household_tariff_1405(region, hot_season, monthly_kwh)
    return float(result["total_cost_irr"])  # type: ignore[arg-type]
