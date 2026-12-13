"""Lab-page helpers extracted from app.py in R9 (behavior preserved)."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any

from acsim.lab_state import LabState
from acsim.tariff import TariffPlan, TouBand
from acsim.weather import load_weather_by_profile
from acsim.weather.csv_weather import CsvWeatherRecord

EPW_LAB_START_INDEX = 4704


def lab_weather_records(duration_hours: float) -> list[CsvWeatherRecord]:
    base = datetime(2026, 7, 1, 12, 0)
    count = math.ceil(duration_hours) + 1
    return [
        CsvWeatherRecord(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=38.0,
            ghi_wh_m2=500.0,
        )
        for i in range(max(count, 2))
    ]


@lru_cache(maxsize=6)
def load_profile_records(profile: str) -> tuple[Any, ...]:
    return tuple(load_weather_by_profile(profile).records)


def lab_experiment_row(label: str, summary: dict) -> dict:
    return {
        "label": label,
        "energy_kwh": summary.get("energy_kwh"),
        "mean_indoor_c": summary.get("mean_indoor_c"),
        "final_indoor_c": summary.get("final_indoor_c"),
        "occupied_overtemp_degree_hours": summary.get("occupied_overtemp_degree_hours"),
        "compressor_starts": summary.get("compressor_starts"),
    }


def lab_run_cost(
    state: LabState,
    rows: list,
    peak_price: float,
    flat_override: float | None = None,
) -> float | None:
    if not rows:
        return None
    hours: list[float] = []
    energies: list[float] = []
    for row in rows:
        if row.get("power_w") is None:
            return None
        hours.append((12.0 + float(row["time_h"])) % 24.0)
        energies.append(float(row["power_w"]) * float(row["dt_h"]) / 1000.0)
    bands = (
        (TouBand(12.0, 18.0, float(peak_price)),)
        if peak_price and float(peak_price) > 0
        else ()
    )
    flat = (
        float(state.tariff_per_kwh) if flat_override is None else float(flat_override)
    )
    plan = TariffPlan(
        flat_per_kwh=flat,
        tou_bands=bands,
        provenance="USER_PROVIDED" if bands else "ASSUMED",
    )
    return plan.cost_for_steps(hours, energies)
