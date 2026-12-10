"""تست مسیر توان ورودی نامشخص (UNKNOWN) — رگرسیون خطای تقسیم بر صفر.

سناریو: دستگاه بانک داده با rated_input_power_w=None (مثل Gree
GWH12QC-K3NNB8B). انتظار طبق دستور: شبیه‌سازی حرارتی ادامه دارد،
انرژی/COP با برچسب UNKNOWN و بدون هیچ تقسیم بر صفر اجرا می‌شوند.
"""

import copy
import json
import unittest

from acsim.air_conditioner import ACPerformanceMap, EnhancedInverterAC
from acsim.simulation import compare_summaries, run_case


def _base_config() -> dict:
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["simulation"]["duration_hours"] = 4
    return config


class TestUnknownInputPower(unittest.TestCase):
    def test_inverter_zero_input_power_no_crash(self):
        config = _base_config()
        config["ac"]["inverter"]["max_input_power_w"] = 0.0
        rows, summary = run_case(config, "inverter", "baseline")
        self.assertIsNone(summary["energy_kwh"])
        self.assertIsNone(summary["fan_energy_kwh"])
        self.assertIsNone(summary["max_power_w"])
        self.assertIsNone(summary["mean_power_w"])
        self.assertEqual(summary["power_evidence_level"], "UNKNOWN")
        self.assertTrue(rows)
        self.assertIsNone(rows[0]["power_w"])
        self.assertIsNotNone(summary["final_indoor_c"])

    def test_fixed_speed_none_input_power_unknown(self):
        config = _base_config()
        config["ac"]["fixed_speed"]["input_power_w"] = None
        _, summary = run_case(config, "fixed_speed", "baseline")
        self.assertIsNone(summary["energy_kwh"])
        self.assertEqual(summary["power_evidence_level"], "UNKNOWN")

    def test_power_unknown_flag_forces_unknown(self):
        config = _base_config()
        config["ac"]["power_unknown"] = True
        _, summary = run_case(config, "inverter", "baseline")
        self.assertIsNone(summary["energy_kwh"])

    def test_known_power_reports_simulated_energy(self):
        config = _base_config()
        _, summary = run_case(config, "inverter", "baseline")
        self.assertIsNotNone(summary["energy_kwh"])
        self.assertGreater(summary["energy_kwh"], 0.0)
        self.assertEqual(summary["power_evidence_level"], "SIMULATED")

    def test_unknown_capacity_rejected_with_persian_error(self):
        config = _base_config()
        config["ac"]["inverter"]["max_cooling_capacity_w"] = None
        with self.assertRaises(ValueError):
            run_case(config, "inverter", "baseline")

    def test_zero_capacity_rejected(self):
        config = _base_config()
        config["ac"]["fixed_speed"]["cooling_capacity_w"] = 0.0
        with self.assertRaises(ValueError):
            run_case(config, "fixed_speed", "baseline")

    def test_enhanced_inverter_zero_input_no_crash(self):
        pm = ACPerformanceMap(rated_input_power_w=0.0)
        ac = EnhancedInverterAC(pm)
        point = ac.deliver(
            indoor_c=28.0,
            indoor_rh_pct=55.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=35.0,
            dt_hours=0.25,
        )
        self.assertEqual(point.cop, 0.0)
        self.assertGreater(point.total_capacity_w, 0.0)

    def test_compare_summaries_unknown_energy(self):
        result = compare_summaries(
            {"energy_kwh": None, "compressor_runtime_hours": 5.0},
            {"energy_kwh": 10.0, "compressor_runtime_hours": 4.0},
            tariff_per_kwh=100.0,
        )
        self.assertIsNone(result["savings_kwh"])
        self.assertIsNone(result["savings_pct"])
        self.assertEqual(result["evidence_level"], "UNKNOWN")
        self.assertNotIn("cost_savings", result)
        self.assertAlmostEqual(result["baseline_runtime_hours"], 5.0)

    def test_config_copy_isolation(self):
        config = _base_config()
        changed = copy.deepcopy(config)
        changed["ac"]["inverter"]["max_input_power_w"] = None
        _, summary = run_case(changed, "inverter", "baseline")
        self.assertIsNone(summary["energy_kwh"])
        _, original = run_case(config, "inverter", "baseline")
        self.assertIsNotNone(original["energy_kwh"])


if __name__ == "__main__":
    unittest.main()
