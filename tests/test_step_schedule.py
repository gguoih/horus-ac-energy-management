"""تست زمان‌بندی گام متغیر و نگاه زمانی آب‌وهوا در موتور شبیه‌سازی."""

import json
import unittest
from datetime import datetime, timedelta

from acsim.simulation import build_step_schedule, run_case
from acsim.weather.csv_weather import CsvWeatherRecord


def _config(duration_hours: float = 24, dt_minutes: float = 60) -> dict:
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    config["simulation"]["duration_hours"] = duration_hours
    config["simulation"]["dt_minutes"] = dt_minutes
    return config


def _hourly_records(temps: list[float]) -> list[CsvWeatherRecord]:
    base = datetime(2026, 7, 1, 0, 0)
    return [
        CsvWeatherRecord(
            timestamp=base + timedelta(hours=i),
            dry_bulb_c=temp,
            ghi_wh_m2=100.0 * i,
        )
        for i, temp in enumerate(temps)
    ]


class TestBuildStepSchedule(unittest.TestCase):
    def test_seven_minute_schedule_for_24h(self):
        schedule = build_step_schedule(24, 7)
        self.assertEqual(len(schedule), 206)
        self.assertEqual(sum(schedule), 24 * 3600)
        self.assertEqual(schedule[:-1], [420] * 205)
        self.assertEqual(schedule[-1], 300)

    def test_exact_division_has_no_partial_step(self):
        self.assertEqual(build_step_schedule(2, 60), [3600, 3600])
        self.assertEqual(build_step_schedule(1.5, 30), [1800, 1800, 1800])

    def test_step_larger_than_duration_single_partial(self):
        self.assertEqual(build_step_schedule(1, 90), [3600])

    def test_invalid_inputs_raise(self):
        for duration, dt in [(0, 5), (-1, 5), (2, 0), (2, -5), (0.0001, 5)]:
            with self.assertRaises(ValueError):
                build_step_schedule(duration, dt)


class TestRunCaseStepAndWeather(unittest.TestCase):
    def test_run_case_24h_with_7_minute_step(self):
        rows, summary = run_case(_config(24, 7), "fixed_speed", "baseline")
        self.assertEqual(len(rows), 206)
        self.assertAlmostEqual(sum(row["dt_h"] for row in rows), 24.0)
        self.assertAlmostEqual(rows[-1]["dt_h"], 5.0 / 60.0)
        self.assertAlmostEqual(rows[0]["dt_h"], 7.0 / 60.0)
        self.assertGreater(summary["energy_kwh"], 0.0)

    def test_hourly_records_exact_at_hourly_step(self):
        records = _hourly_records([30.0, 32.0, 34.0, 36.0])
        rows, _ = run_case(
            _config(3, 60), "fixed_speed", "baseline", weather_records=records
        )
        self.assertEqual([row["outdoor_c"] for row in rows], [30.0, 32.0, 34.0])
        self.assertTrue(all(row["weather_source"] == "record" for row in rows))

    def test_interpolation_between_hourly_records(self):
        records = _hourly_records([30.0, 34.0])
        rows, _ = run_case(
            _config(2, 30), "fixed_speed", "baseline", weather_records=records
        )
        outdoor = [row["outdoor_c"] for row in rows]
        self.assertEqual(outdoor, [30.0, 32.0, 34.0, 34.0])

    def test_clamp_after_last_record(self):
        records = _hourly_records([28.0, 29.0])
        rows, _ = run_case(
            _config(3, 60), "fixed_speed", "baseline", weather_records=records
        )
        self.assertEqual(rows[-1]["outdoor_c"], 29.0)

    def test_epw_start_index_offsets_series(self):
        records = _hourly_records([30.0, 32.0, 34.0, 36.0])
        rows, _ = run_case(
            _config(2, 60),
            "fixed_speed",
            "baseline",
            weather_records=records,
            epw_start_index=2,
        )
        self.assertEqual([row["outdoor_c"] for row in rows], [34.0, 36.0])

    def test_synthetic_fallback_marked(self):
        rows, _ = run_case(_config(1, 60), "fixed_speed", "baseline")
        self.assertEqual(rows[0]["weather_source"], "synthetic")


if __name__ == "__main__":
    unittest.main()
