# ruff: noqa: S101
"""تست‌های موتور تعرفه: تخت، TOU کاربرساخته، اعتبارسنجی و تجزیه هزینه."""

from __future__ import annotations

import pytest

from acsim.tariff import (
    HOUSEHOLD_REGIONS_1405,
    HouseholdBand1405,
    TariffPlan,
    TouBand,
    household_monthly_cost_1405,
    household_tariff_1405,
)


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


SUPPLY_1405 = 13256.0


def test_household_ordinary_bands_arithmetic():
    assert household_monthly_cost_1405("ordinary", False, 100.0) == pytest.approx(
        100 * 0.146 * SUPPLY_1405
    )
    expected_250 = (100 * 0.146 + 100 * 0.17 + 50 * 0.365) * SUPPLY_1405
    assert household_monthly_cost_1405("ordinary", False, 250.0) == pytest.approx(
        expected_250
    )
    result = household_tariff_1405("ordinary", True, 250.0)
    assert result["provenance"] == "REFERENCE_DATA"
    assert result["effective_date"] == "1405-02-01"
    assert len(result["bands"]) == 3  # type: ignore[arg-type]
    assert household_monthly_cost_1405("ordinary", False, 0.0) == 0.0


def test_household_hot_region_tables():
    assert household_monthly_cost_1405("hot4", True, 450.0) == pytest.approx(
        (100 * 0.128 + 100 * 0.151 + 100 * 0.26 + 150 * 0.42) * SUPPLY_1405
    )
    assert household_monthly_cost_1405("hot3", True, 600.0) == pytest.approx(
        600 * 0.122 * SUPPLY_1405
    )
    assert household_monthly_cost_1405("hot2", True, 1500.0) == pytest.approx(
        (1000 * 0.107 + 500 * 0.25) * SUPPLY_1405
    )
    assert household_monthly_cost_1405("hot1", True, 2500.0) == pytest.approx(
        (1000 * 0.048 + 1000 * 0.054 + 500 * 0.06) * SUPPLY_1405
    )


def test_household_non_hot_month_uses_ordinary_table():
    ordinary_cost = household_monthly_cost_1405("ordinary", False, 250.0)
    assert household_monthly_cost_1405("hot2", False, 250.0) == pytest.approx(
        ordinary_cost
    )
    assert "hot2" in HOUSEHOLD_REGIONS_1405


def test_household_above_pattern_raises_not_extrapolated():
    with pytest.raises(ValueError, match="پرمصرف"):
        household_tariff_1405("ordinary", False, 300.01)
    with pytest.raises(ValueError, match="پرمصرف"):
        household_tariff_1405("hot3", True, 601.0)
    with pytest.raises(ValueError, match="پرمصرف"):
        household_tariff_1405("hot1", True, 2501.0)
    # Exactly at the limit is still inside the table.
    assert household_monthly_cost_1405("hot3", True, 600.0) > 0.0


def test_household_validation_errors():
    with pytest.raises(ValueError, match="منطقه"):
        household_tariff_1405("tehran-city", False, 100.0)
    with pytest.raises(ValueError, match="نامنفی"):
        household_tariff_1405("ordinary", False, -1.0)
    with pytest.raises(TypeError, match="bool"):
        household_tariff_1405("ordinary", 1, 100.0)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="پایین < بالا"):
        HouseholdBand1405(100.0, 100.0, 0.5)
