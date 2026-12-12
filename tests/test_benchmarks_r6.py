# ruff: noqa: S101
"""تست‌های R6: سیم‌کشی DNI/DHI مسیر production و KPIهای بنچمارک."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from acsim.lab_state import LabState
from acsim.simulation import run_case
from acsim.thermal.room_model import (
    EnhancedRoom,
    Room,
    RoomParameters,
    WeatherConditions,
)
from acsim.weather.csv_weather import CsvWeatherRecord

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "run_benchmarks", REPO_ROOT / "scripts" / "run_benchmarks.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _config(duration_hours: float = 1.0, dt_minutes: float = 60) -> dict:
    config = json.loads((REPO_ROOT / "config.json").read_text(encoding="utf-8-sig"))
    config["simulation"]["duration_hours"] = duration_hours
    config["simulation"]["dt_minutes"] = dt_minutes
    return config


def _epw_like_records(hour: int, count: int = 3) -> list[SimpleNamespace]:
    base = datetime(2026, 7, 1, hour, 0)
    return [
        SimpleNamespace(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=35.0,
            ghi_wh_m2=900.0,
            dni_wh_m2=800.0,
            dhi_wh_m2=100.0,
            relative_humidity_pct=30.0,
            dew_point_c=15.0,
            atmospheric_pressure_pa=101325.0,
            wind_speed_ms=1.0,
        )
        for i in range(count)
    ]


def test_room_step_with_weather_matches_enhanced_room():
    weather = WeatherConditions(
        outdoor_dry_bulb_c=35.0,
        outdoor_wet_bulb_c=20.0,
        outdoor_relative_humidity_pct=30.0,
        outdoor_dew_point_c=15.0,
        atmospheric_pressure_pa=101325.0,
        dni_wh_m2=800.0,
        dhi_wh_m2=100.0,
        ghi_wh_m2=900.0,
        wind_speed_ms=1.0,
        wind_direction_deg=180.0,
        timestamp="2026-07-01T09:00:00",
    )
    compat = Room(
        180.0,
        4500.0,
        25.0,
        window_area_m2=4.0,
        latitude_deg=33.9667,
        longitude_deg=51.4801,
    )
    enhanced = EnhancedRoom(RoomParameters(window_area_m2=4.0), initial_indoor_c=25.0)
    compat_result = compat.step_with_weather(weather, 100.0, 0.0, 1.0)
    enhanced_result = enhanced.step(
        weather=weather,
        cooling_w=0.0,
        dt_hours=1.0,
        occupied=False,
        internal_gain_override_w=100.0,
    )
    assert compat_result.indoor_dry_bulb_c == pytest.approx(
        enhanced_result.indoor_dry_bulb_c
    )
    assert compat.last_solar_gain_w == pytest.approx(enhanced_result.solar_gain_w)
    assert compat.last_solar_gain_w > 0.0


def test_production_uses_timestamped_direct_radiation():
    morning_rows, _ = run_case(
        _config(), "fixed_speed", "baseline", weather_records=_epw_like_records(9)
    )
    night_rows, _ = run_case(
        _config(), "fixed_speed", "baseline", weather_records=_epw_like_records(0)
    )
    assert morning_rows[0]["dni_wh_m2"] == pytest.approx(800.0)
    assert morning_rows[0]["solar_gain_w"] > night_rows[0]["solar_gain_w"]


def test_solar_incidence_opt_out_restores_legacy_gain():
    incidence_rows, _ = run_case(
        _config(), "fixed_speed", "baseline", weather_records=_epw_like_records(9)
    )
    opt_out_config = _config()
    opt_out_config["room"]["use_solar_incidence"] = False
    opt_out_rows, _ = run_case(
        opt_out_config,
        "fixed_speed",
        "baseline",
        weather_records=_epw_like_records(9),
    )
    assert opt_out_rows[0]["solar_gain_w"] > incidence_rows[0]["solar_gain_w"]


def test_year_reset_tmyx_timestamps_use_hourly_spacing():
    # TMYx concatenates months from different years; timestamps jump
    # backwards at the boundary but records remain consecutive hours.
    stamps = [
        datetime(2020, 7, 31, 22, 0),
        datetime(2020, 7, 31, 23, 0),
        datetime(2015, 8, 1, 0, 0),
        datetime(2015, 8, 1, 1, 0),
        datetime(2015, 8, 1, 2, 0),
    ]
    temps = [30.0, 32.0, 34.0, 38.0, 36.0]
    records = [
        SimpleNamespace(
            timestamp=ts,
            dry_bulb_c=temp,
            ghi_wh_m2=0.0,
            dni_wh_m2=0.0,
            dhi_wh_m2=0.0,
        )
        for ts, temp in zip(stamps, temps, strict=True)
    ]
    rows, _ = run_case(
        _config(4, 60), "fixed_speed", "baseline", weather_records=records
    )
    assert [row["outdoor_c"] for row in rows] == temps[:4]


def test_ghi_only_records_keep_legacy_solar_fallback():
    base = datetime(2026, 7, 1, 9, 0)
    records = [
        CsvWeatherRecord(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=35.0,
            ghi_wh_m2=600.0,
        )
        for i in range(3)
    ]
    rows, _ = run_case(_config(), "fixed_speed", "baseline", weather_records=records)
    assert rows[0]["dni_wh_m2"] is None
    assert rows[0]["solar_gain_w"] > 0.0


def test_labstate_solar_fields_roundtrip():
    state = LabState(
        latitude_deg=35.689,
        longitude_deg=51.313,
        use_solar_incidence=False,
    )
    room_cfg = state.to_config()["room"]
    assert room_cfg["latitude_deg"] == 35.689
    assert room_cfg["longitude_deg"] == 51.313
    assert room_cfg["use_solar_incidence"] is False
    restored = LabState.from_config(state.to_config())
    assert restored.latitude_deg == 35.689
    assert restored.use_solar_incidence is False
    bad = LabState(latitude_deg=999.0)
    assert any("latitude_deg" in e for e in bad.validate())


def test_peak_15min_kw_bins_split_steps():
    runner = _load_runner()
    rows = [
        {"time_h": 0.0, "dt_h": 0.25, "power_w": 1000.0},
        {"time_h": 0.25, "dt_h": 0.25, "power_w": 2000.0},
        {"time_h": 0.5, "dt_h": 0.25, "power_w": 500.0},
    ]
    assert runner.peak_15min_kw(rows) == pytest.approx(2.0)
    unknown = [dict(rows[0], power_w=None)]
    assert runner.peak_15min_kw(unknown) is None


def test_select_hot_week_finds_hottest_window():
    runner = _load_runner()
    base = datetime(2026, 1, 1, 0, 0)
    records = []
    for i in range(24 * 20):
        temp = 40.0 if 24 * 10 <= i < 24 * 17 else 20.0
        records.append(
            SimpleNamespace(timestamp=base + timedelta(hours=i), dry_bulb_c=temp)
        )
    start, start_ts, mean_c = runner.select_hot_week(records)
    assert start == 24 * 10
    assert mean_c == pytest.approx(40.0)
    assert start_ts.startswith("2026-01-11")


def test_cost_kpis_never_extrapolates():
    runner = _load_runner()
    unknown = runner.cost_kpis(None)
    assert unknown["household_cost_irr_ordinary_assumed"] is None
    small = runner.cost_kpis(50.0)
    assert small["household_cost_irr_ordinary_assumed"] > 0.0
    huge = runner.cost_kpis(100.0)
    assert huge["household_cost_irr_ordinary_assumed"] is None
    assert "5c" in huge["household_cost_note"]


def test_benchmark_runner_reproducible_tiny_run():
    runner = _load_runner()
    kwargs = {
        "profiles": ["kashan"],
        "duration_hours": 2.0,
        "dt_minutes": 60.0,
        "controllers": ("legacy",),
        "include_devices": False,
    }
    first = runner.run_benchmark(**kwargs)
    second = runner.run_benchmark(**kwargs)
    assert first == second
    assert len(first["cases"]) == 4
    assert all(case["energy_kwh"] is not None for case in first["cases"])
