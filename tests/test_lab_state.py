# ruff: noqa: S101
"""تست‌های LabState: اعتبارسنجی، رفت‌وبرگشت config و اتصال به run_case."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from acsim.lab_state import LabState
from acsim.simulation import run_case
from acsim.weather.csv_weather import CsvWeatherRecord


def test_defaults_are_valid_and_map_to_run_case_config():
    state = LabState()
    assert state.validate() == []
    config = state.to_config()
    for section in ("simulation", "room", "ac", "comfort", "mpc"):
        assert section in config
    assert config["simulation"]["duration_hours"] == 24.0
    assert config["ac"]["fixed_speed"]["cooling_capacity_w"] == 7034.0
    assert config["ac"]["inverter"]["max_cooling_capacity_w"] == 7034.0
    assert config["comfort"]["deadband_c"] == 0.6


def test_from_config_roundtrip_preserves_fields():
    original = LabState(
        duration_hours=6.0,
        dt_minutes=15.0,
        initial_indoor_c=31.0,
        ac_kind="inverter",
        cooling_capacity_w=5200.0,
        input_power_w=1700.0,
        controller_type="mpc",
        strategy="scheduled",
        use_economizer=True,
        tariff_per_kwh=2500.0,
    )
    restored = LabState.from_config(original.to_config(), ac_kind="inverter")
    for name in (
        "duration_hours",
        "dt_minutes",
        "initial_indoor_c",
        "ac_kind",
        "cooling_capacity_w",
        "input_power_w",
        "controller_type",
        "strategy",
        "use_economizer",
        "tariff_per_kwh",
    ):
        assert getattr(restored, name) == getattr(original, name), name


def test_validation_rejects_bad_values():
    bad = LabState(
        ua_w_per_k=-10.0,
        dt_minutes=0.0,
        controller_type="turbo",
        min_fraction=1.5,
        tariff_per_kwh=-5.0,
    )
    errors = bad.validate()
    joined = " ".join(errors)
    assert "ua_w_per_k" in joined
    assert "dt_minutes" in joined
    assert "controller_type" in joined
    assert "min_fraction" in joined
    assert "tariff_per_kwh" in joined
    with pytest.raises(ValueError, match="نامعتبر"):
        bad.to_config()


def test_validation_rejects_bool_numbers_and_unknown_power():
    state = LabState(duration_hours=True)  # type: ignore[arg-type]
    assert any("duration_hours" in e for e in state.validate())
    unknown = LabState(input_power_w=0.0)
    assert any("input_power_w" in e for e in unknown.validate())
    unknown_ok = LabState(input_power_w=0.0, power_unknown=True)
    assert not any("input_power_w" in e for e in unknown_ok.validate())


def test_from_dict_rejects_unknown_keys():
    with pytest.raises(ValueError, match="ناشناخته"):
        LabState.from_dict({"nonexistent_field": 1})
    state = LabState.from_dict({"duration_hours": 12.0})
    assert state.duration_hours == 12.0
    assert LabState.from_dict(state.to_dict()).to_dict() == state.to_dict()


def test_labstate_config_runs_in_simulation_engine():
    state = LabState(
        duration_hours=6.0,
        dt_minutes=15.0,
        initial_indoor_c=31.0,
        controller_type="mpc",
    )
    base = datetime(2026, 7, 1, 12, 0)
    records = [
        CsvWeatherRecord(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=38.0,
            ghi_wh_m2=500.0,
        )
        for i in range(6)
    ]
    _, summary = run_case(
        state.to_config(),
        "fixed_speed",
        "baseline",
        weather_records=records,
        controller_type="mpc",
    )
    assert summary["energy_kwh"] > 0.5
