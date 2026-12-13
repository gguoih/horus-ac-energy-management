"""BOPTEST-aligned benchmark suite (R6, development/reporting only).

Runs fixed scenarios through ``acsim.simulation.run_case`` and reports
KPIs aligned with the BOPTEST/IBPSA core KPI definitions (energy,
discomfort in degree-hours, peak power, compressor starts) plus the
1405 tariff cost basis from ``acsim.tariff``. All results are
SIMULATED; household-cost figures use the ordinary-region up-to-pattern
table uniformly as an explicit ASSUMED comparability scenario and are
null (never extrapolated) above that table (Phase 5c pending).

Outputs JSON to ``results/benchmarks/`` and a Persian markdown report
to ``docs/BENCHMARK_RESULTS.md``. No wall-clock timestamps are emitted,
so two runs on the same inputs produce identical JSON.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from acsim.lab_state import LabState
from acsim.simulation import run_case
from acsim.tariff import (
    IRAN_1405_SUPPLY_COST_IRR_PER_KWH,
    household_tariff_1405,
)
from acsim.weather.epw_parser import WEATHER_PROFILES, load_weather_by_profile

BENCHMARK_SEED = 20261212
PEAK_WINDOW_HOURS = 0.25
CANONICAL_KASHAN_START = 4704
PHASE2_DEVICE_MODELS = (
    "K24INKH",
    "AXGS18FHTB-M",
    "GWH24ACE-K6DNA1I",
    "GWH24AAE-D3NNA1A",
    "S4-Q24KE3A2",
    "AR24TRHGAWK",
    "AR24BXECNWKNSA",
    "EZ-24RD6-I",
    "LNG-24000",
)
DEVICE_DB_PATH = REPO_ROOT / "compatibility" / "device_database.json"


def peak_15min_kw(rows: list[dict]) -> float | None:
    """Maximum 15-minute average power [kW] from run_case rows.

    Steps are treated as piecewise-constant power; steps crossing a
    15-minute bin boundary are split by energy. Returns None when any
    step power is unknown (power_unknown devices).
    """
    if not rows:
        return None
    powers: list[float] = []
    for row in rows:
        power = row.get("power_w")
        if power is None:
            return None
        powers.append(float(power))
    t0 = float(rows[0]["time_h"])
    bin_energy_kwh: dict[int, float] = {}
    for row, power_w in zip(rows, powers, strict=True):
        cursor = float(row["time_h"])
        end = cursor + float(row["dt_h"])
        while cursor < end - 1e-12:
            bin_index = math.floor((cursor - t0) / PEAK_WINDOW_HOURS + 1e-9)
            bin_end = t0 + (bin_index + 1) * PEAK_WINDOW_HOURS
            seg_end = min(end, bin_end)
            seg_h = seg_end - cursor
            if seg_h > 0:
                bin_energy_kwh[bin_index] = bin_energy_kwh.get(bin_index, 0.0) + (
                    power_w * seg_h / 1000.0
                )
                cursor = seg_end
            else:  # pragma: no cover - floating point guard
                cursor = bin_end
    if not bin_energy_kwh:
        return None
    return max(bin_energy_kwh.values()) / PEAK_WINDOW_HOURS


def select_hot_week(records: list) -> tuple[int, str, float]:
    """Start index of the 168 h window with the highest mean dry-bulb.

    Returns (start_index_into_records, start_timestamp_iso, mean_c).
    Windows containing invalid temperatures are skipped.
    """
    values: list[float] = []
    for rec in records:
        value = getattr(rec, "dry_bulb_c", None)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            values.append(math.nan)
        else:
            values.append(float(value))
    window = 168
    if len(values) < window:
        raise ValueError("هفته گرم: حداقل ۱۶۸ رکورد ساعتی لازم است.")
    prefix = 0.0
    invalid = 0
    for value in values[:window]:
        if math.isfinite(value):
            prefix += value
        else:
            invalid += 1
    best_index = 0
    best_mean = -math.inf
    if invalid == 0:
        best_mean = prefix / window
    for start in range(1, len(values) - window + 1):
        leaving = values[start - 1]
        entering = values[start + window - 1]
        if math.isfinite(leaving):
            prefix -= leaving
        else:
            invalid -= 1
        if math.isfinite(entering):
            prefix += entering
        else:
            invalid += 1
        if invalid == 0 and prefix / window > best_mean:
            best_mean = prefix / window
            best_index = start
    if not math.isfinite(best_mean):
        raise ValueError("هفته گرم: هیچ پنجره ۱۶۸ ساعته معتبری یافت نشد.")
    start_ts = records[best_index].timestamp
    return best_index, start_ts.isoformat(), round(best_mean, 6)


def monthly_equivalent_kwh(weekly_kwh: float) -> float:
    """Annualized monthly-equivalent consumption from a 7-day total."""
    return weekly_kwh * (365.25 / 7.0) / 12.0


def cost_kpis(energy_kwh: float | None) -> dict:
    """Supply-cost basis and ASSUMED ordinary-table household cost."""
    if energy_kwh is None:
        return {
            "supply_cost_irr": None,
            "household_monthly_equiv_kwh": None,
            "household_cost_irr_ordinary_assumed": None,
            "household_cost_note": "energy UNKNOWN (power_unknown device)",
        }
    monthly = monthly_equivalent_kwh(energy_kwh)
    note = "ordinary up-to-pattern table, uniform ASSUMED scenario"
    household: float | None
    try:
        household = float(
            household_tariff_1405("ordinary", False, monthly)["total_cost_irr"]  # type: ignore[arg-type]
        )
    except ValueError:
        household = None
        note = "above up-to-pattern table; over-pattern tables Phase 5c"
    return {
        "supply_cost_irr": round(energy_kwh * IRAN_1405_SUPPLY_COST_IRR_PER_KWH, 6),
        "household_monthly_equiv_kwh": round(monthly, 6),
        "household_cost_irr_ordinary_assumed": (
            round(household, 6) if household is not None else None
        ),
        "household_cost_note": note,
    }


def _base_config(
    duration_hours: float, dt_minutes: float, latitude_deg: float, longitude_deg: float
) -> dict:
    state = LabState(
        duration_hours=duration_hours,
        dt_minutes=dt_minutes,
        latitude_deg=latitude_deg,
        longitude_deg=longitude_deg,
    )
    return state.to_config()


def _kpi_record(
    *,
    config: dict,
    rows: list[dict],
    summary: dict,
    scenario: str,
    profile: str,
    week_start: str,
    week_mean_c: float,
    controller: str,
    device_model: str | None = None,
) -> dict:
    room_cfg = config["room"]
    floor_area_m2 = float(room_cfg["length_m"]) * float(room_cfg["width_m"])
    energy = summary["energy_kwh"]
    record: dict = {
        "scenario": scenario,
        "profile": profile,
        "week_start_timestamp": week_start,
        "week_mean_outdoor_c": week_mean_c,
        "device_model": device_model,
        "ac_kind": summary["ac_kind"],
        "strategy": summary["strategy"],
        "controller": controller,
        "evidence_level": "SIMULATED",
        "energy_evidence_level": summary["power_evidence_level"],
        "energy_kwh": round(energy, 6) if energy is not None else None,
        "energy_per_m2_kwh": (
            round(energy / floor_area_m2, 6) if energy is not None else None
        ),
        "floor_area_m2": floor_area_m2,
        "discomfort_degree_hours": round(
            summary["occupied_total_comfort_degree_hours"], 6
        ),
        "mean_indoor_c": round(summary["mean_indoor_c"], 6),
        "compressor_starts": summary["compressor_starts"],
        "compressor_runtime_hours": round(summary["compressor_runtime_hours"], 6),
        "peak_15min_kw": (
            round(value, 6) if (value := peak_15min_kw(rows)) is not None else None
        ),
        "max_power_w": summary["max_power_w"],
    }
    record.update(cost_kpis(energy))
    return record


def _run_one(
    config: dict,
    ac_kind: str,
    controller: str,
    records: list,
    start_index: int,
    scenario: str,
    profile: str,
    week_start: str,
    week_mean_c: float,
    device_model: str | None = None,
    controller_type: str | None = None,
    strategy: str = "baseline",
    use_economizer: bool = False,
) -> dict:
    rows, summary = run_case(
        config,
        ac_kind,
        strategy,
        weather_records=records,
        epw_start_index=start_index,
        controller_type=controller_type or controller,
        use_economizer=use_economizer,
    )
    return _kpi_record(
        config=config,
        rows=rows,
        summary=summary,
        scenario=scenario,
        profile=profile,
        week_start=week_start,
        week_mean_c=week_mean_c,
        controller=controller,
        device_model=device_model,
    )


def run_benchmark(
    profiles: list[str] | None = None,
    duration_hours: float = 168.0,
    dt_minutes: float = 15.0,
    controllers: tuple[str, ...] = ("legacy", "pid"),
    include_devices: bool = True,
    canonical_start: int = CANONICAL_KASHAN_START,
) -> dict:
    """Run the full benchmark matrix and return the payload dict."""
    profile_names = list(profiles) if profiles else sorted(WEATHER_PROFILES)
    cases: list[dict] = []
    parsers = {name: load_weather_by_profile(name) for name in profile_names}
    if "kashan" in parsers:
        kashan_parser = parsers["kashan"]
    else:
        kashan_parser = load_weather_by_profile("kashan")

    for name in profile_names:
        parser = parsers[name]
        header = parser.header
        if header is None:
            raise ValueError(f"هدر EPW پروفایل {name} خوانده نشد.")
        lat = header.location.latitude
        lon = header.location.longitude
        start_index, start_ts, mean_c = select_hot_week(parser.records)
        config = _base_config(duration_hours, dt_minutes, lat, lon)
        for controller in controllers:
            for ac_kind in ("fixed_speed", "inverter"):
                cases.append(
                    _run_one(
                        config,
                        ac_kind,
                        controller,
                        parser.records,
                        start_index,
                        "hottest_week",
                        name,
                        start_ts,
                        mean_c,
                    )
                )

    # Canonical Kashan week (main.py anchor, starting index 4704).
    kashan_header = kashan_parser.header
    if kashan_header is None:
        raise ValueError("هدر EPW کاشان خوانده نشد.")
    canonical_records = kashan_parser.records[canonical_start:]
    week_len = round(duration_hours)
    canonical_mean = round(
        sum(r.dry_bulb_c for r in canonical_records[:week_len]) / week_len, 6
    )
    config = _base_config(
        duration_hours,
        dt_minutes,
        kashan_header.location.latitude,
        kashan_header.location.longitude,
    )
    for controller in controllers:
        for ac_kind in ("fixed_speed", "inverter"):
            cases.append(
                _run_one(
                    config,
                    ac_kind,
                    controller,
                    kashan_parser.records,
                    canonical_start,
                    "canonical_kashan",
                    "kashan",
                    canonical_records[0].timestamp.isoformat(),
                    canonical_mean,
                )
            )

    if include_devices:
        db = json.loads(DEVICE_DB_PATH.read_text(encoding="utf-8"))
        by_model = {r["model"]: r for r in db["device_records"]}
        for model in PHASE2_DEVICE_MODELS:
            record = by_model[model]
            power_known = record["rated_input_power_w"] is not None
            state = LabState(
                duration_hours=duration_hours,
                dt_minutes=dt_minutes,
                latitude_deg=kashan_header.location.latitude,
                longitude_deg=kashan_header.location.longitude,
                cooling_capacity_w=float(record["rated_cooling_capacity_w"]),
                input_power_w=(
                    float(record["rated_input_power_w"]) if power_known else 0.0
                ),
                power_unknown=not power_known,
            )
            device_config = state.to_config()
            cases.append(
                _run_one(
                    device_config,
                    str(record["ac_type"]),
                    "legacy",
                    kashan_parser.records,
                    canonical_start,
                    "device_family",
                    "kashan",
                    canonical_records[0].timestamp.isoformat(),
                    canonical_mean,
                    device_model=model,
                )
            )

    return {
        "seed": BENCHMARK_SEED,
        "duration_hours": duration_hours,
        "dt_minutes": dt_minutes,
        "controllers": list(controllers),
        "profiles": profile_names,
        "evidence_level": "SIMULATED",
        "cases": cases,
    }


def _fmt(value: object) -> str:
    if value is None:
        return "UNKNOWN"
    if isinstance(value, float):
        return f"{value:,.3f}"
    return str(value)


def run_mpc_optimizer_comparison(
    duration_hours: float = 168.0,
    dt_minutes: float = 15.0,
    canonical_start: int = CANONICAL_KASHAN_START,
) -> dict:
    """Grid (legacy) vs SLSQP MPC on the canonical Kashan week (R7)."""
    parser = load_weather_by_profile("kashan")
    header = parser.header
    if header is None:
        raise ValueError("هدر EPW کاشان خوانده نشد.")
    week_len = round(duration_hours)
    canonical_records = parser.records[canonical_start:]
    canonical_mean = round(
        sum(r.dry_bulb_c for r in canonical_records[:week_len]) / week_len, 6
    )
    base = _base_config(
        duration_hours, dt_minutes, header.location.latitude, header.location.longitude
    )
    slsqp_config = json.loads(json.dumps(base))
    slsqp_config["mpc"].update(
        {
            "optimizer": "slsqp",
            "min_on_steps": 2,
            "min_off_steps": 2,
            "max_delta_pct_per_step": 40.0,
            "energy_price_irr_per_kwh": 13256.0,
        }
    )
    cases: list[dict] = []
    for ac_kind in ("fixed_speed", "inverter"):
        cases.append(
            _run_one(
                base,
                ac_kind,
                "mpc_grid",
                parser.records,
                canonical_start,
                "mpc_optimizer_comparison",
                "kashan",
                canonical_records[0].timestamp.isoformat(),
                canonical_mean,
                controller_type="mpc",
            )
        )
        cases.append(
            _run_one(
                slsqp_config,
                ac_kind,
                "mpc_slsqp",
                parser.records,
                canonical_start,
                "mpc_optimizer_comparison",
                "kashan",
                canonical_records[0].timestamp.isoformat(),
                canonical_mean,
                controller_type="mpc",
            )
        )
    return {
        "seed": BENCHMARK_SEED,
        "duration_hours": duration_hours,
        "dt_minutes": dt_minutes,
        "evidence_level": "SIMULATED",
        "slsqp_settings": {
            "min_on_steps": 2,
            "min_off_steps": 2,
            "max_delta_pct_per_step": 40.0,
            "energy_price_irr_per_kwh": 13256.0,
            "evidence": "ASSUMED marginal price (1405 supply-cost base)",
        },
        "cases": cases,
    }


def render_report(
    payload: dict, main_before: dict | None = None, mpc_comparison: dict | None = None
) -> str:
    """Render the Persian markdown benchmark report (before/after in R6)."""
    lines: list[str] = []
    lines.append("# BENCHMARK_RESULTS.md — نتایج بنچمارک (R6)")
    lines.append("")
    lines.append(
        "همه اعداد این گزارش `SIMULATED` هستند؛ هیچ ادعای اندازه‌گیری "
        "واقعی یا صرفه‌جویی میدانی مطرح نیست. KPIها هم‌راستا با تعاریف "
        "BOPTEST/IBPSA (انرژی، ناآسایش °C·h، پیک ۱۵دقیقه‌ای، "
        "استارت کمپرسور) محاسبه شده‌اند."
    )
    lines.append("")
    lines.append(
        f"- مدت هر سناریو: {payload['duration_hours']} ساعت، گام "
        f"{payload['dt_minutes']} دقیقه، seed ثابت {payload['seed']}"
    )
    lines.append(
        "- هفته گرم هر پروفایل: پنجره ۱۶۸ ساعته با بیشترین میانگین دمای "
        "خشک در همان EPW؛ هفته کانونیکال کاشان از اندیس 4704 (لنگر main.py)."
    )
    lines.append(
        "- هزینه تأمین: انرژی × 13256 ریال/kWh ابلاغیه 1404/110406/100 "
        "(`REFERENCE_DATA`)؛ هزینه خانگی با جدول «زیر الگوی» منطقه عادی "
        "به‌صورت یکدست و با برچسب `ASSUMED` برای مقایسه‌پذیری؛ بالاتر از "
        "حد جدول (۳۰۰) تهی می‌ماند (جداول پرمصرف فاز 5c)."
    )
    lines.append(
        "- مبنای اتاق: LabState پیش‌فرض (پنجره ۲m² جنوبی، UA180 W/K، "
        "ظرفیت 4500 Wh/K؛ همه `ASSUMED`) با latitude/longitude هدر EPW هر شهر."
    )
    lines.append("")
    if main_before:
        lines.append("## تغییر عددی main.py در R6 (سیم‌کشی DNI/DHI)")
        lines.append("")
        lines.append(
            "قبل = مسیر قدیمی GHI تجمیعی با timestamp مصنوعی؛ بعد = "
            "DNI/DHI/timestamp واقعی EPW با پروجکشن زاویه تابش "
            "(`use_solar_incidence`)، بدون هیچ کالیبراسیون جدید."
        )
        lines.append("")
        lines.append("| سناریو | دستگاه | استراتژی | قبل (kWh) | بعد (kWh) | دلتا |")
        lines.append("|---|---|---|---:|---:|---:|")
        for row in main_before["rows"]:
            lines.append(
                f"| {row['label']} | {row['ac_kind']} | {row['strategy']} "
                f"| {_fmt(row['before_kwh'])} | {_fmt(row['after_kwh'])} "
                f"| {_fmt(row['delta_kwh'])} |"
            )
        lines.append("")
    lines.append("## ماتریس اقلیم × کنترلر × نوع کولر")
    lines.append("")
    lines.append(
        "| سناریو | پروفایل | شروع هفته | میانگین بیرون (°C) | کنترلر | "
        "دستگاه | انرژی (kWh) | kWh/m² | ناآسایش (°C·h) | پیک۱۵ (kW) | "
        "استارت | هزینه تأمین (ریال) |"
    )
    lines.append("|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|")
    for case in payload["cases"]:
        if case["scenario"] == "device_family":
            continue
        lines.append(
            f"| {case['scenario']} | {case['profile']} "
            f"| {case['week_start_timestamp']} | {_fmt(case['week_mean_outdoor_c'])} "
            f"| {case['controller']} | {case['ac_kind']} "
            f"| {_fmt(case['energy_kwh'])} | {_fmt(case['energy_per_m2_kwh'])} "
            f"| {_fmt(case['discomfort_degree_hours'])} | {_fmt(case['peak_15min_kw'])} "
            f"| {case['compressor_starts']} | {_fmt(case['supply_cost_irr'])} |"
        )
    lines.append("")
    lines.append("## خانواده‌های دستگاهی فاز ۲ (اقلیم کانونیکال کاشان)")
    lines.append("")
    lines.append(
        "| مدل | نوع | انرژی (kWh) | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت | شواهد انرژی |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---|")
    for case in payload["cases"]:
        if case["scenario"] != "device_family":
            continue
        lines.append(
            f"| {case['device_model']} | {case['ac_kind']} "
            f"| {_fmt(case['energy_kwh'])} | {_fmt(case['discomfort_degree_hours'])} "
            f"| {_fmt(case['peak_15min_kw'])} | {case['compressor_starts']} "
            f"| {case['energy_evidence_level']} |"
        )
    lines.append("")
    lines.append(
        "ردیف TEKNOKIT توان ورودی شناخته‌شده ندارد؛ انرژی آن عمداً "
        "`UNKNOWN` است و فقط ردیف حرارتی (ناآسایش/دما) گزارش می‌شود."
    )
    lines.append("")
    lines.append(
        "محدودیت شناخته‌شده زمان خورشیدی: timestamp رکوردهای EPW در مسیر "
        "NOAA بدون منطقه زمانی (naive) به‌صورت UTC تفسیر می‌شود؛ اثر "
        "اندازه‌گیری‌شده اصلاح منطقه زمانی بر MAE کراس‌چک EnergyPlus "
        "برابر +0.071°C بود و اصلاح آن دروازه جداگانه می‌خواهد (به "
        "DECISION_LOG: D-R6-TZ مراجعه شود)."
    )
    lines.append("")
    if mpc_comparison:
        settings = mpc_comparison["slsqp_settings"]
        lines.append("## مقایسه R7 — MPC شبکه‌ای (پیش‌فرض) در برابر SLSQP")
        lines.append("")
        lines.append(
            "هفته کانونیکال کاشان؛ SLSQP با قیود صریح نرخ تغییر "
            f"({settings['max_delta_pct_per_step']}٪/گام)، min-on/min-off "
            f"({settings['min_on_steps']} گام) و قیمت نهایی "
            f"{settings['energy_price_irr_per_kwh']} ریال/kWh "
            f"({settings['evidence']}). کف ایمنی اتاق داغ در هر دو مسیر فعال بود."
        )
        lines.append("")
        lines.append(
            "| دستگاه | مسیر | انرژی (kWh) | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت |"
        )
        lines.append("|---|---|---:|---:|---:|---:|")
        for case in mpc_comparison["cases"]:
            lines.append(
                f"| {case['ac_kind']} | {case['controller']} "
                f"| {_fmt(case['energy_kwh'])} | {_fmt(case['discomfort_degree_hours'])} "
                f"| {_fmt(case['peak_15min_kw'])} | {case['compressor_starts']} |"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="HORUS benchmark suite (R6)")
    parser.add_argument("--profiles", default=",".join(sorted(WEATHER_PROFILES)))
    parser.add_argument("--duration-hours", type=float, default=168.0)
    parser.add_argument("--dt-minutes", type=float, default=15.0)
    parser.add_argument("--controllers", default="legacy,pid")
    parser.add_argument("--no-devices", action="store_true")
    parser.add_argument("--mpc-comparison", action="store_true")
    parser.add_argument(
        "--json-out",
        default=str(REPO_ROOT / "results" / "benchmarks" / "benchmarks.json"),
    )
    parser.add_argument(
        "--report-out", default=str(REPO_ROOT / "docs" / "BENCHMARK_RESULTS.md")
    )
    args = parser.parse_args(argv)
    if args.mpc_comparison:
        comparison = run_mpc_optimizer_comparison(
            duration_hours=args.duration_hours, dt_minutes=args.dt_minutes
        )
        out = Path(args.json_out)
        if out.name == "benchmarks.json":
            out = out.with_name("mpc_r7_comparison.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(comparison, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"mpc comparison cases={len(comparison['cases'])} json={out}")
        return 0
    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    controllers = tuple(c.strip() for c in args.controllers.split(",") if c.strip())
    payload = run_benchmark(
        profiles=profiles,
        duration_hours=args.duration_hours,
        dt_minutes=args.dt_minutes,
        controllers=controllers,
        include_devices=not args.no_devices,
    )
    json_out = Path(args.json_out)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report_out = Path(args.report_out)
    main_before_path = REPO_ROOT / "results" / "benchmarks" / "main_before.json"
    main_before = (
        json.loads(main_before_path.read_text(encoding="utf-8"))
        if main_before_path.is_file()
        else None
    )
    mpc_path = REPO_ROOT / "results" / "benchmarks" / "mpc_r7_comparison.json"
    mpc_comparison = (
        json.loads(mpc_path.read_text(encoding="utf-8")) if mpc_path.is_file() else None
    )
    report_out.write_text(
        render_report(payload, main_before, mpc_comparison), encoding="utf-8"
    )
    print(f"cases={len(payload['cases'])} json={json_out} report={report_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
