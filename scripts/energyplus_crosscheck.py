"""EnergyPlus cross-check harness (Phase 3, development-only).

Runs the single-zone free-floating IDF in
``scripts/energyplus_kashan_zone.idf`` with the Kashan EPW and compares
hourly zone air temperature against ``acsim`` EnhancedRoom driven with the
same weather (cooling 0, occupied False). First 24 h are discarded from
the error metrics (initial-condition warmup on the acsim side).

Outputs MAE/RMSE/max-abs-error to stdout and writes/updates
``docs/ENERGYPLUS_CROSSCHECK.md``. Both series are SYNTHETIC/REFERENCE
comparisons of two models -- neither is a field measurement.

Requires an ``energyplus`` binary (PATH or ENERGYPLUS_BIN env var). When
absent the script exits with code 2 and instructions.
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
IDF_PATH = REPO_ROOT / "scripts" / "energyplus_kashan_zone.idf"
REPORT_PATH = REPO_ROOT / "docs" / "ENERGYPLUS_CROSSCHECK.md"
JULY_DAYS = (1, 2, 3, 4, 5, 6, 7)


def _wet_bulb_stull(temp_c: float, rh_pct: float) -> float:
    """Stull (2011) wet-bulb approximation, used only for WeatherConditions."""
    rh = max(0.0, min(100.0, rh_pct))
    tw = (
        temp_c * math.atan(0.151977 * math.sqrt(rh + 8.313659))
        + math.atan(temp_c + rh)
        - math.atan(rh - 1.676331)
        + 0.00391838 * rh**1.5 * math.atan(0.023101 * rh)
        - 4.686035
    )
    return tw


def _find_energyplus() -> str | None:
    configured = os.environ.get("ENERGYPLUS_BIN")
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("energyplus")


def _find_epw() -> Path:
    # Explicit Kashan TMYx from the registry (Phase 5 added five more
    # cities; alphabetical-first glob would silently pick Ahvaz).
    sys.path.insert(0, str(REPO_ROOT))
    from acsim.weather.epw_parser import WEATHER_PROFILES

    return REPO_ROOT / WEATHER_PROFILES["kashan"].relative_path


def _acsim_series() -> list[float]:
    sys.path.insert(0, str(REPO_ROOT))
    from acsim.thermal.room_model import EnhancedRoom, RoomParameters, WeatherConditions
    from acsim.weather import load_kashan_weather

    records = [
        r
        for r in load_kashan_weather().records
        if r.timestamp.month == 7 and r.timestamp.day in JULY_DAYS
    ]
    records.sort(key=lambda r: (r.timestamp.day, r.timestamp.hour))
    if len(records) < 24 * len(JULY_DAYS):
        raise ValueError(f"expected 168 July hours, got {len(records)}")
    room = EnhancedRoom(
        RoomParameters(),
        initial_indoor_c=records[0].dry_bulb_c,
        initial_indoor_rh_pct=40.0,
    )
    temps: list[float] = []
    for rec in records:
        weather = WeatherConditions(
            outdoor_dry_bulb_c=rec.dry_bulb_c,
            outdoor_wet_bulb_c=_wet_bulb_stull(
                rec.dry_bulb_c, rec.relative_humidity_pct
            ),
            outdoor_relative_humidity_pct=rec.relative_humidity_pct,
            outdoor_dew_point_c=rec.dew_point_c,
            atmospheric_pressure_pa=rec.atmospheric_pressure_pa,
            dni_wh_m2=rec.dni_wh_m2,
            dhi_wh_m2=rec.dhi_wh_m2,
            ghi_wh_m2=rec.ghi_wh_m2,
            wind_speed_ms=rec.wind_speed_ms,
            wind_direction_deg=rec.wind_direction_deg,
            timestamp=rec.timestamp.isoformat(),
        )
        result = room.step(weather=weather, cooling_w=0.0, dt_hours=1.0, occupied=False)
        temps.append(result.indoor_dry_bulb_c)
    return temps


def _energyplus_series(binary: str, epw: Path, workdir: Path) -> list[float]:
    workdir.mkdir(parents=True, exist_ok=True)
    run = subprocess.run(  # noqa: S603
        [binary, "-w", str(epw), "-p", "horus_xcheck", "-r", str(IDF_PATH)],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    if run.returncode != 0:
        raise RuntimeError(
            f"EnergyPlus failed ({run.returncode}):\n{run.stdout}\n{run.stderr}"
        )
    import pandas as pd

    csv_path = workdir / "horus_xcheck.csv"
    # Modern EnergyPlus names the CSV by -p prefix in the working directory.
    if not csv_path.is_file():
        candidates = sorted(workdir.glob("*.csv"))
        if not candidates:
            raise FileNotFoundError(
                f"no CSV output in {workdir}: {sorted(p.name for p in workdir.iterdir())}"
            )
        csv_path = candidates[0]
    frame = pd.read_csv(csv_path, skiprows=0)
    temp_col = [c for c in frame.columns if "Zone Mean Air Temperature" in c]
    if not temp_col:
        raise ValueError(f"temperature column not found in {list(frame.columns)}")
    series = frame[temp_col[0]].astype(float).tolist()
    # Drop trailing period-average pseudo rows if present (header repeats).
    cleaned: list[float] = []
    for value in series:
        if isinstance(value, float) and math.isfinite(value):
            cleaned.append(value)
    return cleaned


def compare(binary: str) -> dict[str, float]:
    epw = _find_epw()
    ours = _acsim_series()
    theirs = _energyplus_series(
        binary, epw, REPO_ROOT / "results" / "energyplus_xcheck"
    )
    n = min(len(ours), len(theirs), 24 * len(JULY_DAYS))
    errors = [abs(ours[i] - theirs[i]) for i in range(24, n)]
    mae = sum(errors) / len(errors)
    rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
    return {
        "mae_c": mae,
        "rmse_c": rmse,
        "max_abs_c": max(errors),
        "hours": float(len(errors)),
    }


def main() -> int:
    binary = _find_energyplus()
    if binary is None:
        print(
            "EnergyPlus binary not found. Install EnergyPlus (e.g. v26.2.0 Windows x86_64 "
            "from https://github.com/NREL/EnergyPlus/releases), put `energyplus` on PATH "
            "or set ENERGYPLUS_BIN, then rerun scripts/energyplus_crosscheck.py."
        )
        return 2
    metrics = compare(binary)
    print(metrics)
    REPORT_PATH.write_text(
        "# ENERGYPLUS_CROSSCHECK.md — کراس‌چک مستقل مدل اتاق با EnergyPlus\n\n"
        "وضعیت: در حال اجرا/به‌روزرسانی خودکار توسط "
        "`scripts/energyplus_crosscheck.py`.\n\n"
        f"- MAE دمای هوای ناحیه: {metrics['mae_c']:.3f} °C\n"
        f"- RMSE: {metrics['rmse_c']:.3f} °C\n"
        f"- بیشینه خطای مطلق: {metrics['max_abs_c']:.3f} °C\n"
        f"- ساعات مقایسه (پس از ۲۴h گرم‌آغاز): {int(metrics['hours'])}\n\n"
        "سطح شواهد: REFERENCE_DATA (مدل مرجع) در برابر SIMULATED (مدل HORUS)؛ "
        "هیچ‌کدام اندازه‌گیری میدانی نیستند.\n\n"
        "تفسیر: پروجکشن زاویه تابش روی صفحه پنجره با موقعیت خورشید NOAA "
        "در هر دو مسیر (کراس‌چک و production پس از R6) فعال است. اختلاف "
        "باقی‌مانده عمدتاً از تفاوت UA کل (EP ≈136 در برابر HORUS 180 "
        "W/K)، کف روی زمین 18°C در EP و ضرایب پخشی/سایه‌بان است؛ این "
        "اختلاف، نقص مستند مدل است و ادعای اعتبارسنجی میدانی محسوب "
        "نمی‌شود.\n\n"
        "دروازه R6 (2026-12-13): پس از سیم‌کشی DNI/DHI/timestamp واقعی "
        "به مسیر production، MAE نباید از 2.338°C بدتر شود. باینری "
        "EnergyPlus 26.2.0 (SHA-256 فایل zip: "
        "15AB6988…4461E7) با همان IDF و EPW کاشان دوباره اجرا شد.\n"
        "محدودیت شناخته‌شده: timestamp رکوردهای EPW در مسیر NOAA بدون "
        "منطقه زمانی naive و به‌صورت UTC تفسیر می‌شود (DECISION_LOG: "
        "D-R6-TZ؛ اثر اصلاح آن +0.071°C بر MAE اندازه‌گیری شد).\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
