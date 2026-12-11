"""موقعیت خورشید و تابش بر اساس الگوریتم NOAA (آفلاین، بدون وابستگی جدید).

موقعیت خورشید (میل، معادله زمان، زاویه ساعتی، ارتفاع و سمت) با فرمول‌های
NOAA محاسبه می‌شود. تابش فرازمینی از فرمول Spencer و جرم هوا از رابطه
Kasten-Young است. تابش آسمان صاف با مدل ساده Meinel برای پرتو مستقیم و
تقسیم‌بندی تجربی پراکنده برآورد می‌شود؛ این بخش برچسب ``ESTIMATED`` دارد
و جایگزین مدل‌های دقیق (مثل Ineichen/pvlib) نیست.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime

SOLAR_CONSTANT_W_M2 = 1361.0
MEINEL_BEAM_EXPONENT = 0.678
MEINEL_BEAM_BASE = 0.7
CLEAR_SKY_DIFFUSE_FRACTION = 0.25


@dataclass(frozen=True)
class SolarPosition:
    declination_deg: float
    equation_of_time_min: float
    hour_angle_deg: float
    elevation_deg: float
    azimuth_deg: float
    zenith_deg: float
    day_of_year: int
    true_solar_time_min: float


@dataclass(frozen=True)
class ClearSkyIrradiance:
    elevation_deg: float
    ghi_w_m2: float
    dni_w_m2: float
    dhi_w_m2: float
    air_mass: float
    extraterrestrial_w_m2: float


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _validate_lat_lon(lat_deg: float, lon_deg: float) -> None:
    if not math.isfinite(lat_deg) or not (-90.0 <= lat_deg <= 90.0):
        raise ValueError("lat_deg باید بین -۹۰ و ۹۰ باشد.")
    if not math.isfinite(lon_deg) or not (-180.0 <= lon_deg <= 180.0):
        raise ValueError("lon_deg باید بین -۱۸۰ و ۱۸۰ باشد.")


def julian_day(dt: datetime) -> float:
    return _to_utc(dt).timestamp() / 86400.0 + 2440587.5


def solar_position(dt: datetime, lat_deg: float, lon_deg: float) -> SolarPosition:
    _validate_lat_lon(lat_deg, lon_deg)
    utc = _to_utc(dt)
    jc = (julian_day(utc) - 2451545.0) / 36525.0
    l0 = (280.46646 + jc * (36000.76983 + 0.0003032 * jc)) % 360.0
    m = 357.52911 + jc * (35999.05029 - 0.0001537 * jc)
    ecc = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc)
    m_rad = math.radians(m)
    center = (
        math.sin(m_rad) * (1.914602 - jc * (0.004817 + 0.000014 * jc))
        + math.sin(2 * m_rad) * (0.019993 - 0.000101 * jc)
        + math.sin(3 * m_rad) * 0.000289
    )
    omega = 125.04 - 1934.136 * jc
    apparent_long = l0 + center - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    eps0 = (
        23.0
        + (26.0 + ((21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60.0))
        / 60.0
    )
    eps = eps0 + 0.00256 * math.cos(math.radians(omega))
    declination = math.degrees(
        math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(apparent_long)))
    )
    l0_rad = math.radians(l0)
    var_y = math.tan(math.radians(eps) / 2.0) ** 2
    eq_time = 4.0 * math.degrees(
        var_y * math.sin(2 * l0_rad)
        - 2.0 * ecc * math.sin(m_rad)
        + 4.0 * ecc * var_y * math.sin(m_rad) * math.cos(2 * l0_rad)
        - 0.5 * var_y**2 * math.sin(4 * l0_rad)
        - 1.25 * ecc**2 * math.sin(2 * m_rad)
    )
    utc_minutes = utc.hour * 60.0 + utc.minute + utc.second / 60.0
    tst = (utc_minutes + eq_time + 4.0 * lon_deg) % 1440.0
    hour_angle = tst / 4.0 - 180.0
    if hour_angle < -180.0:
        hour_angle += 360.0
    lat_rad = math.radians(lat_deg)
    decl_rad = math.radians(declination)
    ha_rad = math.radians(hour_angle)
    cos_zenith = math.sin(lat_rad) * math.sin(decl_rad) + math.cos(lat_rad) * math.cos(
        decl_rad
    ) * math.cos(ha_rad)
    zenith = math.degrees(math.acos(max(-1.0, min(1.0, cos_zenith))))
    elevation = 90.0 - zenith
    cos_elev = math.cos(math.radians(elevation))
    if abs(cos_elev) < 1e-9:
        azimuth = 180.0 if lat_deg >= declination else 0.0
    else:
        cos_az = (
            math.sin(decl_rad) - math.sin(math.radians(elevation)) * math.sin(lat_rad)
        ) / (cos_elev * math.cos(lat_rad) if abs(math.cos(lat_rad)) > 1e-12 else 1e-12)
        azimuth = math.degrees(math.acos(max(-1.0, min(1.0, cos_az))))
        if hour_angle > 0:
            azimuth = 360.0 - azimuth
    return SolarPosition(
        declination_deg=declination,
        equation_of_time_min=eq_time,
        hour_angle_deg=hour_angle,
        elevation_deg=elevation,
        azimuth_deg=azimuth,
        zenith_deg=zenith,
        day_of_year=utc.timetuple().tm_yday,
        true_solar_time_min=tst,
    )


def extraterrestrial_irradiance(dt: datetime) -> float:
    utc = _to_utc(dt)
    doy = utc.timetuple().tm_yday
    hour_fraction = utc.hour + utc.minute / 60.0 + utc.second / 3600.0
    gamma = 2.0 * math.pi / 365.0 * (doy - 1 + (hour_fraction - 12.0) / 24.0)
    factor = (
        1.00011
        + 0.034221 * math.cos(gamma)
        + 0.001280 * math.sin(gamma)
        + 0.000719 * math.cos(2 * gamma)
        + 0.000077 * math.sin(2 * gamma)
    )
    return SOLAR_CONSTANT_W_M2 * factor


def air_mass(zenith_deg: float) -> float:
    if not math.isfinite(zenith_deg):
        raise ValueError("zenith_deg باید متناهی باشد.")
    if zenith_deg >= 90.0:
        return float("inf")
    if zenith_deg < 0.0:
        raise ValueError("zenith_deg نباید منفی باشد.")
    return 1.0 / (
        math.cos(math.radians(zenith_deg))
        + 0.50572 * (96.07995 - zenith_deg) ** (-1.6364)
    )


def clearsky_irradiance(
    dt: datetime, lat_deg: float, lon_deg: float
) -> ClearSkyIrradiance:
    position = solar_position(dt, lat_deg, lon_deg)
    e0 = extraterrestrial_irradiance(dt)
    if position.elevation_deg <= 0.0:
        return ClearSkyIrradiance(
            elevation_deg=position.elevation_deg,
            ghi_w_m2=0.0,
            dni_w_m2=0.0,
            dhi_w_m2=0.0,
            air_mass=float("inf"),
            extraterrestrial_w_m2=e0,
        )
    am = air_mass(position.zenith_deg)
    dni = e0 * MEINEL_BEAM_BASE ** (am**MEINEL_BEAM_EXPONENT)
    sin_elev = math.sin(math.radians(position.elevation_deg))
    beam_horizontal = dni * sin_elev
    diffuse = CLEAR_SKY_DIFFUSE_FRACTION * max(0.0, e0 * sin_elev - beam_horizontal)
    return ClearSkyIrradiance(
        elevation_deg=position.elevation_deg,
        ghi_w_m2=beam_horizontal + diffuse,
        dni_w_m2=dni,
        dhi_w_m2=diffuse,
        air_mass=am,
        extraterrestrial_w_m2=e0,
    )
