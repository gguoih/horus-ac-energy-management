"""R7 Morris sensitivity screening runner (development/reporting only).

Screens PID gains and MPC weights (plus shared room parameters) against
24 h canonical-Kashan energy with a fixed seed. All outputs are
SIMULATED screening evidence; tuned values remain ASSUMED.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from acsim.lab_state import LabState
from acsim.sensitivity import morris_screening, rank_parameters
from acsim.simulation import run_case
from acsim.weather.epw_parser import load_weather_by_profile

SEED = 20261212
CANONICAL_START = 4704


def _energy_for(controller: str, params: dict[str, float], records: list) -> float:
    state_kwargs: dict[str, float] = {
        "duration_hours": 24.0,
        "dt_minutes": 15.0,
        "ua_w_per_k": params["ua_w_per_k"],
        "thermal_capacity_wh_per_k": params["thermal_capacity_wh_per_k"],
        "occupied_setpoint_c": params["occupied_setpoint_c"],
    }
    if controller == "pid":
        state_kwargs.update(
            pid_kp=params["kp"], pid_ki=params["ki"], pid_kd=params["kd"]
        )
    else:
        state_kwargs.update(
            mpc_horizon_hours=params["horizon_hours"],
            mpc_energy_weight=params["energy_weight"],
            mpc_comfort_weight=params["comfort_weight"],
        )
    config = LabState(**state_kwargs).to_config()  # type: ignore[arg-type]
    _, summary = run_case(
        config,
        "fixed_speed",
        "baseline",
        weather_records=records,
        epw_start_index=CANONICAL_START,
        controller_type=controller,
    )
    energy = summary["energy_kwh"]
    if energy is None:
        raise ValueError("energy unexpectedly unknown in sensitivity run")
    return float(energy)


def run_screenings(n_trajectories: int = 4) -> dict:
    records = load_weather_by_profile("kashan").records
    shared = {
        "ua_w_per_k": (90.0, 360.0),
        "thermal_capacity_wh_per_k": (2000.0, 9000.0),
        "occupied_setpoint_c": (23.0, 27.0),
    }
    pid_bounds = {"kp": (5.0, 40.0), "ki": (0.5, 15.0), "kd": (0.0, 5.0), **shared}
    mpc_bounds = {
        "horizon_hours": (1.0, 4.0),
        "energy_weight": (0.2, 5.0),
        "comfort_weight": (2.0, 40.0),
        **shared,
    }
    pid_results = morris_screening(
        lambda p: _energy_for("pid", p, records),
        pid_bounds,
        seed=SEED,
        n_trajectories=n_trajectories,
    )
    mpc_results = morris_screening(
        lambda p: _energy_for("mpc", p, records),
        mpc_bounds,
        seed=SEED,
        n_trajectories=n_trajectories,
    )
    return {
        "seed": SEED,
        "n_trajectories": n_trajectories,
        "scenario": "canonical Kashan 24h from index 4704, fixed_speed, dt=15min",
        "output": "energy_kwh (SIMULATED)",
        "evidence_level": "SIMULATED",
        "pid": pid_results,
        "mpc": mpc_results,
        "pid_ranking": rank_parameters(pid_results),
        "mpc_ranking": rank_parameters(mpc_results),
    }


def render_report(payload: dict) -> str:
    lines: list[str] = []
    lines.append("# SENSITIVITY_RESULTS.md — غربال حساسیت Morris (R7)")
    lines.append("")
    lines.append(
        "غربال Morris با seed ثابت روی انرژی ۲۴ساعته کانونیکال کاشان "
        "(دورثابت، گام ۱۵دقیقه). همه اعداد `SIMULATED` و پارامترها "
        "`ASSUMED`اند؛ رتبه‌بندی فقط غربال است و هیچ وزنی بدون "
        "کالیبراسیون اندازه‌گیری‌شده (R11b) «تنظیم‌شده» محسوب نمی‌شود."
    )
    lines.append("")
    lines.append(f"- seed: {payload['seed']}، مسیرها: {payload['n_trajectories']}")
    for key, title in (("pid", "PID"), ("mpc", "MPC")):
        ranking = payload[f"{key}_ranking"]
        lines.append("")
        lines.append(f"## رتبه‌بندی {title} (برحسب mu_star نزولی)")
        lines.append("")
        lines.append("| رتبه | پارامتر | mu | mu_star | sigma |")
        lines.append("|---:|---|---:|---:|---:|")
        for rank, name in enumerate(ranking, start=1):
            stats = payload[key][name]
            lines.append(
                f"| {rank} | {name} | {stats['mu']:.4f} "
                f"| {stats['mu_star']:.4f} | {stats['sigma']:.4f} |"
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R7 Morris sensitivity screening")
    parser.add_argument("--trajectories", type=int, default=4)
    parser.add_argument(
        "--json-out",
        default=str(REPO_ROOT / "results" / "sensitivity" / "r7_morris.json"),
    )
    parser.add_argument(
        "--report-out", default=str(REPO_ROOT / "docs" / "SENSITIVITY_RESULTS.md")
    )
    args = parser.parse_args(argv)
    payload = run_screenings(n_trajectories=args.trajectories)
    json_out = Path(args.json_out)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    Path(args.report_out).write_text(render_report(payload), encoding="utf-8")
    print(f"pid_ranking={payload['pid_ranking']}")
    print(f"mpc_ranking={payload['mpc_ranking']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
