# ruff: noqa: S101
"""تست‌های موتور تعرفه: تخت، TOU کاربرساخته، اعتبارسنجی و تجزیه هزینه."""

from __future__ import annotations

import pytest

from acsim.tariff import TariffPlan, TouBand


def _tou_plan() -> TariffPlan:
    return TariffPlan(
        name="user-tou",
        flat_per_kwh=100.0,
        tou_bands=(TouBand(8.0, 20.0, 150.0), TouBand(20.0, 24.0, 50.0)),
        provenance="USER_PROVIDED",
    )


def test_flat_tariff_math():
    plan = TariffPlan(flat_per_kwh=100.0)
    assert plan.cost_for_steps([0, 1, 2], [2.0, 3.0, 0.5]) == pytest.approx(550.0)
    assert plan.flat_cost(2.5) == pytest.approx(250.0)


def test_tou_band_boundaries_and_fallback():
    plan = _tou_plan()
    assert plan.price_at(8.0) == 150.0
    assert plan.price_at(19.5) == 150.0
    assert plan.price_at(20.0) == 50.0
    assert plan.price_at(3.0) == 100.0
    assert plan.price_at(26.0) == 100.0


def test_cost_breakdown_sums_to_total():
    plan = _tou_plan()
    hours = [7.0, 8.0, 12.0, 21.0]
    energies = [1.0, 2.0, 1.0, 4.0]
    rows = plan.cost_breakdown(hours, energies)
    assert plan.cost_for_steps(hours, energies) == pytest.approx(
        sum(r["cost"] for r in rows)
    )
    assert rows[1]["price_per_kwh"] == 150.0
    assert rows[3]["price_per_kwh"] == 50.0


def test_zero_energy_zero_cost():
    plan = _tou_plan()
    assert plan.cost_for_steps([10.0, 11.0], [0.0, 0.0]) == 0.0
    assert plan.flat_cost(0.0) == 0.0


def test_validation_errors():
    with pytest.raises(ValueError, match="هم‌پوشانی"):
        TariffPlan(
            flat_per_kwh=10.0,
            tou_bands=(TouBand(8.0, 18.0, 5.0), TouBand(12.0, 20.0, 6.0)),
        )
    with pytest.raises(ValueError, match="نامنفی"):
        TariffPlan(flat_per_kwh=-1.0)
    with pytest.raises(ValueError, match="شروع < پایان"):
        TouBand(10.0, 10.0, 5.0)
    with pytest.raises(ValueError, match="نامنفی"):
        TouBand(8.0, 10.0, -5.0)


def test_step_validation_errors():
    plan = _tou_plan()
    with pytest.raises(ValueError, match="برابر باشد"):
        plan.cost_for_steps([1.0], [1.0, 2.0])
    with pytest.raises(ValueError, match="نامنفی"):
        plan.cost_for_steps([1.0], [-1.0])
    with pytest.raises(ValueError, match="نامنفی"):
        plan.flat_cost(-2.0)
