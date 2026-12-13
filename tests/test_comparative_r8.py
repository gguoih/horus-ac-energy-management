# ruff: noqa: S101
"""تست‌های R8: بازیابی مصنوعی کالیبراسیون، ماتریس مقایسه‌ای و harness EP."""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"


def _load_module(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_synthetic_calibration_recovery_within_tolerance():
    cal = _load_module("run_calibration_recovery")
    payload = cal.recover_parameters(hours=72)
    assert payload["evidence_measured"] == "SYNTHETIC"
    assert payload["error_pct"]["ua_w_per_k"] < 2.0
    assert payload["error_pct"]["thermal_capacity_wh_per_k"] < 2.0
    metrics = payload["metrics"]
    assert metrics["n"] == 72
    assert metrics["n_predictors"] == 2
    assert metrics["mae"] < 0.05
    assert payload["ashrae_g14_hourly"]["nmbe_limit_pct"] == 10.0


def test_comparative_combos_cover_all_controllers():
    comparative = _load_module("run_comparative")
    labels = [combo["label"] for combo in comparative.COMBOS]
    assert labels == ["legacy", "pid", "mpc", "adaptive", "economizer"]


def test_run_one_adaptive_and_economizer_smoke():
    comparative = _load_module("run_comparative")
    rb = comparative.rb
    parser = comparative.load_weather_by_profile("kashan")
    config = rb._base_config(24.0, 60.0, 33.9667, 51.4801)
    adaptive = rb._run_one(
        config,
        "fixed_speed",
        "adaptive",
        parser.records,
        4704,
        "comparative_hottest_week",
        "kashan",
        "2026-01-01T00:30:00",
        30.0,
        controller_type="legacy",
        strategy="adaptive",
    )
    assert adaptive["strategy"] == "adaptive"
    assert adaptive["energy_kwh"] is not None
    economizer = rb._run_one(
        config,
        "fixed_speed",
        "economizer",
        parser.records,
        4704,
        "comparative_hottest_week",
        "kashan",
        "2026-01-01T00:30:00",
        30.0,
        controller_type="legacy",
        strategy="baseline",
        use_economizer=True,
    )
    assert economizer["controller"] == "economizer"
    assert economizer["energy_evidence_level"] in ("SIMULATED", "UNKNOWN")


def test_paired_monte_carlo_reproducible_tiny():
    comparative = _load_module("run_comparative")
    first = comparative.paired_monte_carlo(n_pairs=2)
    second = comparative.paired_monte_carlo(n_pairs=2)
    assert first["samples_savings_pct"] == second["samples_savings_pct"]
    assert first["evidence_level"] == "SIMULATED"
    assert first["savings_pct_pid_vs_legacy"]["count_valid"] == 2


def test_adapt_idf_substitutes_location_and_runperiod():
    harness = _load_module("energyplus_crosscheck")
    template = harness.IDF_PATH.read_text(encoding="utf-8")
    location = SimpleNamespace(
        city="Bandar Abbas",
        latitude=27.18,
        longitude=56.27,
        time_zone=3.5,
        elevation=9.0,
    )
    adapted = harness._adapt_idf(
        template,
        location,
        datetime(2016, 7, 7, 0, 30),
        datetime(2016, 7, 13, 23, 30),
    )
    assert "Bandar Abbas" in adapted
    assert "27.1800" in adapted
    assert "56.2700" in adapted
    assert "7,7, !- Begin Month, Day" in adapted
    assert "7,13, !- End Month, Day" in adapted


def test_select_week_midnight_aligned():
    harness = _load_module("energyplus_crosscheck")
    base = datetime(2026, 1, 1, 0, 30)
    records = []
    for i in range(24 * 20):
        temp = 40.0 if 24 * 10 <= i < 24 * 17 else 20.0
        records.append(
            SimpleNamespace(timestamp=base + timedelta(hours=i), dry_bulb_c=temp)
        )
    start, mean_c = harness._select_week(records, "hot")
    assert records[start].timestamp.hour == 0
    assert mean_c == pytest.approx(40.0)


def test_metrics_hand_computed():
    harness = _load_module("energyplus_crosscheck")
    ours = [float(i) for i in range(48)]
    theirs = [float(i) + 1.0 for i in range(48)]
    metrics = harness._metrics(ours, theirs)
    assert metrics["mae_c"] == pytest.approx(1.0)
    assert metrics["rmse_c"] == pytest.approx(1.0)
    assert metrics["hours"] == 24
