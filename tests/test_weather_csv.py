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


class TestCsvWeatherBranches(unittest.TestCase):
    def test_header_only_csv_is_empty(self):
        with self.assertRaises(ValueError):
            load_weather_csv(b"timestamp,dry_bulb_c\n")

    def test_explicit_column_map(self):
        payload = b"time_fa,temp_fa\n2026-07-01 12:00,38.0\n"
        records = load_weather_csv(
            payload,
            column_map={"timestamp": "time_fa", "dry_bulb_c": "temp_fa"},
        )
        self.assertEqual(records[0].dry_bulb_c, 38.0)

    def test_persian_alias_columns(self):
        payload = "زمان,دما,رطوبت\n2026-07-01 12:00,36.5,25\n".encode()
        records = load_weather_csv(payload)
        self.assertEqual(records[0].dry_bulb_c, 36.5)
        self.assertEqual(records[0].relative_humidity_pct, 25.0)

    def test_comma_decimal_separator(self):
        payload = b'timestamp,dry_bulb_c\n2026-07-01 12:00,"40,5"\n'
        records = load_weather_csv(payload)
        self.assertEqual(records[0].dry_bulb_c, 40.5)

    def test_invalid_timestamp_becomes_none_but_row_kept(self):
        payload = b"timestamp,dry_bulb_c\nnot-a-date,39.0\n"
        records = load_weather_csv(payload)
        self.assertIsNone(records[0].timestamp)
        self.assertEqual(records[0].dew_point_c, 29.0)

    def test_negative_wind_and_pressure_use_defaults(self):
        payload = (
            b"timestamp,dry_bulb_c,wind_speed_ms,atmospheric_pressure_pa\n"
            b"2026-07-01 12:00,39.0,-3,-5\n"
        )
        records = load_weather_csv(payload)
        self.assertEqual(records[0].wind_speed_ms, 1.0)
        self.assertEqual(records[0].atmospheric_pressure_pa, 101325.0)

    def test_out_of_range_temperature_rejected(self):
        payload = b"timestamp,dry_bulb_c\n2026-07-01 12:00,100\n"
        with self.assertRaises(ValueError):
            load_weather_csv(payload)

    def test_negative_solar_rejected(self):
        payload = b"timestamp,dry_bulb_c,ghi_wh_m2\n2026-07-01 12:00,39.0,-10\n"
        with self.assertRaises(ValueError):
            load_weather_csv(payload)

    def test_mixed_valid_and_invalid_rows_rejected(self):
        payload = b"timestamp,dry_bulb_c\n2026-07-01 12:00,39.0\n2026-07-01 13:00,NA\n"
        with self.assertRaises(ValueError):
            load_weather_csv(payload)

    def test_loads_from_file_path(self):
        payload = b"timestamp,dry_bulb_c\n2026-07-01 12:00,37.0\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "weather.csv"
            path.write_bytes(payload)
            records = load_weather_csv(path)
        self.assertEqual(records[0].dry_bulb_c, 37.0)

    def test_latin1_encoding_fallback(self):
        payload = b"timestamp,dry_bulb_c,note\n2026-07-01 12:00,39.0,caf\xe9\n"
        records = load_weather_csv(payload)
        self.assertEqual(records[0].dry_bulb_c, 39.0)
        explicit = load_weather_csv(payload, encoding="latin-1")
        self.assertEqual(explicit[0].dry_bulb_c, 39.0)


class TestCsvWeatherProperty(unittest.TestCase):
    def test_in_range_temperatures_load(self):
        from hypothesis import HealthCheck, given, settings
        from hypothesis import strategies as st

        @given(
            temp=st.floats(
                min_value=-50.0,
                max_value=55.0,
                allow_nan=False,
                allow_infinity=False,
            )
        )
        @settings(
            max_examples=30,
            deadline=2000,
            suppress_health_check=[HealthCheck.too_slow],
        )
        def check(temp):
            payload = f"timestamp,dry_bulb_c\n2026-07-01 12:00,{temp!r}\n".encode()
            records = load_weather_csv(payload)
            self.assertAlmostEqual(records[0].dry_bulb_c, temp)

        check()

    def test_out_of_range_temperatures_rejected(self):
        from hypothesis import HealthCheck, given, settings
        from hypothesis import strategies as st

        @given(
            temp=st.floats(
                min_value=60.5,
                max_value=200.0,
                allow_nan=False,
                allow_infinity=False,
            )
        )
        @settings(
            max_examples=30,
            deadline=2000,
            suppress_health_check=[HealthCheck.too_slow],
        )
        def check(temp):
            payload = f"timestamp,dry_bulb_c\n2026-07-01 12:00,{temp!r}\n".encode()
            with self.assertRaises(ValueError):
                load_weather_csv(payload)

        check()


if __name__ == "__main__":
    unittest.main()
