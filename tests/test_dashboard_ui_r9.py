# ruff: noqa: S101
"""تست‌های R9: ماژول‌های dashboard_ui و قراردادهای استخراج‌شده (بدون مرورگر)."""

from __future__ import annotations

import pandas as pd

from acsim.lab_state import LabState
from acsim.tariff import HOUSEHOLD_REGIONS_1405, IRAN_1405_SUPPLY_COST_IRR_PER_KWH
from acsim.weather.epw_parser import WEATHER_PROFILES
from dashboard_ui.charts import (
    build_energy_comparison_figure,
    build_experiment_energy_figure,
    build_temperature_figure,
)
from dashboard_ui.helpers import (
    HOUSEHOLD_REGION_LABELS_FA,
    WEATHER_PROFILE_LABELS_FA,
    format_energy,
    positive_or_none,
    safe_float,
)
from dashboard_ui.lab_helpers import (
    lab_experiment_row,
    lab_run_cost,
    lab_weather_records,
    load_profile_records,
)


def test_display_helpers() -> None:
    assert safe_float("2.5") == 2.5
    assert safe_float("نامعتبر", 7.0) == 7.0
    assert safe_float(None, 1.0) == 1.0
    assert positive_or_none(3) == 3.0
    assert positive_or_none(0) is None
    assert positive_or_none(-2) is None
    assert positive_or_none("x") is None
    assert format_energy(1.23456) == "1.235 kWh"


def test_selector_labels_cover_engine_values() -> None:
    assert set(WEATHER_PROFILE_LABELS_FA) == set(WEATHER_PROFILES)
    assert set(HOUSEHOLD_REGION_LABELS_FA) == set(HOUSEHOLD_REGIONS_1405)


def test_chart_builders() -> None:
    df_sum = pd.DataFrame(
        [
            {"ac_kind": "fixed_speed", "strategy": "baseline", "energy_kwh": 10.0},
            {"ac_kind": "inverter", "strategy": "scheduled", "energy_kwh": 8.0},
        ]
    )
    fig = build_energy_comparison_figure(df_sum)
    assert len(fig.data) == 1
    assert list(fig.data[0].y) == [10.0, 8.0]

    df_exp = pd.DataFrame(
        [{"label": "legacy", "energy_kwh": 5.0}, {"label": "pid", "energy_kwh": 4.0}]
    )
    fig_bar = build_experiment_energy_figure(df_exp, "مقایسه کنترلرها")
    assert len(fig_bar.data) == 1

    df_last = pd.DataFrame([{"time_h": 0.0, "indoor_c": 30.0, "setpoint_c": 25.0}])
    fig_line = build_temperature_figure(df_last)
    assert len(fig_line.data) == 2


def test_lab_helpers() -> None:
    records = lab_weather_records(2.0)
    assert len(records) == 3
    row = lab_experiment_row(
        "legacy",
        {
            "energy_kwh": 3.0,
            "mean_indoor_c": 27.0,
            "final_indoor_c": 26.0,
            "occupied_overtemp_degree_hours": 0.5,
            "compressor_starts": 4,
        },
    )
    assert row["label"] == "legacy"
    assert row["compressor_starts"] == 4

    state = LabState(tariff_per_kwh=100.0)
    rows = [{"time_h": 0.0, "power_w": 1000.0, "dt_h": 1.0}]
    assert lab_run_cost(state, rows, 0.0) == 100.0
    supply_cost = lab_run_cost(
        state, rows, 0.0, flat_override=IRAN_1405_SUPPLY_COST_IRR_PER_KWH
    )
    assert supply_cost == IRAN_1405_SUPPLY_COST_IRR_PER_KWH
    assert lab_run_cost(state, [], 0.0) is None
    assert (
        lab_run_cost(state, [{"time_h": 0.0, "power_w": None, "dt_h": 1.0}], 0.0)
        is None
    )


def test_load_profile_records_cached() -> None:
    records = load_profile_records("kashan")
    assert len(records) == 8760
    assert load_profile_records("kashan") is records
