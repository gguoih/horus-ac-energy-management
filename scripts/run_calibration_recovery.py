"""Synthetic known-truth calibration recovery (R8, code validation only).

Generates a synthetic indoor-temperature series with known room
parameters, then recovers UA and thermal capacity with
``scipy.optimize.least_squares``. This validates the calibration
*code*, not the physics: G14 metrics are reported against the
secondary-source thresholds without upgrading their evidence level.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from acsim.calibration import ashrae_g14_assessment, compute_metrics
from acsim.thermal.room_model import EnhancedRoom, RoomParameters, WeatherConditions
from acsim.weather.epw_parser import load_weather_by_profile

TRUE_UA_W_PER_K = 260.0
TRUE_CAPACITY_WH_PER_K = 6500.0
START_INDEX = 4704


def _weather(records: list) -> list[WeatherConditions]:
    items: list[WeatherConditions] = []
    for rec in records:
        items.append(
            WeatherConditions(
                outdoor_dry_bulb_c=rec.dry_bulb_c,
                outdoor_wet_bulb_c=rec.dry_bulb_c - 5.0,
                outdoor_relative_humidity_pct=rec.relative_humidity_pct,
                outdoor_dew_point_c=rec.dew_point_c,
                atmospheric_pressure_pa=rec.atmospheric_pressure_pa,
                dni_wh_m2=rec.dni_wh_m2 or 0.0,
                dhi_wh_m2=rec.dhi_wh_m2 or 0.0,
                ghi_wh_m2=rec.ghi_wh_m2 or 0.0,
                wind_speed_ms=rec.wind_speed_ms,
                wind_direction_deg=rec.wind_direction_deg,
                timestamp=rec.timestamp.isoformat(),
            )
        )
    return items


def simulate_series(
    weather: list[WeatherConditions], ua_w_per_k: float, capacity_wh_per_k: float
) -> list[float]:
    room = EnhancedRoom(
        RoomParameters(
            ua_w_per_k=ua_w_per_k, thermal_capacity_wh_per_k=capacity_wh_per_k
        ),
        initial_indoor_c=weather[0].outdoor_dry_bulb_c,
        initial_indoor_rh_pct=40.0,
    )
    temps: list[float] = []
    for item in weather:
        result = room.step(weather=item, cooling_w=0.0, dt_hours=1.0, occupied=False)
        temps.append(result.indoor_dry_bulb_c)
    return temps


def recover_parameters(
    hours: int = 168,
    true_ua: float = TRUE_UA_W_PER_K,
    true_capacity: float = TRUE_CAPACITY_WH_PER_K,
) -> dict:
    """Recover (UA, capacity) from a synthetic known-truth series."""
    from scipy.optimize import least_squares

    parser = load_weather_by_profile("kashan")
    records = parser.records[START_INDEX : START_INDEX + hours]
    weather = _weather(records)
    measured = simulate_series(weather, true_ua, true_capacity)

    def residuals(params: list[float]) -> list[float]:
        simulated = simulate_series(weather, params[0], params[1])
        return [s - m for s, m in zip(simulated, measured, strict=True)]

    fit = least_squares(
        residuals,
        x0=np.array([180.0, 4500.0]),
        bounds=([50.0, 1000.0], [500.0, 12000.0]),
        xtol=1e-10,
        ftol=1e-10,
    )
    recovered_ua = float(fit.x[0])
    recovered_capacity = float(fit.x[1])
    simulated = simulate_series(weather, recovered_ua, recovered_capacity)
    metrics = compute_metrics(measured, simulated, n_predictors=2)
    return {
        "evidence_measured": "SYNTHETIC",
        "evidence_simulated": "SIMULATED",
        "true": {"ua_w_per_k": true_ua, "thermal_capacity_wh_per_k": true_capacity},
        "recovered": {
            "ua_w_per_k": recovered_ua,
            "thermal_capacity_wh_per_k": recovered_capacity,
        },
        "error_pct": {
            "ua_w_per_k": abs(recovered_ua - true_ua) / true_ua * 100.0,
            "thermal_capacity_wh_per_k": abs(recovered_capacity - true_capacity)
            / true_capacity
            * 100.0,
        },
        "n_eval": int(fit.nfev),
        "metrics": metrics,
        "ashrae_g14_hourly": ashrae_g14_assessment(metrics, "hourly"),
        "ashrae_g14_monthly": ashrae_g14_assessment(metrics, "monthly"),
        "note": (
            "Synthetic recovery validates calibration code only; G14 "
            "thresholds remain secondary-source (official text not owned)."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R8 synthetic calibration recovery")
    parser.add_argument("--hours", type=int, default=168)
    parser.add_argument(
        "--json-out",
        default=str(REPO_ROOT / "results" / "calibration" / "r8_recovery.json"),
    )
    args = parser.parse_args(argv)
    payload = recover_parameters(hours=args.hours)
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["error_pct"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
