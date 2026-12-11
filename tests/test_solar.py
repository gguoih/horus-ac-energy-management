# ruff: noqa: S101
"""تست‌های موقعیت خورشید NOAA و تابش آسمان صاف ساده."""

from __future__ import annotations

import math
from datetime import UTC, datetime

import pytest

from acsim.solar import (
    air_mass,
    clearsky_irradiance,
    extraterrestrial_irradiance,
    solar_position,
)

KASHAN_LAT = 33.98
KASHAN_LON = 51.44


def test_declination_at_solstices_and_equinox():
    summer = solar_position(datetime(2026, 6, 21, 12, tzinfo=UTC), 0.0, 0.0)
    winter = solar_position(datetime(2026, 12, 21, 12, tzinfo=UTC), 0.0, 0.0)
    equinox = solar_position(datetime(2026, 3, 20, 12, tzinfo=UTC), 0.0, 0.0)
    assert 22.9 < summer.declination_deg < 23.9
    assert -23.9 < winter.declination_deg < -22.9
    assert abs(equinox.declination_deg) < 1.5


def test_equator_equinox_noon_elevation_high():
    pos = solar_position(datetime(2026, 3, 20, 12, tzinfo=UTC), 0.0, 0.0)
    assert pos.elevation_deg > 83.0
    assert pos.elevation_deg + pos.zenith_deg == pytest.approx(90.0)


def test_kashan_summer_noon_sun_in_south_and_high():
    pos = solar_position(
        datetime(2026, 6, 21, 8, 35, tzinfo=UTC), KASHAN_LAT, KASHAN_LON
    )
    assert pos.elevation_deg > 74.0
    assert abs(pos.azimuth_deg - 180.0) < 25.0


def test_morning_azimuth_east_at_equator():
    pos = solar_position(datetime(2026, 3, 20, 6, tzinfo=UTC), 0.0, 0.0)
    assert 75.0 < pos.azimuth_deg < 105.0


def test_night_elevation_negative_and_clearsky_zero():
    dt = datetime(2026, 3, 20, 0, tzinfo=UTC)
    pos = solar_position(dt, 0.0, 0.0)
    assert pos.elevation_deg < 0.0
    sky = clearsky_irradiance(dt, 0.0, 0.0)
    assert sky.ghi_w_m2 == 0.0
    assert sky.dni_w_m2 == 0.0
    assert sky.dhi_w_m2 == 0.0
    assert math.isinf(sky.air_mass)


def test_extraterrestrial_irradiance_seasonal():
    jan = extraterrestrial_irradiance(datetime(2026, 1, 3, 12, tzinfo=UTC))
    jul = extraterrestrial_irradiance(datetime(2026, 7, 4, 12, tzinfo=UTC))
    assert jan > jul
    assert 1300.0 < jul < 1450.0
    assert 1300.0 < jan < 1450.0


def test_air_mass_values():
    assert air_mass(0.0) == pytest.approx(1.0, abs=0.01)
    assert 1.9 < air_mass(60.0) < 2.1
    assert air_mass(85.0) > 5.0
    assert math.isinf(air_mass(90.0))


def test_clearsky_kashan_summer_noon_plausible():
    sky = clearsky_irradiance(
        datetime(2026, 6, 21, 8, 35, tzinfo=UTC), KASHAN_LAT, KASHAN_LON
    )
    assert sky.ghi_w_m2 > 700.0
    assert 500.0 < sky.dni_w_m2 < sky.extraterrestrial_w_m2
    assert sky.dhi_w_m2 > 0.0
    assert sky.ghi_w_m2 == pytest.approx(
        sky.dni_w_m2 * math.sin(math.radians(sky.elevation_deg)) + sky.dhi_w_m2
    )


def test_naive_datetime_treated_as_utc_and_lat_validation():
    naive = solar_position(datetime(2026, 3, 20, 12), 0.0, 0.0)
    aware = solar_position(datetime(2026, 3, 20, 12, tzinfo=UTC), 0.0, 0.0)
    assert naive.elevation_deg == pytest.approx(aware.elevation_deg)
    with pytest.raises(ValueError, match="lat_deg"):
        solar_position(datetime(2026, 3, 20, 12, tzinfo=UTC), 95.0, 0.0)
