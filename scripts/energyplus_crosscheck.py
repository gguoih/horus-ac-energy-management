"""EnergyPlus cross-check harness (Phase 3 + R8 extension, development-only).

Runs the single-zone free-floating IDF derived from
``scripts/energyplus_kashan_zone.idf`` for three scenarios (Kashan July
week with 1R1C and 2R2C acsim variants, Bandar Abbas hottest week,
Mashhad coldest week) and compares hourly zone air temperature against
``acsim`` EnhancedRoom driven with the same weather (cooling 0,
occupied False). First 24 h are discarded from the error metrics
(initial-condition warmup on the acsim side).

Outputs metrics to stdout and writes/updates
``docs/ENERGYPLUS_CROSSCHECK.md``. Both series are REFERENCE_DATA /
SIMULATED model comparisons -- neither is a field measurement.

Requires an ``energyplus`` binary (PATH or ENERGYPLUS_BIN env var). When
absent the script exits with code 2 and instructions.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
IDF_PATH = REPO_ROOT / "scripts" / "energyplus_kashan_zone.idf"
REPORT_PATH = REPO_ROOT / "docs" / "ENERGYPLUS_CROSSCHECK.md"
WEEK_HOURS = 168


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


def _load_profiles() -> dict[str, Any]:
    sys.path.insert(0, str(REPO_ROOT))
    from acsim.weather.epw_parser import WEATHER_PROFILES, load_weather_by_profile

    parsers: dict[str, Any] = {}
    for name in ("kashan", "bandar_abbas", "mashhad"):
        parsers[name] = load_weather_by_profile(name)
        parsers[name]._epw_path = REPO_ROOT / WEATHER_PROFILES[name].relative_path
    return parsers


def _select_week(records: list, mode: str) -> tuple[int, float]:
    """Midnight-aligned 168 h window with max (hot) / min (cold) mean temp."""
    values: list[float] = []
    for rec in records:
        value = rec.dry_bulb_c
        values.append(float(value) if isinstance(value, (int, float)) else math.nan)
    best_index = -1
    best_mean = math.inf if mode == "cold" else -math.inf
    for start in range(len(values) - WEEK_HOURS + 1):
        if records[start].timestamp.hour != 0:
            continue
        window = values[start : start + WEEK_HOURS]
        if not all(math.isfinite(v) for v in window):
            continue
        mean = sum(window) / WEEK_HOURS
        if (mode == "hot" and mean > best_mean) or (
            mode == "cold" and mean < best_mean
        ):
            best_mean = mean
            best_index = start
    if best_index < 0:
        raise ValueError(f"no valid 168h {mode} week found")
    return best_index, best_mean


def _kashan_july_start(records: list) -> int:
    for index, rec in enumerate(records):
        ts = rec.timestamp
        if ts.month == 7 and ts.day == 1 and ts.hour == 0:
            return index
    raise ValueError("Kashan July 1 00:00 record not found")


def _scenario_specs(parsers: dict[str, Any]) -> list[dict[str, Any]]:
    kashan_records = parsers["kashan"].records
    kashan_start = _kashan_july_start(kashan_records)
    bandar_start, bandar_mean = _select_week(parsers["bandar_abbas"].records, "hot")
    mashhad_start, mashhad_mean = _select_week(parsers["mashhad"].records, "cold")
    kashan_slice = kashan_records[kashan_start : kashan_start + WEEK_HOURS]
    return [
        {
            "key": "kashan_july",
            "profile": "kashan",
            "parser": parsers["kashan"],
            "start_index": kashan_start,
            "records": kashan_slice,
            "mean_outdoor_c": sum(r.dry_bulb_c for r in kashan_slice) / WEEK_HOURS,
            "models": ["1r1c", "2r2c"],
        },
        {
            "key": "bandar_abbas_hot",
            "profile": "bandar_abbas",
            "parser": parsers["bandar_abbas"],
            "start_index": bandar_start,
            "records": parsers["bandar_abbas"].records[
                bandar_start : bandar_start + WEEK_HOURS
            ],
            "mean_outdoor_c": bandar_mean,
            "models": ["1r1c"],
        },
        {
            "key": "mashhad_cold",
            "profile": "mashhad",
            "parser": parsers["mashhad"],
            "start_index": mashhad_start,
            "records": parsers["mashhad"].records[
                mashhad_start : mashhad_start + WEEK_HOURS
            ],
            "mean_outdoor_c": mashhad_mean,
            "models": ["1r1c"],
        },
    ]


def _acsim_series(
    records: list, latitude_deg: float, longitude_deg: float, thermal_model: str
) -> list[float]:
    sys.path.insert(0, str(REPO_ROOT))
    from acsim.thermal.room_model import EnhancedRoom, RoomParameters, WeatherConditions

    if len(records) < WEEK_HOURS:
        raise ValueError(f"expected {WEEK_HOURS} hours, got {len(records)}")
    room = EnhancedRoom(
        RoomParameters(
            use_2r2c=thermal_model == "2r2c",
            latitude_deg=latitude_deg,
            longitude_deg=longitude_deg,
        ),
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


def _adapt_idf(template: str, location: Any, begin: Any, end: Any) -> str:
    """Substitute Site:Location and RunPeriod fields in the template IDF."""
    text = template

    def sub(pattern: str, replacement: str) -> None:
        nonlocal text
        text, count = re.subn(pattern, replacement, text, count=1)
        if count != 1:
            raise ValueError(f"IDF adaptation failed for pattern: {pattern}")

    city = str(location.city).strip() or "Unknown"
    sub(r"(Site:Location,\s*\n\s*)[^\s,]+,", rf"\g<1>{city},")
    sub(r"[\d.\-]+,\s*!- Latitude", f"{location.latitude:.4f}, !- Latitude")
    sub(r"[\d.\-]+,\s*!- Longitude", f"{location.longitude:.4f}, !- Longitude")
    sub(r"[\d.\-]+,\s*!- Time Zone", f"{location.time_zone:g}, !- Time Zone")
    sub(r"[\d.\-]+;\s*!- Elevation", f"{location.elevation:g}; !- Elevation")
    sub(
        r"\d+,\d+,\s*!- Begin Month, Day",
        f"{begin.month},{begin.day}, !- Begin Month, Day",
    )
    sub(
        r"\d+,\d+,\s*!- End Month, Day",
        f"{end.month},{end.day}, !- End Month, Day",
    )
    return text


def _energyplus_series(
    binary: str, epw: Path, workdir: Path, idf_text: str, prefix: str
) -> list[float]:
    workdir.mkdir(parents=True, exist_ok=True)
    idf_path = workdir / f"{prefix}.idf"
    idf_path.write_text(idf_text, encoding="utf-8")
    run = subprocess.run(  # noqa: S603
        [binary, "-w", str(epw), "-p", prefix, "-r", str(idf_path)],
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

    csv_path = workdir / f"{prefix}.csv"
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
    cleaned: list[float] = []
    for value in series:
        if isinstance(value, float) and math.isfinite(value):
            cleaned.append(value)
    return cleaned


def _metrics(ours: list[float], theirs: list[float]) -> dict[str, float | int]:
    n = min(len(ours), len(theirs))
    if n <= 24:
        raise ValueError("series too short for cross-check metrics")
    errors = [abs(ours[i] - theirs[i]) for i in range(24, n)]
    mae = sum(errors) / len(errors)
    rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
    return {
        "mae_c": mae,
        "rmse_c": rmse,
        "max_abs_c": max(errors),
        "hours": len(errors),
        "mean_acsim_c": sum(ours[:n]) / n,
        "mean_energyplus_c": sum(theirs[:n]) / n,
    }


def compare_all(binary: str) -> dict[str, Any]:
    parsers = _load_profiles()
    template = IDF_PATH.read_text(encoding="utf-8")
    scenarios: list[dict[str, Any]] = []
    kashan_metrics: dict[str, float | int] | None = None
    for spec in _scenario_specs(parsers):
        parser = spec["parser"]
        header = parser.header
        if header is None:
            raise ValueError(f"EPW header missing for {spec['profile']}")
        location = header.location
        records = spec["records"]
        adapted = _adapt_idf(
            template, location, records[0].timestamp, records[-1].timestamp
        )
        epw_path = parser._epw_path
        workdir = REPO_ROOT / "results" / "energyplus_xcheck" / spec["key"]
        theirs = _energyplus_series(
            binary, epw_path, workdir, adapted, f"horus_{spec['key']}"
        )
        models: dict[str, Any] = {}
        for thermal_model in spec["models"]:
            ours = _acsim_series(
                records, location.latitude, location.longitude, thermal_model
            )
            models[thermal_model] = _metrics(ours, theirs)
        if spec["key"] == "kashan_july":
            kashan_metrics = models["1r1c"]
        scenarios.append(
            {
                "key": spec["key"],
                "profile": spec["profile"],
                "window_start": records[0].timestamp.isoformat(),
                "window_end": records[-1].timestamp.isoformat(),
                "mean_outdoor_c": round(spec["mean_outdoor_c"], 3),
                "latitude_deg": location.latitude,
                "longitude_deg": location.longitude,
                "models": models,
            }
        )
    if kashan_metrics is None:
        raise ValueError("Kashan scenario missing from cross-check")
    return {"scenarios": scenarios, "kashan_1r1c": kashan_metrics}


def compare(binary: str) -> dict[str, float]:
    """Legacy single-scenario view (Kashan July 1R1C) for existing tests."""
    result = compare_all(binary)
    metrics = result["kashan_1r1c"]
    return {
        "mae_c": float(metrics["mae_c"]),
        "rmse_c": float(metrics["rmse_c"]),
        "max_abs_c": float(metrics["max_abs_c"]),
        "hours": float(metrics["hours"]),
    }


def _render_report(result: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# ENERGYPLUS_CROSSCHECK.md — کراس‌چک مستقل مدل اتاق با EnergyPlus")
    lines.append("")
    lines.append(
        "اجرا با `scripts/energyplus_crosscheck.py` (باینری EnergyPlus "
        "26.2.0؛ SHA-256 فایل zip: "
        "15AB698803F459444EC3E97EE52AB9F99DB93A583819C7821B17DFCD7B4461E7). "
        "هر سناریو ۱۶۸ ساعت پس از dump 24h گرم‌آغاز مقایسه می‌شود (144h "
        "در متریک). IDF از `scripts/energyplus_kashan_zone.idf` اقتباس "
        "شده و Site:Location/RunPeriod آن با هدر EPW همان شهر جایگزین "
        "می‌شود."
    )
    lines.append("")
    lines.append(
        "| سناریو | مدل | پنجره | میانگین بیرون (°C) | MAE (°C) | RMSE (°C) | بیشینه (°C) | میانگین HORUS (°C) | میانگین EP (°C) |"
    )
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for scenario in result["scenarios"]:
        for model_name, metrics in scenario["models"].items():
            lines.append(
                f"| {scenario['key']} | {model_name} | {scenario['window_start']} "
                f"| {scenario['mean_outdoor_c']:.1f} | {metrics['mae_c']:.3f} "
                f"| {metrics['rmse_c']:.3f} | {metrics['max_abs_c']:.3f} "
                f"| {metrics['mean_acsim_c']:.2f} | {metrics['mean_energyplus_c']:.2f} |"
            )
    lines.append("")
    lines.append(
        "سطح شواهد: REFERENCE_DATA (مدل مرجع) در برابر SIMULATED (مدل "
        "HORUS)؛ هیچ‌کدام اندازه‌گیری میدانی نیستند."
    )
    lines.append("")
    lines.append(
        "تفسیر: پروجکشن زاویه تابش روی صفحه پنجره با موقعیت خورشید NOAA "
        "در هر دو مسیر (کراس‌چک و production پس از R6) فعال است. اختلاف "
        "باقی‌مانده عمدتاً از تفاوت UA کل (EP ≈136 در برابر HORUS 180 "
        "W/K)، کف روی زمین 18°C در EP و ضرایب پخشی/سایه‌بان است؛ این "
        "اختلاف، نقص مستند مدل است و ادعای اعتبارسنجی میدانی محسوب "
        "نمی‌شود."
    )
    lines.append("")
    lines.append(
        "دروازه R6 (2026-12-13): پس از سیم‌کشی DNI/DHI/timestamp واقعی "
        "به مسیر production، MAE کاشان 1R1C نباید از 2.338°C بدتر شود "
        "(در این اجرا: "
        f"{result['kashan_1r1c']['mae_c']:.3f}°C). "
        "محدودیت شناخته‌شده: timestamp رکوردهای EPW در مسیر NOAA بدون "
        "منطقه زمانی naive و به‌صورت UTC تفسیر می‌شود (DECISION_LOG: "
        "D-R6-TZ؛ اثر اصلاح آن +0.071°C بر MAE اندازه‌گیری شد)."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    binary = _find_energyplus()
    if binary is None:
        print(
            "EnergyPlus binary not found. Install EnergyPlus (e.g. v26.2.0 Windows x86_64 "
            "from https://github.com/NREL/EnergyPlus/releases), put `energyplus` on PATH "
            "or set ENERGYPLUS_BIN, then rerun scripts/energyplus_crosscheck.py."
        )
        return 2
    result = compare_all(binary)
    print(result["kashan_1r1c"])
    for scenario in result["scenarios"]:
        print(scenario["key"], scenario["models"])
    REPORT_PATH.write_text(_render_report(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
