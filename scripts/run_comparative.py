"""R8 comparative test matrix + validation bundle (reporting only).

Runs controllers (Legacy/PID/MPC/Adaptive/Economizer) x fixed/inverter
on the hottest week of all six EPW profiles, plus pvlib read_epw
cross-checks, the EnergyPlus scenarios (when a binary is available),
synthetic calibration recovery and paired Monte Carlo savings
distributions. Everything is SIMULATED; savings are reported only as
distributions over ASSUMED perturbations, never as single real values.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
for _path in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import run_benchmarks as rb
import run_calibration_recovery as cal

from acsim.lab_state import LabState
from acsim.simulation import run_case
from acsim.uncertainty import DEFAULT_SPECS, sample_config, summarize_samples
from acsim.weather.epw_parser import WEATHER_PROFILES, load_weather_by_profile

SEED = 20261212
COMBOS: tuple[dict[str, Any], ...] = (
    {"label": "legacy", "controller": "legacy", "controller_type": "legacy"},
    {"label": "pid", "controller": "pid", "controller_type": "pid"},
    {"label": "mpc", "controller": "mpc", "controller_type": "mpc"},
    {
        "label": "adaptive",
        "controller": "legacy",
        "controller_type": "legacy",
        "strategy": "adaptive",
    },
    {
        "label": "economizer",
        "controller": "economizer",
        "controller_type": "legacy",
        "use_economizer": True,
    },
)


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    return float(value)


def run_matrix(duration_hours: float = 168.0, dt_minutes: float = 15.0) -> list[dict]:
    cases: list[dict] = []
    for name in sorted(WEATHER_PROFILES):
        parser = load_weather_by_profile(name)
        header = parser.header
        if header is None:
            raise ValueError(f"EPW header missing for {name}")
        start_index, start_ts, mean_c = rb.select_hot_week(parser.records)
        config = rb._base_config(
            duration_hours,
            dt_minutes,
            header.location.latitude,
            header.location.longitude,
        )
        for combo in COMBOS:
            for ac_kind in ("fixed_speed", "inverter"):
                cases.append(
                    rb._run_one(
                        config,
                        ac_kind,
                        str(combo["label"]),
                        parser.records,
                        start_index,
                        "comparative_hottest_week",
                        name,
                        start_ts,
                        mean_c,
                        controller_type=str(combo["controller_type"]),
                        strategy=str(combo.get("strategy", "baseline")),
                        use_economizer=bool(combo.get("use_economizer", False)),
                    )
                )
    return cases


def pvlib_crosscheck() -> list[dict]:
    try:
        import pvlib
    except ImportError:
        return [
            {"profile": name, "status": "UNKNOWN (pvlib absent)"}
            for name in sorted(WEATHER_PROFILES)
        ]
    rows: list[dict] = []
    for name in sorted(WEATHER_PROFILES):
        profile = WEATHER_PROFILES[name]
        pv_data, _meta = pvlib.iotools.read_epw(str(REPO_ROOT / profile.relative_path))
        ours = load_weather_by_profile(name).records
        max_temp_diff = 0.0
        max_ghi_diff = 0.0
        for idx in (0, 100, 1000, 5000, 8759):
            max_temp_diff = max(
                max_temp_diff,
                abs(float(pv_data["temp_air"].iloc[idx]) - ours[idx].dry_bulb_c),
            )
            max_ghi_diff = max(
                max_ghi_diff,
                abs(float(pv_data["ghi"].iloc[idx]) - (ours[idx].ghi_wh_m2 or 0.0)),
            )
        rows.append(
            {
                "profile": name,
                "n_pvlib": len(pv_data),
                "n_acsim": len(ours),
                "max_temp_diff_c": round(max_temp_diff, 6),
                "max_ghi_diff": round(max_ghi_diff, 6),
                "status": "PASS"
                if max_temp_diff <= 0.2 and max_ghi_diff <= 1.0
                else "FAIL",
            }
        )
    return rows


def energyplus_scenarios() -> dict | None:
    spec = importlib.util.spec_from_file_location(
        "energyplus_crosscheck", SCRIPTS_DIR / "energyplus_crosscheck.py"
    )
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    binary = module._find_energyplus()
    if binary is None:
        return None
    return _jsonable(module.compare_all(binary))


def paired_monte_carlo(n_pairs: int = 12) -> dict:
    parser = load_weather_by_profile("kashan")
    config = LabState(duration_hours=168.0, dt_minutes=15.0).to_config()
    rng = random.Random(SEED)  # noqa: S311 - Monte Carlo, not cryptography
    savings: list[float | None] = []
    legacy_energies: list[float | None] = []
    pid_energies: list[float | None] = []
    for _ in range(n_pairs):
        sampled = sample_config(config, DEFAULT_SPECS, rng)
        _, legacy_summary = run_case(
            sampled,
            "fixed_speed",
            "baseline",
            weather_records=parser.records,
            epw_start_index=rb.CANONICAL_KASHAN_START,
            controller_type="legacy",
        )
        _, pid_summary = run_case(
            sampled,
            "fixed_speed",
            "baseline",
            weather_records=parser.records,
            epw_start_index=rb.CANONICAL_KASHAN_START,
            controller_type="pid",
        )
        legacy_e = legacy_summary["energy_kwh"]
        pid_e = pid_summary["energy_kwh"]
        legacy_energies.append(float(legacy_e) if legacy_e is not None else None)
        pid_energies.append(float(pid_e) if pid_e is not None else None)
        if legacy_e and pid_e is not None and legacy_e > 0:
            savings.append((float(legacy_e) - float(pid_e)) / float(legacy_e) * 100.0)
        else:
            savings.append(None)
    return {
        "seed": SEED,
        "n_pairs": n_pairs,
        "scenario": "canonical Kashan 168h, fixed_speed, paired same sampled config",
        "assumptions": [spec.to_dict() for spec in DEFAULT_SPECS],
        "evidence_level": "SIMULATED",
        "savings_pct_pid_vs_legacy": summarize_samples(savings),
        "legacy_energy_kwh": summarize_samples(legacy_energies),
        "pid_energy_kwh": summarize_samples(pid_energies),
        "samples_savings_pct": savings,
    }


def run_all() -> dict:
    started = time.perf_counter()
    matrix = run_matrix()
    matrix_seconds = time.perf_counter() - started
    pvlib_rows = pvlib_crosscheck()
    ep_scenarios = energyplus_scenarios()
    recovery = cal.recover_parameters()
    monte_carlo = paired_monte_carlo()
    total_seconds = time.perf_counter() - started
    return {
        "seed": SEED,
        "evidence_level": "SIMULATED",
        "matrix_runtime_s": round(matrix_seconds, 3),
        "total_runtime_s": round(total_seconds, 3),
        "matrix_cases": matrix,
        "pvlib_crosscheck": pvlib_rows,
        "energyplus": ep_scenarios,
        "calibration_recovery": _jsonable(recovery),
        "paired_monte_carlo": monte_carlo,
    }


def _fmt(value: Any) -> str:
    if value is None:
        return "UNKNOWN"
    if isinstance(value, float):
        return f"{value:,.3f}"
    return str(value)


def render_report(payload: dict) -> str:
    lines: list[str] = []
    lines.append("# COMPARATIVE_TEST_REPORT.md — گزارش آزمون‌های مقایسه‌ای (R8)")
    lines.append("")
    lines.append(
        "همه نتایج `SIMULATED` هستند. درصدهای «صرفه‌جویی» فقط توزیع "
        "روی اغتشاش‌های `ASSUMED` (Monte Carlo جفت‌شده) گزارش می‌شوند "
        "و هرگز عدد منفرد واقعی نیستند؛ ادعای صرفه‌جویی میدانی فقط در "
        "R11b با داده اندازه‌گیری‌شده ممکن است."
    )
    lines.append("")
    lines.append(
        f"- seed ثابت: {payload['seed']}؛ زمان ماتریس: "
        f"{payload['matrix_runtime_s']} ثانیه؛ زمان کل اجرا: "
        f"{payload['total_runtime_s']} ثانیه؛ کیس‌های ماتریس: "
        f"{len(payload['matrix_cases'])}"
    )
    lines.append("")
    lines.append("## ماتریس کنترلر × دستگاه × اقلیم (هفته گرم هر شهر)")
    lines.append("")
    lines.append(
        "| پروفایل | شروع هفته | کنترلر | دستگاه | انرژی (kWh) | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت | هزینه تأمین (ریال) |"
    )
    lines.append("|---|---|---|---|---:|---:|---:|---:|---:|")
    for case in payload["matrix_cases"]:
        lines.append(
            f"| {case['profile']} | {case['week_start_timestamp']} "
            f"| {case['controller']} | {case['ac_kind']} | {_fmt(case['energy_kwh'])} "
            f"| {_fmt(case['discomfort_degree_hours'])} | {_fmt(case['peak_15min_kw'])} "
            f"| {case['compressor_starts']} | {_fmt(case['supply_cost_irr'])} |"
        )
    lines.append("")
    lines.append("## کراس‌چک pvlib read_epw (شش EPW)")
    lines.append("")
    lines.append(
        "| پروفایل | n pvlib | n acsim | بیشینه اختلاف دما (°C) | بیشینه اختلاف GHI | وضعیت |"
    )
    lines.append("|---|---:|---:|---:|---:|---|")
    for row in payload["pvlib_crosscheck"]:
        lines.append(
            f"| {row['profile']} | {_fmt(row.get('n_pvlib'))} | {_fmt(row.get('n_acsim'))} "
            f"| {_fmt(row.get('max_temp_diff_c'))} | {_fmt(row.get('max_ghi_diff'))} | {row['status']} |"
        )
    lines.append("")
    lines.append("## کراس‌چک EnergyPlus (جزئیات: docs/ENERGYPLUS_CROSSCHECK.md)")
    lines.append("")
    if payload["energyplus"] is None:
        lines.append(
            "باینری EnergyPlus در این اجرا یافت نشد؛ سناریوها اجرا نشدند (`UNKNOWN`)."
        )
    else:
        lines.append("| سناریو | مدل | MAE (°C) | RMSE (°C) | بیشینه (°C) |")
        lines.append("|---|---|---:|---:|---:|")
        for scenario in payload["energyplus"]["scenarios"]:
            for model_name, metrics in scenario["models"].items():
                lines.append(
                    f"| {scenario['key']} | {model_name} | {metrics['mae_c']:.3f} "
                    f"| {metrics['rmse_c']:.3f} | {metrics['max_abs_c']:.3f} |"
                )
        lines.append("")
        lines.append(
            "تفسیر: MAE بزرگ مشهد سرد عمدتاً بایاس ساختاری کف ثابت 18°C در "
            "IDF در برابر نبود کوپل زمین در acsim است، نه خطای تابش."
        )
    lines.append("")
    lines.append("## بازیابی کالیبراسیون مصنوعی (اعتبارسنجی کد، نه فیزیک)")
    lines.append("")
    recovery = payload["calibration_recovery"]
    lines.append(
        f"- حقیقت مصنوعی: UA={recovery['true']['ua_w_per_k']} W/K، "
        f"ظرفیت={recovery['true']['thermal_capacity_wh_per_k']} Wh/K"
    )
    lines.append(
        f"- بازیابی‌شده: UA={recovery['recovered']['ua_w_per_k']:.3f} W/K، "
        f"ظرفیت={recovery['recovered']['thermal_capacity_wh_per_k']:.1f} Wh/K "
        f"(خطا: UA {recovery['error_pct']['ua_w_per_k']:.4f}٪، ظرفیت "
        f"{recovery['error_pct']['thermal_capacity_wh_per_k']:.4f}٪)"
    )
    g14 = recovery["ashrae_g14_hourly"]
    lines.append(
        f"- G14 ساعتی روی سری مصنوعی: NMBE={_fmt(recovery['metrics']['nmbe_pct'])}٪، "
        f"CVRMSE={_fmt(recovery['metrics']['cvrmse_pct'])}٪، "
        f"compliant={g14['compliant']} — آستانه‌ها مرجع ثانویه‌اند "
        "(hourly |NMBE|≤10%/CVRMSE≤30%؛ monthly 5%/15%؛ dof=n−p) و "
        "این نتیجه فقط صحت کد کالیبراسیون را نشان می‌دهد."
    )
    lines.append("")
    lines.append("## Monte Carlo جفت‌شده (PID در برابر Legacy)")
    lines.append("")
    mc = payload["paired_monte_carlo"]
    savings = mc["savings_pct_pid_vs_legacy"]
    lines.append(
        f"- نمونه‌های جفت‌شده: {mc['n_pairs']}، seed {mc['seed']}؛ اغتشاش‌ها: "
        + "، ".join(
            f"{spec['path']} ({spec['kind']}، scale={spec['scale']})"
            for spec in mc["assumptions"]
        )
    )
    lines.append(
        f"- توزیع درصد صرفه‌جویی PID نسبت به Legacy (SIMULATED): "
        f"p5={_fmt(savings['p5'])}٪، میانه={_fmt(savings['median'])}٪، "
        f"p95={_fmt(savings['p95'])}٪، میانگین={_fmt(savings['mean'])}٪ "
        f"(std={_fmt(savings['std'])}). تفسیر: فقط گستره ناشی از فرضیه‌های ورودی."
    )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R8 comparative test report")
    parser.add_argument(
        "--json-out",
        default=str(REPO_ROOT / "results" / "comparative" / "r8_matrix.json"),
    )
    parser.add_argument(
        "--report-out", default=str(REPO_ROOT / "docs" / "COMPARATIVE_TEST_REPORT.md")
    )
    args = parser.parse_args(argv)
    payload = run_all()
    json_out = Path(args.json_out)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    Path(args.report_out).write_text(render_report(payload), encoding="utf-8")
    print(
        f"cases={len(payload['matrix_cases'])} total_runtime_s={payload['total_runtime_s']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
