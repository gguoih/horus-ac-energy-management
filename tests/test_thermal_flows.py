# ruff: noqa: S101
"""تست‌های جریان‌های حرارتی و علت-معلول (cause-effect).

شامل مدل تحلیلی پایا و اتصال به کلاس Room موجود موتور.
"""

from __future__ import annotations

import pytest

from acsim.thermal.room_model import Room
from acsim.thermal_flows import (
    conduction_load_w,
    flow_breakdown,
    infiltration_heat_coef_w_per_k,
    steady_state_indoor_c,
)


def test_infiltration_coef_and_conduction_sign():
    assert infiltration_heat_coef_w_per_k(45.0, 0.5) == pytest.approx(0.33 * 45.0 * 0.5)
    assert conduction_load_w(180.0, 40.0, 25.0) == pytest.approx(2700.0)
    assert conduction_load_w(180.0, 10.0, 25.0) == pytest.approx(-2700.0)


def test_steady_state_monotonic_effects():
    base = {
        "outdoor_c": 35.0,
        "ua_w_per_k": 180.0,
        "volume_m3": 45.0,
        "ach": 0.5,
        "internal_gain_w": 350.0,
    }
    t_base = steady_state_indoor_c(**base)
    assert t_base > 35.0
    more_insulation = steady_state_indoor_c(**{**base, "ua_w_per_k": 90.0})
    assert more_insulation > t_base
    more_gain = steady_state_indoor_c(**{**base, "internal_gain_w": 1000.0})
    assert more_gain > t_base
    more_ventilation = steady_state_indoor_c(**{**base, "ach": 3.0})
    assert more_ventilation < t_base
    with_solar = steady_state_indoor_c(**base, solar_gain_w=650.0)
    assert with_solar > t_base


def test_flow_breakdown_nets_zero_at_steady_state_and_cooling():
    t_ss = steady_state_indoor_c(
        outdoor_c=35.0,
        ua_w_per_k=180.0,
        volume_m3=45.0,
        ach=0.5,
        internal_gain_w=350.0,
        solar_gain_w=200.0,
    )
    flows = flow_breakdown(
        outdoor_c=35.0,
        indoor_c=t_ss,
        ua_w_per_k=180.0,
        volume_m3=45.0,
        ach=0.5,
        internal_gain_w=350.0,
        solar_gain_w=200.0,
    )
    assert flows["net_w"] == pytest.approx(0.0, abs=1e-6)
    cooled = flow_breakdown(
        outdoor_c=35.0,
        indoor_c=t_ss,
        ua_w_per_k=180.0,
        volume_m3=45.0,
        ach=0.5,
        internal_gain_w=350.0,
        solar_gain_w=200.0,
        cooling_w=1000.0,
    )
    assert cooled["net_w"] == pytest.approx(-1000.0)
    assert cooled["cooling_w"] == pytest.approx(-1000.0)


def test_thermal_flow_validation():
    with pytest.raises(ValueError, match="منفی"):
        conduction_load_w(-1.0, 30.0, 25.0)
    with pytest.raises(ValueError, match="مثبت"):
        steady_state_indoor_c(30.0, 0.0, 45.0, 0.0, 100.0)


def test_room_step_cause_effect():
    hot_outside = Room(180.0, 4500.0, 25.0).step(40.0, 0.0, 0.0, 0.0, 1.0)
    assert hot_outside > 25.0
    cold_outside = Room(180.0, 4500.0, 25.0).step(10.0, 0.0, 0.0, 0.0, 1.0)
    assert cold_outside < 25.0
    with_gain = Room(180.0, 4500.0, 25.0).step(25.0, 500.0, 0.0, 0.0, 1.0)
    assert with_gain > 25.0
    with_solar = Room(180.0, 4500.0, 25.0).step(25.0, 0.0, 650.0, 0.0, 1.0)
    assert with_solar > 25.0
    with_cooling = Room(180.0, 4500.0, 25.0).step(25.0, 0.0, 0.0, 3000.0, 1.0)
    assert with_cooling < 25.0


def test_room_insulation_effect():
    leaky = Room(300.0, 4500.0, 25.0).step(40.0, 0.0, 0.0, 0.0, 1.0)
    insulated = Room(50.0, 4500.0, 25.0).step(40.0, 0.0, 0.0, 0.0, 1.0)
    assert leaky > insulated > 25.0
