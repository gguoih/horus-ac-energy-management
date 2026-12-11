# ruff: noqa: S101
"""تست‌های مدل الکتریکی: جریان، ضریب توان، افت ولتاژ و انرژی."""

from __future__ import annotations

import math

import pytest

from acsim.electrical import (
    cable_resistance_ohm,
    current_from_power,
    electrical_point,
    integrate_energy_kwh,
    load_summary,
    peak_demand_kw,
    voltage_drop_v,
)


def test_unity_power_factor():
    point = electrical_point(2200.0, voltage_v=220.0, power_factor=1.0)
    assert point.current_a == pytest.approx(10.0)
    assert point.apparent_power_va == pytest.approx(2200.0)
    assert point.reactive_power_var == pytest.approx(0.0)


def test_power_factor_085():
    point = electrical_point(1700.0, voltage_v=220.0, power_factor=0.85)
    assert point.apparent_power_va == pytest.approx(1700.0 / 0.85)
    assert point.reactive_power_var == pytest.approx(1700.0 * math.tan(math.acos(0.85)))
    assert point.current_a == pytest.approx((1700.0 / 0.85) / 220.0)
    assert current_from_power(1700.0, 220.0, 0.85) == pytest.approx(point.current_a)


def test_three_phase_current():
    point = electrical_point(3000.0, voltage_v=400.0, power_factor=1.0, phases=3)
    assert point.current_a == pytest.approx(3000.0 / (math.sqrt(3.0) * 400.0))


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError, match="power_factor"):
        electrical_point(1000.0, power_factor=0.0)
    with pytest.raises(ValueError, match="power_factor"):
        electrical_point(1000.0, power_factor=1.2)
    with pytest.raises(ValueError, match="منفی"):
        electrical_point(-100.0)
    with pytest.raises(ValueError, match="phases"):
        electrical_point(1000.0, phases=2)


def test_cable_resistance_and_voltage_drop():
    resistance = cable_resistance_ohm(10.0, 1.5)
    assert resistance == pytest.approx(0.0175 * 10.0 / 1.5)
    drop = voltage_drop_v(10.0, 10.0, 1.5)
    assert drop == pytest.approx(2.0 * 10.0 * resistance)
    assert voltage_drop_v(10.0, 20.0, 1.5) > voltage_drop_v(10.0, 10.0, 1.5)
    assert voltage_drop_v(10.0, 10.0, 2.5) < drop


def test_energy_integration_and_peak():
    assert integrate_energy_kwh([1000.0, 1000.0], 1.0) == pytest.approx(2.0)
    assert integrate_energy_kwh([1000.0, 2000.0], [0.5, 1.5]) == pytest.approx(3.5)
    assert peak_demand_kw([500.0, 1500.0, 200.0]) == pytest.approx(1.5)
    assert peak_demand_kw([]) == 0.0
    with pytest.raises(ValueError, match="برابر باشد"):
        integrate_energy_kwh([1000.0], [1.0, 2.0])


def test_load_summary_with_and_without_cable():
    summary = load_summary([0.0, 1700.0], 1.0, voltage_v=220.0, power_factor=0.85)
    assert summary["energy_kwh"] == pytest.approx(1.7)
    assert summary["peak_power_kw"] == pytest.approx(1.7)
    assert "peak_voltage_drop_v" not in summary
    with_cable = load_summary(
        [1700.0],
        1.0,
        voltage_v=220.0,
        power_factor=0.85,
        cable_length_m=15.0,
        cable_cross_section_mm2=2.5,
    )
    assert with_cable["peak_voltage_drop_v"] > 0.0
    expected_i = (1700.0 / 0.85) / 220.0
    assert with_cable["peak_current_a"] == pytest.approx(expected_i)
