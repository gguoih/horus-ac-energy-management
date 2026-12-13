# ruff: noqa: S101
"""تست‌های R7: مشتق روی اندازه‌گیری PID، قیود SLSQP در MPC و Morris."""

import copy
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from acsim.controllers import MPCController, PIDController
from acsim.lab_state import LabState
from acsim.sensitivity import morris_screening, rank_parameters
from acsim.simulation import run_case
from acsim.weather.csv_weather import CsvWeatherRecord

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_pid_legacy_default_derivative_on_error():
    pid = PIDController(kp=0.0, ki=0.0, kd=1.0, setpoint_c=25.0)
    assert pid.compute(30.0, 0.25) == 0.0
    # error 5 -> 6: derivative on error = +1/0.25 = 4
    assert pid.compute(31.0, 0.25) == pytest.approx(4.0)


def test_pid_derivative_on_measurement_avoids_setpoint_kick():
    legacy = PIDController(kp=0.0, ki=0.0, kd=1.0, setpoint_c=25.0)
    on_meas = PIDController(
        kp=0.0,
        ki=0.0,
        kd=1.0,
        setpoint_c=25.0,
        derivative_on_measurement=True,
    )
    for pid in (legacy, on_meas):
        pid.compute(30.0, 0.25)
    # Setpoint step 25 -> 20 with constant measurement: legacy kicks,
    # on-measurement derivative stays zero.
    assert legacy.compute(30.0, 0.25, setpoint_c=20.0) > 0.0
    assert on_meas.compute(30.0, 0.25, setpoint_c=20.0) == pytest.approx(0.0)


def test_pid_derivative_filter_attenuates_spike():
    plain = PIDController(kp=0.0, ki=0.0, kd=1.0, setpoint_c=25.0)
    filtered = PIDController(
        kp=0.0,
        ki=0.0,
        kd=1.0,
        setpoint_c=25.0,
        derivative_filter_tau_hours=1.0,
    )
    for pid in (plain, filtered):
        pid.compute(25.0, 0.25)
    plain_out = plain.compute(29.0, 0.25)
    filtered_out = filtered.compute(29.0, 0.25)
    assert plain_out == pytest.approx(16.0)
    assert 0.0 < filtered_out < plain_out


def test_pid_invalid_filter_tau_rejected():
    with pytest.raises(ValueError, match="derivative_filter_tau_hours"):
        PIDController(derivative_filter_tau_hours=-1.0)


def test_mpc_energy_price_reduces_output():
    plain = MPCController(setpoint_c=25.0)
    priced = MPCController(setpoint_c=25.0, energy_price_irr_per_kwh=132560.0)
    out_plain = plain.compute(27.0, 38.0, dt_hours=0.25)
    out_priced = priced.compute(27.0, 38.0, dt_hours=0.25)
    assert out_priced <= out_plain


def test_mpc_slsqp_hot_room_safety_floor():
    mpc = MPCController(optimizer="slsqp", setpoint_c=25.0)
    assert mpc.compute(30.0, 38.0, dt_hours=0.25) >= 85.0


def test_mpc_slsqp_cold_room_no_cooling():
    mpc = MPCController(optimizer="slsqp", setpoint_c=25.0)
    assert mpc.compute(20.0, 30.0, dt_hours=0.25) == 0.0


def test_mpc_slsqp_rate_limit_respected():
    mpc = MPCController(optimizer="slsqp", setpoint_c=25.0, max_delta_pct_per_step=10.0)
    first = mpc.compute(30.0, 38.0, dt_hours=0.25)
    second = mpc.compute(25.0, 30.0, dt_hours=0.25)
    assert second >= first - 10.0 - 1e-6


def test_mpc_slsqp_min_off_blocks_restart():
    mpc = MPCController(optimizer="slsqp", setpoint_c=25.0, min_off_steps=3)
    assert mpc.compute(20.0, 38.0, dt_hours=0.25) == 0.0
    # Still inside min-off window: first step is locked off.
    assert mpc.compute(25.5, 38.0, dt_hours=0.25) == 0.0


