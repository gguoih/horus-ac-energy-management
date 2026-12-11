"""بارگذاری داده آب‌وهوایی CSV — CSV weather data loader.

ستون‌ها به‌صورت خودکار بر اساس نام‌های رایج (انگلیسی/فارسی) شناسایی می‌شوند
یا با column_map صریح تعیین می‌گردند. تنها ستون الزامی دمای خشک (dry-bulb)
است؛ بقیه ستون‌ها اختیاری‌اند و مقادیر پیش‌فرض فیزیکی می‌گیرند.
"""

from dataclasses import dataclass
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import cast

import pandas as pd

_COLUMN_ALIASES = {
    "timestamp": ("timestamp", "time", "datetime", "date", "زمان", "تاریخ"),
    "dry_bulb_c": (
        "dry_bulb_c",
        "dry bulb",
        "dry_bulb",
        "temperature",
        "temp",
        "outdoor_temp",
        "outdoor_temperature",
        "دمای خارجی",
        "دما",
    ),
    "relative_humidity_pct": (
        "relative_humidity_pct",
        "relative_humidity",
        "rh",
        "humidity",
        "رطوبت",
        "رطوبت نسبی",
    ),
    "ghi_wh_m2": (
        "ghi_wh_m2",
        "ghi",
        "solar",
        "solar_radiation",
        "global_horizontal",
        "تابش",
        "تابش خورشیدی",
    ),
    "wind_speed_ms": ("wind_speed_ms", "wind_speed", "wind", "باد", "سرعت باد"),
    "atmospheric_pressure_pa": (
        "atmospheric_pressure_pa",
        "pressure",
        "pressure_pa",
        "فشار",
    ),
    "dew_point_c": ("dew_point_c", "dew_point", "نقطه شبنم"),
}


@dataclass
class CsvWeatherRecord:
    """یک ردیف آب‌وهوایی CSV با همان نام‌های ویژگی EPWRecord."""

    timestamp: datetime | None
    dry_bulb_c: float
    relative_humidity_pct: float = 50.0
    ghi_wh_m2: float = 0.0
    wind_speed_ms: float = 1.0
    atmospheric_pressure_pa: float = 101325.0
    dew_point_c: float = 0.0


def _detect_columns(df: pd.DataFrame, column_map: dict | None) -> dict[str, str]:
    mapping_hint = {str(k).lower(): str(v) for k, v in (column_map or {}).items()}
    normalized = {str(col).strip().lower(): col for col in df.columns}
    resolved: dict[str, str] = {}
    for field_name, aliases in _COLUMN_ALIASES.items():
        if field_name in mapping_hint:
            wanted = mapping_hint[field_name]
            if wanted in df.columns:
                resolved[field_name] = wanted
            elif wanted.lower() in normalized:
                resolved[field_name] = normalized[wanted.lower()]
            continue
        for alias in aliases:
            if alias in normalized:
                resolved[field_name] = normalized[alias]
                break
    return resolved


def _to_float(value: object) -> float | None:
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        text = str(value).strip().replace(",", ".")
        if text in ("", "-", "NA", "N/A", "null", "None"):
            return None
        return float(text)
    except (TypeError, ValueError):
        return None


def _read_csv(source: str | Path | bytes, encoding: str) -> pd.DataFrame:
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"فایل CSV آب‌وهوا یافت نشد: {path}")
        raw = path.read_bytes()
    else:
        raw = bytes(source)
    if encoding == "auto":
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
    else:
        text = raw.decode(encoding)
    return pd.read_csv(StringIO(text))


def load_weather_csv(
    source: str | Path | bytes,
    column_map: dict | None = None,
    encoding: str = "auto",
) -> list[CsvWeatherRecord]:
    """خواندن CSV آب‌وهوایی و برگرداندن فهرست CsvWeatherRecord مرتب بر اساس زمان.

    Args:
        source: مسیر فایل یا بایت‌های CSV (برای آپلود Streamlit).
        column_map: نگاشت اختیاری نام فیلد کانونیکال به نام ستون فایل.
        encoding: پیش‌فرض auto یعنی اول utf-8-sig و در صورت خطا latin-1.

    Raises:
        ValueError: اگر ستون دمای خشک یافت نشود یا ردیف نامعتبر وجود داشته باشد.
        FileNotFoundError: اگر مسیر فایل وجود نداشته باشد.
    """
    df = _read_csv(source, encoding)

    if df.empty:
        raise ValueError("فایل CSV آب‌وهوا خالی است.")

    columns = _detect_columns(df, column_map)
    if "dry_bulb_c" not in columns:
        raise ValueError(
            "ستون دمای خشک (dry_bulb_c) در فایل CSV یافت نشد. "
            f"ستون‌های موجود: {list(df.columns)}"
        )

    records: list[CsvWeatherRecord] = []
    issues: list[str] = []

    for idx, row in df.iterrows():
        row_number = int(idx) + 2 if isinstance(idx, (int,)) else idx
        temp_c = _to_float(row[columns["dry_bulb_c"]])
        if temp_c is None:
            issues.append(f"ردیف {row_number}: دمای خشک نامعتبر/خالی است.")
            continue
        if not (-60.0 <= temp_c <= 60.0):
            issues.append(
                f"ردیف {row_number}: دمای خشک خارج از بازه فیزیکی است ({temp_c})."
            )
            continue

        rh = (
            _to_float(row[columns["relative_humidity_pct"]])
            if "relative_humidity_pct" in columns
            else None
        )
        if rh is not None and not (0.0 <= rh <= 100.0):
            issues.append(
                f"ردیف {row_number}: رطوبت نسبی خارج از بازه ۰ تا ۱۰۰ است ({rh})."
            )
            continue

        ghi = _to_float(row[columns["ghi_wh_m2"]]) if "ghi_wh_m2" in columns else None
        if ghi is not None and ghi < 0:
            issues.append(f"ردیف {row_number}: تابش خورشیدی منفی است ({ghi}).")
            continue

        timestamp: datetime | None = None
        if "timestamp" in columns:
            raw_ts = row[columns["timestamp"]]
            try:
                timestamp = cast("datetime", pd.to_datetime(raw_ts).to_pydatetime())
            except (TypeError, ValueError):
                timestamp = None

        wind = (
            _to_float(row[columns["wind_speed_ms"]])
            if "wind_speed_ms" in columns
            else None
        )
        pressure = (
            _to_float(row[columns["atmospheric_pressure_pa"]])
            if "atmospheric_pressure_pa" in columns
            else None
        )
        dew_point = (
            _to_float(row[columns["dew_point_c"]]) if "dew_point_c" in columns else None
        )

        records.append(
            CsvWeatherRecord(
                timestamp=timestamp,
                dry_bulb_c=temp_c,
                relative_humidity_pct=rh if rh is not None else 50.0,
                ghi_wh_m2=ghi if ghi is not None else 0.0,
                wind_speed_ms=wind if wind is not None and wind >= 0 else 1.0,
                atmospheric_pressure_pa=pressure
                if pressure is not None and pressure > 0
                else 101325.0,
                dew_point_c=dew_point if dew_point is not None else temp_c - 10.0,
            )
        )

    if not records:
        raise ValueError(
            "هیچ ردیف معتبری در CSV آب‌وهوا یافت نشد. مشکلات: " + "; ".join(issues[:5])
        )
    if issues:
        raise ValueError(
            f"{len(issues)} ردیف نامعتبر در CSV آب‌وهوا: " + "; ".join(issues[:5])
        )

    if all(record.timestamp is not None for record in records):
        records.sort(key=lambda record: cast("datetime", record.timestamp))
    return records
