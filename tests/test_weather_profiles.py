# ruff: noqa: S101
"""تست‌های پروفایل‌های آب‌هوای چندشهری TMYx (فاز ۵) و تعرفه ۱۴۰۵."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from acsim.lab_state import WEATHER_PROFILE_NAMES, LabState
from acsim.tariff import (
    IRAN_1405_SUPPLY_COST_IRR_PER_KWH,
    IRAN_1405_TARIFF_EFFECTIVE_DATE,
    TariffPlan,
    iran_tavanir_supply_cost_1405,
)
from acsim.weather.epw_parser import (
    WEATHER_PROFILES,
    load_kashan_weather,
    load_weather_by_profile,
)

EXPECTED_PROFILES = {
    "kashan": {
        "wmo": 407850,
        "lat": 33.9667,
        "lon": 51.4801,
        "mean_c": 20.2,
        "hottest": "july",
    },
    "tehran": {
        "wmo": 407540,
        "lat": 35.689,
        "lon": 51.313,
        "mean_c": 17.1,
        "hottest": "july",
    },
    "ahvaz": {
        "wmo": 408110,
        "lat": 31.3443,
        "lon": 48.744,
        "mean_c": 27.0,
        "hottest": "july",
    },
    "bandar_abbas": {
        "wmo": 408750,
        "lat": 27.2154,
        "lon": 56.3732,
        "mean_c": 27.6,
        "hottest": "july",
    },
    "rasht": {
        "wmo": 407190,
        "lat": 37.325,
        "lon": 49.606,
        "mean_c": 17.0,
        "hottest": "august",
    },
    "mashhad": {
        "wmo": 407450,
        "lat": 36.2366,
        "lon": 59.6317,
        "mean_c": 15.8,
        "hottest": "july",
    },
}


@pytest.mark.parametrize("name", sorted(EXPECTED_PROFILES))
def test_weather_profile_loads_8760_clean_records(name):
    expected = EXPECTED_PROFILES[name]
    profile = WEATHER_PROFILES[name]
    assert profile.name == name
    assert profile.wmo_number == expected["wmo"]
    assert profile.source_url.startswith("https://climate.onebuilding.org/")

    parser = load_weather_by_profile(name)
    assert parser.header is not None
    assert parser.header.location.wmo_number == expected["wmo"]
    assert parser.header.location.latitude == pytest.approx(expected["lat"])
    assert parser.header.location.longitude == pytest.approx(expected["lon"])
    assert len(parser.records) == 8760
    assert parser._parse_errors == []
    stats = parser.get_statistics()
    assert stats["temperature"]["mean_c"] == pytest.approx(expected["mean_c"], abs=1.5)
    assert stats["solar"]["max_ghi_wh_m2"] > 0.0
    assert parser.get_hottest_month() == expected["hottest"]


def test_registry_matches_labstate_names():
    assert set(WEATHER_PROFILE_NAMES) == set(WEATHER_PROFILES)
    assert set(EXPECTED_PROFILES) == set(WEATHER_PROFILES)


def test_unknown_profile_raises():
    with pytest.raises(ValueError, match="پروفایل آب‌وهوا نامعتبر"):
        load_weather_by_profile("isfahan")


def test_load_kashan_weather_delegates_to_registry():
    parser = load_kashan_weather()
    assert parser.header is not None
    assert parser.header.location.wmo_number == 407850
    assert len(parser.records) == 8760


def test_explicit_path_override_still_validates_name():
    profile = WEATHER_PROFILES["kashan"]
    parser = load_weather_by_profile("kashan", profile.relative_path)
    assert len(parser.records) == 8760
    with pytest.raises(ValueError, match="نامعتبر"):
        load_weather_by_profile("isfahan", profile.relative_path)


def test_labstate_weather_profile_default_and_roundtrip():
    assert LabState().weather_profile == "kashan"
    assert LabState().validate() == []

    original = LabState(weather_profile="mashhad")
    config = original.to_config()
    assert config["simulation"]["weather_profile"] == "mashhad"
    assert config["lab"]["weather_profile"] == "mashhad"
    restored = LabState.from_config(config)
    assert restored.weather_profile == "mashhad"


def test_labstate_rejects_unknown_weather_profile():
    bad = LabState(weather_profile="isfahan")
    errors = bad.validate()
    assert any("weather_profile" in e for e in errors)


def _short_config(weather_profile_key: bool = False) -> dict:
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["simulation"]["duration_hours"] = 2
    config["simulation"]["dt_minutes"] = 60
    if weather_profile_key:
        config["simulation"]["weather_profile"] = "rasht"
    return config


def test_run_all_with_weather_profile_param():
    from acsim.simulation import run_all

    with tempfile.TemporaryDirectory() as tmp:
        summaries = run_all(
            config_data=_short_config(),
            output_dir=tmp,
            use_epw=True,
            epw_start_index=4368,
            weather_profile="tehran",
        )
        assert len(summaries) == 4
        assert Path(tmp, "simulation_results.csv").exists()
        assert Path(tmp, "summary.json").exists()


def test_run_all_with_weather_profile_from_config():
    from acsim.simulation import run_all

    with tempfile.TemporaryDirectory() as tmp:
        summaries = run_all(
            config_data=_short_config(weather_profile_key=True),
            output_dir=tmp,
            use_epw=True,
            epw_start_index=4368,
        )
        assert len(summaries) == 4
        for summary in summaries:
            assert summary["energy_kwh"] >= 0.0


def test_iran_1405_supply_cost_factory():
    plan = iran_tavanir_supply_cost_1405()
    assert isinstance(plan, TariffPlan)
    assert plan.name == "tavanir-supply-cost-1405"
    assert plan.flat_per_kwh == IRAN_1405_SUPPLY_COST_IRR_PER_KWH == 13256.0
    assert plan.provenance == "REFERENCE_DATA"
    assert plan.currency == "IRR"
    assert plan.flat_cost(100.0) == pytest.approx(1_325_600.0)
    assert IRAN_1405_TARIFF_EFFECTIVE_DATE == "1405-02-01"
