"""تست‌های ماژول عدم‌قطعیت Monte Carlo (acsim/uncertainty.py)."""

import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import acsim.uncertainty as uncertainty_module
from acsim.uncertainty import (
    PerturbationSpec,
    monte_carlo_energy,
    monte_carlo_to_csv_text,
    sample_config,
    save_monte_carlo,
    summarize_samples,
)


def _short_config() -> dict:
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["simulation"]["duration_hours"] = 2
    config["simulation"]["dt_minutes"] = 60
    return config


class TestSummarizeSamples(unittest.TestCase):
    def test_known_values(self):
        summary = summarize_samples([1.0, 2.0, 3.0, 4.0])
        self.assertEqual(summary["count_valid"], 4)
        self.assertEqual(summary["count_unknown"], 0)
        self.assertAlmostEqual(summary["mean"], 2.5)
        self.assertAlmostEqual(summary["p50"], 2.5)
        self.assertEqual(summary["evidence_level"], "SIMULATED")

    def test_all_unknown(self):
        summary = summarize_samples([None, None])
        self.assertEqual(summary["count_valid"], 0)
        self.assertEqual(summary["count_unknown"], 2)
        self.assertIsNone(summary["mean"])
        self.assertEqual(summary["evidence_level"], "UNKNOWN")

    def test_mixed_none_ignored_for_stats(self):
        summary = summarize_samples([2.0, None, 4.0])
        self.assertEqual(summary["count_valid"], 2)
        self.assertEqual(summary["count_unknown"], 1)
        self.assertAlmostEqual(summary["mean"], 3.0)


class TestSampleConfig(unittest.TestCase):
    def test_deterministic_with_seed(self):
        config = _short_config()
        specs = [PerturbationSpec("room.ua_w_per_k", "relative", 0.15)]
        first = sample_config(config, specs, random.Random(42))  # noqa: S311
        second = sample_config(config, specs, random.Random(42))  # noqa: S311
        self.assertEqual(first["room"]["ua_w_per_k"], second["room"]["ua_w_per_k"])
        self.assertEqual(config["room"]["ua_w_per_k"], 180.0)

    def test_missing_path_raises(self):
        with self.assertRaises(ValueError):
            sample_config(
                _short_config(),
                [PerturbationSpec("room.nonexistent", "relative", 0.1)],
                random.Random(1),  # noqa: S311
            )

    def test_invalid_spec_raises(self):
        with self.assertRaises(ValueError):
            PerturbationSpec("room.ua_w_per_k", "weird", 0.1)
        with self.assertRaises(ValueError):
            PerturbationSpec("room.ua_w_per_k", "relative", 0.0)