def test_mpc_slsqp_min_on_keeps_output():
    mpc = MPCController(
        optimizer="slsqp",
        setpoint_c=25.0,
        min_on_steps=3,
        min_on_output_pct=25.0,
    )
    assert mpc.compute(30.0, 38.0, dt_hours=0.25) >= 85.0
    # Room now cold but min-on commitment holds output at the floor.
    assert mpc.compute(24.0, 30.0, dt_hours=0.25) >= 25.0


def test_mpc_invalid_optimizer_options_rejected():
    with pytest.raises(ValueError, match="optimizer"):
        MPCController(optimizer="banana")
    with pytest.raises(ValueError, match="min_on_steps"):
        MPCController(min_on_steps=-1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="max_delta_pct_per_step"):
        MPCController(max_delta_pct_per_step=0.0)
    with pytest.raises(ValueError, match="energy_price_irr_per_kwh"):
        MPCController(energy_price_irr_per_kwh=-5.0)


def test_labstate_r7_fields_roundtrip():
    state = LabState(
        mpc_optimizer="slsqp",
        mpc_min_on_steps=2,
        mpc_max_delta_pct_per_step=40.0,
        mpc_energy_price_irr_per_kwh=13256.0,
        pid_kp=12.0,
        pid_derivative_on_measurement=True,
        pid_derivative_filter_tau_hours=0.5,
    )
    config = state.to_config()
    assert config["mpc"]["optimizer"] == "slsqp"
    assert config["mpc"]["energy_price_irr_per_kwh"] == 13256.0
    assert config["pid"]["derivative_on_measurement"] is True
    restored = LabState.from_config(config)
    assert restored.mpc_optimizer == "slsqp"
    assert restored.pid_kp == 12.0
    assert restored.pid_derivative_on_measurement is True
    bad = LabState(mpc_optimizer="banana")
    assert any("mpc_optimizer" in e for e in bad.validate())


def test_morris_linear_function_ranking_and_reproducibility():
    bounds = {"a": (0.0, 1.0), "b": (0.0, 2.0)}
    func = lambda p: 2.0 * p["a"] + 3.0 * p["b"]  # noqa: E731
    first = morris_screening(func, bounds, seed=7, n_trajectories=3)
    second = morris_screening(func, bounds, seed=7, n_trajectories=3)
    assert first == second
    # Scaled effect of b (range 2) exceeds a (range 1).
    assert rank_parameters(first) == ["b", "a"]
    assert first["a"]["mu_star"] == pytest.approx(2.0, rel=0.05)
    assert first["b"]["mu_star"] == pytest.approx(6.0, rel=0.05)


def test_morris_constant_function_zero_effects():
    results = morris_screening(
        lambda _p: 5.0, {"x": (0.0, 1.0), "y": (0.0, 1.0)}, seed=1, n_trajectories=2
    )
    assert all(stats["mu_star"] == 0.0 for stats in results.values())


def test_morris_invalid_inputs_rejected():
    with pytest.raises(ValueError, match="at least one parameter"):
        morris_screening(lambda _p: 0.0, {}, seed=1)
    with pytest.raises(ValueError, match="upper bound"):
        morris_screening(lambda _p: 0.0, {"x": (1.0, 0.0)}, seed=1)
    with pytest.raises(ValueError, match="n_levels"):
        morris_screening(lambda _p: 0.0, {"x": (0.0, 1.0)}, seed=1, n_levels=4)


def test_run_case_with_slsqp_mpc_cools_hot_room():
    config = json.loads((REPO_ROOT / "config.json").read_text(encoding="utf-8-sig"))
    config = copy.deepcopy(config)
    config["simulation"]["duration_hours"] = 6
    config["simulation"]["dt_minutes"] = 15
    config["simulation"]["initial_indoor_c"] = 31.0
    config["mpc"]["optimizer"] = "slsqp"
    config["mpc"]["energy_price_irr_per_kwh"] = 13256.0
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
        config,
        "fixed_speed",
        "baseline",
        weather_records=records,
        controller_type="mpc",
    )
    assert summary["energy_kwh"] is not None
    assert summary["energy_kwh"] > 0.5
