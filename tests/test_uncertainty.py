"""تست‌های ماژول عدم‌قطعیت Monte Carlo (acsim/uncertainty.py)."""

import copy
import json
import random
import unittest

from acsim.uncertainty import (
    PerturbationSpec,
    monte_carlo_energy,
    sample_config,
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


if __name__ == "__main__":
    unittest.main()