class TestMonteCarloEnergy(unittest.TestCase):
    def test_known_power_gives_simulated_distribution(self):
        result = monte_carlo_energy(
            _short_config(), n_samples=5, seed=7, ac_kind="fixed_speed"
        )
        self.assertEqual(result["n_samples"], 5)
        self.assertEqual(result["evidence_level"], "SIMULATED")
        self.assertEqual(result["energy_kwh"]["count_valid"], 5)
        self.assertGreater(result["energy_kwh"]["mean"], 0.0)
        self.assertEqual(len(result["samples_energy_kwh"]), 5)
        self.assertEqual(result["assumptions"][0]["evidence_level"], "ASSUMED")

    def test_unknown_power_keeps_thermal_unknown_energy(self):
        config = _short_config()
        config["ac"]["power_unknown"] = True
        result = monte_carlo_energy(config, n_samples=3, seed=7)
        self.assertEqual(result["evidence_level"], "UNKNOWN")
        self.assertEqual(result["energy_kwh"]["count_unknown"], 3)
        self.assertIsNone(result["energy_kwh"]["mean"])
        self.assertGreater(result["mean_indoor_c"]["count_valid"], 0)

    def test_base_config_not_mutated(self):
        config = _short_config()
        snapshot = copy.deepcopy(config)
        monte_carlo_energy(config, n_samples=2, seed=3)
        self.assertEqual(config, snapshot)

    def test_invalid_sample_count_raises(self):
        with self.assertRaises(ValueError):
            monte_carlo_energy(_short_config(), n_samples=1)

    def test_uniform_relative_stays_in_bounds(self):
        config = _short_config()
        base = config["room"]["ua_w_per_k"]
        spec = PerturbationSpec("room.ua_w_per_k", "uniform_relative", 0.2)
        rng = random.Random(11)  # noqa: S311 — Monte Carlo، نه رمزنگاری
        for _ in range(200):
            sampled = sample_config(config, [spec], rng)
            value = sampled["room"]["ua_w_per_k"]
            self.assertGreaterEqual(value, base * 0.8)
            self.assertLessEqual(value, base * 1.2)

    def test_absolute_bounds_clamp_values(self):
        config = _short_config()
        config["room"]["ua_w_per_k"] = 100.0
        spec = PerturbationSpec(
            "room.ua_w_per_k", "absolute", 50.0, lower=90.0, upper=110.0
        )
        rng = random.Random(5)  # noqa: S311 — Monte Carlo، نه رمزنگاری
        for _ in range(100):
            sampled = sample_config(config, [spec], rng)
            self.assertGreaterEqual(sampled["room"]["ua_w_per_k"], 90.0)
            self.assertLessEqual(sampled["room"]["ua_w_per_k"], 110.0)

    def test_invalid_bounds_raise(self):
        with self.assertRaises(ValueError):
            PerturbationSpec("room.ua_w_per_k", "absolute", 1.0, lower=10.0, upper=5.0)
        with self.assertRaises(ValueError):
            PerturbationSpec("room.ua_w_per_k", "absolute", 1.0, lower=float("inf"))

    def test_different_seed_changes_sample(self):
        config = _short_config()
        specs = [PerturbationSpec("room.ua_w_per_k", "relative", 0.3)]
        first = sample_config(config, specs, random.Random(1))["room"]["ua_w_per_k"]  # noqa: S311
        second = sample_config(config, specs, random.Random(2))["room"]["ua_w_per_k"]  # noqa: S311
        self.assertNotEqual(first, second)

    def test_fixed_input_all_samples_equal(self):
        result = monte_carlo_energy(_short_config(), n_samples=3, seed=9, specs=[])
        self.assertEqual(len(set(result["samples_energy_kwh"])), 1)
        self.assertEqual(result["n_failed"], 0)

    def test_single_sample_failure_is_captured(self):
        real_run_case = uncertainty_module.run_case
        calls = {"count": 0}

        def flaky_run_case(*args: object, **kwargs: object):
            calls["count"] += 1
            if calls["count"] == 2:
                raise RuntimeError("synthetic failure")
            return real_run_case(*args, **kwargs)

        with mock.patch.object(uncertainty_module, "run_case", flaky_run_case):
            result = monte_carlo_energy(_short_config(), n_samples=4, seed=4)
        self.assertEqual(result["n_failed"], 1)
        self.assertEqual(result["n_succeeded"], 3)
        self.assertEqual(result["failures"][0]["error_type"], "RuntimeError")

    def test_all_samples_fail_raises_aggregated(self):
        config = _short_config()
        del config["comfort"]
        with self.assertRaises(ValueError):
            monte_carlo_energy(config, n_samples=2, seed=4)

    def test_median_matches_p50(self):
        summary = summarize_samples([1.0, 2.0, 3.0, 4.0])
        self.assertEqual(summary["median"], summary["p50"])

    def test_export_csv_json_files(self):
        result = monte_carlo_energy(_short_config(), n_samples=3, seed=6)
        csv_text = monte_carlo_to_csv_text(result)
        self.assertIn("energy_kwh", csv_text)
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, json_path = save_monte_carlo(
                result, Path(tmp) / "mc.csv", Path(tmp) / "mc.json"
            )
            self.assertTrue(csv_path.exists())
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["evidence_level"], "SIMULATED")
        self.assertEqual(payload["assumptions"][0]["evidence_level"], "ASSUMED")


if __name__ == "__main__":
    unittest.main()
