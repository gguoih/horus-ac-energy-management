import tempfile
import unittest
from pathlib import Path

from acsim.weather import load_weather_csv

SAMPLE_CSV = (
    "timestamp,dry_bulb_c,relative_humidity_pct,ghi_wh_m2\n"
    "2026-07-01 13:00:00,41.5,18,800\n"
    "2026-07-01 12:00:00,40.2,21,720\n"
    "2026-07-01 14:00:00,42.1,16,760\n"
)


class TestCsvWeatherLoader(unittest.TestCase):
    def test_loads_and_sorts_by_timestamp(self):
        records = load_weather_csv(SAMPLE_CSV.encode("utf-8"))
        self.assertEqual(len(records), 3)
        temps = [r.dry_bulb_c for r in records]
        self.assertEqual(temps, [40.2, 41.5, 42.1])
        self.assertEqual(records[0].relative_humidity_pct, 21.0)
        self.assertEqual(records[1].ghi_wh_m2, 800.0)

    def test_missing_dry_bulb_column_rejected(self):
        bad = "timestamp,humidity\n2026-07-01 12:00:00,50\n"
        with self.assertRaises(ValueError):
            load_weather_csv(bad.encode("utf-8"))

    def test_invalid_temperature_row_rejected(self):
        bad = "timestamp,dry_bulb_c\n2026-07-01 12:00:00,not-a-number\n"
        with self.assertRaises(ValueError):
            load_weather_csv(bad.encode("utf-8"))

    def test_out_of_range_humidity_rejected(self):
        bad = "timestamp,dry_bulb_c,relative_humidity_pct\n2026-07-01 12:00:00,35,150\n"
        with self.assertRaises(ValueError):
            load_weather_csv(bad.encode("utf-8"))

    def test_optional_columns_default(self):
        minimal = "temperature\n33.5\n"
        records = load_weather_csv(minimal.encode("utf-8"))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].dry_bulb_c, 33.5)
        self.assertEqual(records[0].relative_humidity_pct, 50.0)
        self.assertEqual(records[0].ghi_wh_m2, 0.0)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_weather_csv(Path("does_not_exist_weather.csv"))


class TestRunAllWithConfigData(unittest.TestCase):
    def test_run_all_accepts_config_dict_and_csv_records(self):
        import json

        from acsim.simulation import run_all

        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
        config["simulation"]["duration_hours"] = 2
        config["simulation"]["dt_minutes"] = 60

        records = load_weather_csv(
            b"timestamp,dry_bulb_c,ghi_wh_m2\n"
            b"2026-07-01 12:00:00,40,700\n"
            b"2026-07-01 13:00:00,41,650\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            summaries = run_all(
                config_data=config,
                output_dir=tmp,
                weather_records=records,
            )
        self.assertEqual(len(summaries), 4)
        for summary in summaries:
            self.assertGreater(summary["energy_kwh"], 0.0)


if __name__ == "__main__":
    unittest.main()
