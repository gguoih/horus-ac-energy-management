"""تست پذیرش سرتاسری (E2E): آب‌وهوا ← شبیه‌سازی ← کالیبراسیون ← عدم‌قطعیت.

همه داده‌ها SYNTHETIC/ASSUMED هستند؛ هیچ ادعای اندازه‌گیری واقعی مطرح نیست.
"""

import json
import unittest
from datetime import datetime, timedelta

from acsim.calibration import evaluate_calibration
from acsim.simulation import run_case
from acsim.uncertainty import DEFAULT_SPECS, monte_carlo_energy
from acsim.weather.csv_weather import CsvWeatherRecord


def _config(duration_hours: float = 6.0, dt_minutes: float = 15) -> dict:
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["simulation"]["duration_hours"] = duration_hours
    config["simulation"]["dt_minutes"] = dt_minutes
    config["simulation"]["initial_indoor_temp_c"] = 31.0
    return config


def _weather(hours: int) -> list[CsvWeatherRecord]:
    base = datetime(2026, 7, 1, 6, 0)
    return [
        CsvWeatherRecord(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=38.0,
            ghi_wh_m2=400.0,
        )
        for i in range(hours)
    ]


class TestAcceptanceE2E(unittest.TestCase):
    def test_end_to_end_synthetic_path(self):
        weather = _weather(6)
        rows, summary = run_case(
            _config(),
            "fixed_speed",
            "baseline",
            weather_records=weather,
            controller_type="pid",
        )
        self.assertEqual(len(rows), 24)
        self.assertTrue(all(row["weather_source"] == "record" for row in rows))
        self.assertAlmostEqual(sum(row["dt_h"] for row in rows), 6.0)
        self.assertEqual(summary["power_evidence_level"], "SIMULATED")
        self.assertIsNotNone(summary["energy_kwh"])
        self.assertGreater(summary["energy_kwh"], 0)

        simulated_values = [row["indoor_c"] for row in rows]
        measured_values = [value + 0.3 for value in simulated_values]
        calibration = evaluate_calibration(
            measured_values, simulated_values, n_predictors=2
        )
        self.assertEqual(calibration["n_predictors"], 2)
        self.assertEqual(calibration["data_quality"]["n_common"], 24)
        self.assertIn("hourly", calibration["ashrae_g14"])
        self.assertIsNotNone(calibration["overall"]["cvrmse_pct"])

        mc = monte_carlo_energy(
            _config(duration_hours=3.0),
            ac_kind="fixed_speed",
            strategy="baseline",
            controller_type="pid",
            weather_records=weather[:3],
            specs=DEFAULT_SPECS,
            n_samples=4,
            seed=7,
        )
        self.assertEqual(mc["n_samples"], 4)
        self.assertEqual(mc["n_succeeded"] + mc["n_failed"], 4)
        self.assertEqual(mc["evidence_level"], "SIMULATED")
        self.assertEqual(mc["energy_kwh"]["evidence_level"], "SIMULATED")


if __name__ == "__main__":
    unittest.main()
