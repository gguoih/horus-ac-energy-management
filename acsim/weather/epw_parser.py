"""
EPW Parser — ماژول خواندن و پردازش داده‌های آب‌وهوایی EnergyPlus Weather (EPW)

فایل EPW یک فرمت متنی کاما‌جداسازی است که ۸۷۶۰ ردیف داده ساعتی (یک سال کامل) را شامل می‌شود.
این ماژول فایل کاشان TMYx ۲۰۱۱–۲۰۲۵ را می‌خواند و داده‌های لازم برای شبیه‌سازی حرارتی را استخراج می‌کند.

نکته: داده‌های EPW داده‌های real-world typical year هستند، نه داده sintetیک.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite
from pathlib import Path
from typing import Any, cast

import pandas as pd


@dataclass
class EPWLocation:
    """اطلاعات Location از خط اول هدر EPW"""

    city: str
    state_province: str
    country: str
    data_source: str
    wmo_number: int
    latitude: float
    longitude: float
    time_zone: float
    elevation: float


@dataclass
class EPWDesignConditions:
    """Design Conditions از خط دوم هدر EPW"""

    heating: dict[str, float] | None = None
    cooling: dict[str, float] | None = None
    extremes: dict[str, float] | None = None


@dataclass
class EPWRecord:
    """یک ردیف داده ساعتی از فایل EPW"""

    timestamp: datetime
    dry_bulb_c: float
    dew_point_c: float
    relative_humidity_pct: float
    atmospheric_pressure_pa: float
    extraterrestrial_radiation_wh_m2: float
    extraterrestrial_radiation_ln_wh_m2: float
    horizontal_infrared_radiation_wh_m2: float
    dni_wh_m2: float
    dhi_wh_m2: float
    ghi_wh_m2: float
    direct_normal_illuminance_lux: float
    diffuse_horizontal_illuminance_lux: float
    global_horizontal_illuminance_lux: float
    zenith_luminance_cd_m2: float
    wind_direction_deg: float
    wind_speed_ms: float
    total_sky_cover_tenths: int
    opaque_sky_cover_tenths: int
    visibility_km: float
    ceiling_height_m: float
    present_weather_observation: int
    present_weather_codes: list[int]
    precipitable_water_mm: float
    aerosol_optical_depth: float
    snow_depth_cm: float
    days_since_last_snowfall: int
    albedo: float
    liquid_precip_depth_mm: float
    liquid_precip_rate_ph: float


@dataclass
class EPWHeader:
    """تمام خطوط هدر فایل EPW (۸ خط اول)"""

    location: EPWLocation
    design_conditions: EPWDesignConditions
    typical_extreme_periods: list[str]
    ground_temperatures: list[float]
    holidays_daylight_savings: dict[str, Any]
    comments: list[str]
    data_periods: dict[str, Any]


class EPWParser:
    """
    پارسر فایل EPW استاندارد EnergyPlus.

    پشتیبانی از:
    - خواندن هدر ۸ خط اول
    - پارس کردن تمام ۸۷۶۰ ردیف داده ساعتی
    - اعتبارسنجی داده‌ها (مقادیر خارج از محدوده، داده مفقود)
    - استخراج سناریوهای آب‌هوایی (روز گرم‌ترین، روز طراحی، هفتگی، سالانه)
    """

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        self.header: EPWHeader | None = None
        self.records: list[EPWRecord] = []
        self._raw_lines: list[str] = []
        self._parse_errors: list[str] = []

    def parse(self) -> "EPWParser":
        """پارس کامل فایل EPW"""
        if not self.filepath.exists():
            raise FileNotFoundError(f"فایل EPW یافت نشد: {self.filepath}")

        with open(self.filepath, "r", encoding="latin-1") as f:
            self._raw_lines = f.readlines()

        if len(self._raw_lines) < 8:
            raise ValueError("فایل EPW ناکامل است (کمتر از ۸ خط هدر)")

        self._parse_header(self._raw_lines[:8])
        self._parse_data(self._raw_lines[8:])
        return self

    def _parse_header(self, lines: list[str]) -> None:
        """پارس خطوط هدر (۸ خط اول)"""
        # خط ۱: Location
        loc_parts = lines[0].strip().split(",")
        self.header = EPWHeader(
            location=EPWLocation(
                city=loc_parts[1] if len(loc_parts) > 1 else "Unknown",
                state_province=loc_parts[2] if len(loc_parts) > 2 else "",
                country=loc_parts[3] if len(loc_parts) > 3 else "",
                data_source=loc_parts[4] if len(loc_parts) > 4 else "",
                wmo_number=int(loc_parts[5])
                if len(loc_parts) > 5 and loc_parts[5].isdigit()
                else 0,
                latitude=float(loc_parts[6]) if len(loc_parts) > 6 else 0.0,
                longitude=float(loc_parts[7]) if len(loc_parts) > 7 else 0.0,
                time_zone=float(loc_parts[8]) if len(loc_parts) > 8 else 0.0,
                elevation=float(loc_parts[9]) if len(loc_parts) > 9 else 0.0,
            ),
            design_conditions=EPWDesignConditions(),
            typical_extreme_periods=[],
            ground_temperatures=[],
            holidays_daylight_savings={},
            comments=[],
            data_periods={},
        )

        # خط ۲: Design Conditions
        lines[1].strip().split(",")
        self.header.design_conditions = EPWDesignConditions()

        # خط ۳: Typical/Extreme Periods
        self.header.typical_extreme_periods = [
            p.strip() for p in lines[2].strip().split(",")
        ]

        # خط ۴: Ground Temperatures
        gt_parts = lines[3].strip().split(",")
        self.header.ground_temperatures = []
        for p in gt_parts[2:]:
            try:
                self.header.ground_temperatures.append(float(p))
            except ValueError:
                self.header.ground_temperatures.append(0.0)

        # خط ۵: Holidays/Daylight Savings
        self.header.holidays_daylight_savings = {
            "dst_observed": lines[4].strip().split(",")[1]
            if len(lines[4].split(",")) > 1
            else "No",
            "dst_start_month": lines[4].strip().split(",")[2]
            if len(lines[4].split(",")) > 2
            else "0",
            "dst_start_day": lines[4].strip().split(",")[3]
            if len(lines[4].split(",")) > 3
            else "0",
            "dst_end_month": lines[4].strip().split(",")[4]
            if len(lines[4].split(",")) > 4
            else "0",
            "dst_end_day": lines[4].strip().split(",")[5]
            if len(lines[4].split(",")) > 5
            else "0",
        }

        # خط ۶ و ۷: Comments
        self.header.comments = [lines[5].strip(), lines[6].strip()]

        # خط ۸: Data Periods
        dp_parts = lines[7].strip().split(",")
        self.header.data_periods = {
            "num_periods": int(dp_parts[1])
            if len(dp_parts) > 1 and dp_parts[1].isdigit()
            else 0,
        }

    def _parse_data(self, lines: list[str]) -> None:
        """پارس خطوط داده (بعد از ۸ خط هدر)"""
        # زمان EPW ساعت محلی استاندارد است؛ آفست هدر (time_zone، ساعت) روی هر
        # رکورد چسبانده می‌شود تا مسیر خورشیدی (solar_position) تبدیل درست
        # محلی→UTC را انجام دهد (هم‌ارز قرارداد pvlib برای EPW).
        tzinfo: timezone | None = None
        if self.header is not None:
            tzinfo = timezone(timedelta(hours=self.header.location.time_zone))
        for line_num, line in enumerate(lines, start=9):
            line = line.strip()
            if not line:
                continue

            parts = line.split(",")
            if len(parts) < 35:
                self._parse_errors.append(
                    f"خط {line_num}: تعداد ستون‌ها ناکافی ({len(parts)})"
                )
                continue

            try:
                year = int(parts[0])
                month = int(parts[1])
                day = int(parts[2])
                hour = int(parts[3])
                minute = int(parts[4])

                # EPW hours are 1-indexed (1-24), convert to 0-indexed
                hour_0indexed = hour - 1

                timestamp = datetime(
                    year, month, day, hour_0indexed, minute, tzinfo=tzinfo
                )

                def get_float(
                    idx: int, default: float = float("nan"), parts: list[str] = parts
                ) -> float:
                    """دریافت امن مقدار float از ستون با ایندکس idx"""
                    if idx < len(parts):
                        return self._safe_float(parts[idx])
                    return default

                def get_int(
                    idx: int, default: int = 0, parts: list[str] = parts
                ) -> int:
                    """دریافت امن مقدار int از ستون با ایندکس idx"""
                    if idx < len(parts) and parts[idx].isdigit():
                        return int(parts[idx])
                    return default

                record = EPWRecord(
                    timestamp=timestamp,
                    dry_bulb_c=get_float(6),
                    dew_point_c=get_float(7),
                    relative_humidity_pct=get_float(8),
                    atmospheric_pressure_pa=get_float(9),
                    extraterrestrial_radiation_wh_m2=get_float(10),
                    extraterrestrial_radiation_ln_wh_m2=get_float(11),
                    horizontal_infrared_radiation_wh_m2=get_float(12),
                    dni_wh_m2=get_float(14),
                    dhi_wh_m2=get_float(15),
                    ghi_wh_m2=get_float(13),
                    direct_normal_illuminance_lux=get_float(17),
                    diffuse_horizontal_illuminance_lux=get_float(18),
                    global_horizontal_illuminance_lux=get_float(16),
                    zenith_luminance_cd_m2=get_float(19),
                    wind_direction_deg=get_float(20),
                    wind_speed_ms=get_float(21),
                    total_sky_cover_tenths=get_int(22),
                    opaque_sky_cover_tenths=get_int(23),
                    visibility_km=get_float(24),
                    ceiling_height_m=get_float(25),
                    present_weather_observation=get_int(26),
                    present_weather_codes=[get_int(i) for i in range(27, 35)],
                    precipitable_water_mm=get_float(28),
                    aerosol_optical_depth=get_float(29),
                    snow_depth_cm=get_float(30) if len(parts) > 30 else float("nan"),
                    days_since_last_snowfall=get_int(31) if len(parts) > 31 else 0,
                    albedo=get_float(32) if len(parts) > 32 else float("nan"),
                    liquid_precip_depth_mm=get_float(33)
                    if len(parts) > 33
                    else float("nan"),
                    liquid_precip_rate_ph=get_float(34)
                    if len(parts) > 34
                    else float("nan"),
                )
                self._append_range_warnings(record, line_num)
                self.records.append(record)

            except (ValueError, IndexError) as e:
                self._parse_errors.append(f"خط {line_num}: خطای پارس — {e}")

    def _append_range_warnings(self, record: EPWRecord, line_num: int) -> None:
        """هشدار غیرکشنده برای مقادیر خارج از بازه فیزیکی؛ رکورد حفظ می‌شود."""

        def _finite(value: float) -> bool:
            return isfinite(value)

        if _finite(record.dry_bulb_c) and not (-60.0 <= record.dry_bulb_c <= 60.0):
            self._parse_errors.append(
                f"خط {line_num}: هشدار بازه دمای خشک ({record.dry_bulb_c})"
            )
        if _finite(record.relative_humidity_pct) and not (
            0.0 <= record.relative_humidity_pct <= 100.0
        ):
            self._parse_errors.append(
                f"خط {line_num}: هشدار بازه رطوبت نسبی ({record.relative_humidity_pct})"
            )
        if _finite(record.wind_speed_ms) and record.wind_speed_ms < 0:
            self._parse_errors.append(
                f"خط {line_num}: هشدار سرعت باد منفی ({record.wind_speed_ms})"
            )

    @staticmethod
    def _safe_float(value: str) -> float:
        """تبدیل امن رشته بهfloat، در صورت خطا برمی‌گرداند ۰.۰"""
        try:
            val = float(value)
            if val == 9999.0 or val == -9999.0:  # EPW missing data markers
                return float("nan")
            return val
        except (ValueError, TypeError):
            return float("nan")

    def to_dataframe(self) -> pd.DataFrame:
        """تبدیل رکوردها به DataFrame پانداس برای استفاده در شبیه‌سازی"""
        if not self.records:
            raise ValueError(
                "هیچ داده‌ای پارس نشده است. ابتدا parse() را فراخوانی کنید."
            )

        df = pd.DataFrame(
            [
                {
                    "timestamp": r.timestamp,
                    "dry_bulb_c": r.dry_bulb_c,
                    "dew_point_c": r.dew_point_c,
                    "relative_humidity_pct": r.relative_humidity_pct,
                    "pressure_pa": r.atmospheric_pressure_pa,
                    "dni_wh_m2": r.dni_wh_m2,
                    "dhi_wh_m2": r.dhi_wh_m2,
                    "ghi_wh_m2": r.ghi_wh_m2,
                    "wind_direction_deg": r.wind_direction_deg,
                    "wind_speed_ms": r.wind_speed_ms,
                    "total_sky_cover": r.total_sky_cover_tenths,
                    "opaque_sky_cover": r.opaque_sky_cover_tenths,
                }
                for r in self.records
            ]
        )
        df = df.set_index("timestamp")
        return df

    def get_hottest_day(self) -> pd.DataFrame:
        """استخراج روز گرم‌ترین سال بر اساس حداکثر دمای خشک"""
        df = self.to_dataframe()
        index = cast("pd.DatetimeIndex", df.index)
        daily_max = cast(
            "pd.Series",
            cast("pd.Series", df["dry_bulb_c"]).groupby(index.date).max(),
        )
        hottest_date = daily_max.idxmax()
        return cast("pd.DataFrame", df[index.date == hottest_date])

    def get_design_day(self, percentile: float = 0.4) -> pd.DataFrame:
        """
        استخراج روز طراحی بر اساس صدک (ASHRAE 0.4%, 1%, 2%).
        percentile=0.4 یعنی روزی که ۰.۴٪ از ساعت‌های سال داغ‌تر از آن هستند.
        """
        df = self.to_dataframe()
        index = cast("pd.DatetimeIndex", df.index)
        temps = cast("pd.Series", df["dry_bulb_c"])
        temp_threshold = temps.quantile(1 - percentile / 100)
        above = temps >= temp_threshold
        candidate_dates = sorted(
            {date for date, keep in zip(index.date, above, strict=True) if keep}
        )
        if len(candidate_dates) == 0:
            return self.get_hottest_day()
        # انتخاب روزی با بالاترین میانگین دمای روزانه بین روزهای کاندید
        daily_mean = cast("pd.Series", temps.groupby(index.date).mean())
        design_date = cast("pd.Series", daily_mean[candidate_dates]).idxmax()
        return cast("pd.DataFrame", df[index.date == design_date])

    def get_weekly_scenarios(self, weeks: int = 52) -> list[pd.DataFrame]:
        """تقسیم داده‌ها به سناریوهای هفتگی"""
        df = self.to_dataframe()
        scenarios = []
        for week_start in pd.date_range(df.index.min(), df.index.max(), freq="W-MON"):
            week_end = week_start + pd.Timedelta(days=6, hours=23)
            week_data = df[(df.index >= week_start) & (df.index <= week_end)]
            if len(week_data) > 0:
                scenarios.append(week_data)
        return scenarios

    def get_statistics(self) -> dict[str, Any]:
        """آمار اقلیمی فایل EPW"""
        df = self.to_dataframe()
        temps = cast("pd.Series", df["dry_bulb_c"])
        humidity = cast("pd.Series", df["relative_humidity_pct"])
        ghi = cast("pd.Series", df["ghi_wh_m2"])
        wind = cast("pd.Series", df["wind_speed_ms"])
        return {
            "location": {
                "city": self.header.location.city if self.header else "Unknown",
                "country": self.header.location.country if self.header else "Unknown",
                "latitude": self.header.location.latitude if self.header else 0.0,
                "longitude": self.header.location.longitude if self.header else 0.0,
                "elevation": self.header.location.elevation if self.header else 0.0,
            },
            "temperature": {
                "min_c": float(temps.min()),
                "max_c": float(temps.max()),
                "mean_c": float(temps.mean()),
                "std_c": float(cast("float", temps.std())),
            },
            "humidity": {
                "min_pct": float(humidity.min()),
                "max_pct": float(humidity.max()),
                "mean_pct": float(humidity.mean()),
            },
            "solar": {
                "max_ghi_wh_m2": float(ghi.max()),
                "mean_ghi_wh_m2": float(ghi.mean()),
                "total_ghi_kwh_m2": float(cast("float", ghi.sum()) / 1000),
            },
            "wind": {
                "max_ms": float(wind.max()),
                "mean_ms": float(wind.mean()),
            },
            "records_count": len(df),
            "parse_errors": len(self._parse_errors),
        }

    def get_hottest_month(self) -> str:
        """نام ماه گرم‌ترین سال"""
        df = self.to_dataframe()
        index = cast("pd.DatetimeIndex", df.index)
        monthly_mean = cast(
            "pd.Series",
            cast("pd.Series", df["dry_bulb_c"]).groupby(index.month).mean(),
        )
        hottest_month = int(cast("int", monthly_mean.idxmax()))
        month_names = {
            1: "january",
            2: "february",
            3: "march",
            4: "april",
            5: "may",
            6: "june",
            7: "july",
            8: "august",
            9: "september",
            10: "october",
            11: "november",
            12: "december",
        }
        return month_names[hottest_month]


def load_kashan_weather(epw_path: str | Path | None = None) -> EPWParser:
    """
    لود داده‌های آب‌هوایی کاشان با مسیر پیش‌فرض پروژه.

    Args:
        epw_path: مسیر فایل EPW (اختیاری، مسیر پیش‌فرض پروژه استفاده می‌شود)

    Returns:
        EPWParser با داده‌های پارس شده
    """
    return load_weather_by_profile("kashan", epw_path)


_REPO_ROOT = Path(__file__).resolve().parents[2]
_ONEBUILDING_BASE = "https://climate.onebuilding.org/WMO_Region_2_Asia/IRN_Iran"


@dataclass(frozen=True)
class WeatherProfile:
    """One registered EPW weather profile (TMYx 2011-2025, HISTORICAL_WEATHER)."""

    name: str
    city_label: str
    wmo_number: int
    relative_path: str
    source_url: str


WEATHER_PROFILES: dict[str, WeatherProfile] = {
    "kashan": WeatherProfile(
        name="kashan",
        city_label="Kashan",
        wmo_number=407850,
        relative_path=(
            "weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/ES_Esfahan/IRN_ES_Kashan.407850_TMYx.2011-2025.zip"
        ),
    ),
    "tehran": WeatherProfile(
        name="tehran",
        city_label="Tehran-Mehrabad",
        wmo_number=407540,
        relative_path=(
            "weather/tehran_tmyx_2011_2025/"
            "IRN_TE_Tehran-Mehrabad.Intl.AP.407540_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/TE_Tehran/"
            "IRN_TE_Tehran-Mehrabad.Intl.AP.407540_TMYx.2011-2025.zip"
        ),
    ),
    "ahvaz": WeatherProfile(
        name="ahvaz",
        city_label="Ahvaz",
        wmo_number=408110,
        relative_path=(
            "weather/ahvaz_tmyx_2011_2025/"
            "IRN_KZ_Ahwaz.Intl.AP.408110_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/KZ_Khuzestan/"
            "IRN_KZ_Ahwaz.Intl.AP.408110_TMYx.2011-2025.zip"
        ),
    ),
    "bandar_abbas": WeatherProfile(
        name="bandar_abbas",
        city_label="Bandar Abbas",
        wmo_number=408750,
        relative_path=(
            "weather/bandarabbas_tmyx_2011_2025/"
            "IRN_HG_Bandar.Abass.Intl.AP.408750_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/HG_Hormozgan/"
            "IRN_HG_Bandar.Abass.Intl.AP.408750_TMYx.2011-2025.zip"
        ),
    ),
    "rasht": WeatherProfile(
        name="rasht",
        city_label="Rasht",
        wmo_number=407190,
        relative_path=(
            "weather/rasht_tmyx_2011_2025/"
            "IRN_GI_Rasht.Intl.AP.407190_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/GI_Gilan/"
            "IRN_GI_Rasht.Intl.AP.407190_TMYx.2011-2025.zip"
        ),
    ),
    "mashhad": WeatherProfile(
        name="mashhad",
        city_label="Mashhad",
        wmo_number=407450,
        relative_path=(
            "weather/mashhad_tmyx_2011_2025/"
            "IRN_KV_Mashhad.Intl.AP.407450_TMYx.2011-2025.epw"
        ),
        source_url=(
            f"{_ONEBUILDING_BASE}/KV_Razavi_Khorasan/"
            "IRN_KV_Mashhad.Intl.AP.407450_TMYx.2011-2025.zip"
        ),
    ),
}


def load_weather_by_profile(name: str, epw_path: str | Path | None = None) -> EPWParser:
    """Load a registered EPW weather profile by name.

    Args:
        name: Profile key in ``WEATHER_PROFILES``.
        epw_path: Explicit EPW path override; when given it wins over the
            registry path (name is still validated).

    Returns:
        EPWParser with parsed records (8760 hourly rows for TMYx files).

    Raises:
        ValueError: If ``name`` is not a registered profile.
        FileNotFoundError: If the resolved EPW file does not exist.
    """
    profile = WEATHER_PROFILES.get(name)
    if profile is None:
        valid = ", ".join(sorted(WEATHER_PROFILES))
        raise ValueError(f"پروفایل آب‌وهوا نامعتبر است: {name!r} (مجاز: {valid}).")
    resolved = (
        Path(epw_path) if epw_path is not None else _REPO_ROOT / profile.relative_path
    )
    parser = EPWParser(resolved)
    parser.parse()
    return parser
