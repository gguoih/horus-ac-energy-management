"""تست‌های ایمنی و رفتار MPC — بازتولید مشکل خاموشی کولر با وزن‌های پیش‌فرض.

علت تاریخی (ممیزی): با energy_weight=1.0 و comfort_weight=10.0 و هزینه خطی
آسایش، بهینه‌ساز در ناحیه بالای باند آسایش خروجی صفر انتخاب می‌کرد.
"""

import json
import math
import unittest
from datetime import datetime, timedelta

from acsim.controllers import MPCController
from acsim.simulation import run_case
from acsim.weather.csv_weather import CsvWeatherRecord


class TestMPCSafety(unittest.TestCase):
    def test_hot_room_output_floor(self):
        controller = MPCController()
        self.assertGreaterEqual(controller.compute(30.0, 38.0), 50.0)

    def test_mild_overheat_still_cools(self):
        controller = MPCController()
        self.assertGreaterEqual(controller.compute(27.5, 36.0), 20.0)

    def test_cold_room_no_cooling(self):
        controller = MPCController()
        self.assertEqual(controller.compute(20.0, 30.0), 0.0)

    def test_invalid_weights_rejected(self):
        with self.assertRaises(ValueError):
            MPCController(energy_weight=-1.0)
        with self.assertRaises(ValueError):
            MPCController(comfort_weight=math.nan)
        with self.assertRaises(ValueError):
            MPCController(horizon_hours=0.0)

    def test_mpc_strategy_simulation_cools_hot_room(self):
        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
        config["simulation"]["duration_hours"] = 6
        config["simulation"]["dt_minutes"] = 15
        config["simulation"]["initial_indoor_c"] = 31.0
        base = datetime(2026, 7, 1, 12, 0)
        records = [
            CsvWeatherRecord(
                timestamp=base + timedelta(hours=i),
                dry_bulb_c=38.0,
                ghi_wh_m2=500.0,
            )
            for i in range(6)
        ]
        _, summary = run_case(
            config,
            "fixed_speed",
            "baseline",
            weather_records=records,
            controller_type="mpc",
        )
        self.assertIsNotNone(summary["energy_kwh"])
        self.assertGreater(summary["energy_kwh"], 0.5)


if __name__ == "__main__":
    unittest.main()
