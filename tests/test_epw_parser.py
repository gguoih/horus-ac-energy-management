"""تست‌های پارسر EPW با فایل مصنوعی کوچک (SYNTHETIC) در حافظه دیسک موقت."""

import math
import tempfile
import unittest
from pathlib import Path

from acsim.weather.epw_parser import EPWParser


def _data_line(
    *,
    year=2024,
    month=7,
    day=15,
    hour=13,
    dry_bulb="40.5",
    minute=0,
    rh="20.0",
    wind="2.5",
) -> str:
    parts = ["0"] * 42
    parts[0] = str(year)
    parts[1] = str(month)
    parts[2] = str(day)
    parts[3] = str(hour)
    parts[4] = str(minute)
    parts[6] = dry_bulb
    parts[7] = "10.0"
    parts[8] = rh
    parts[9] = "101325"
    parts[13] = "500"  # Global Horizontal Radiation (EPW field 14)
    parts[14] = "700"  # Direct Normal Radiation (EPW field 15)
    parts[15] = "100"  # Diffuse Horizontal Radiation (EPW field 16)
    parts[21] = wind
    parts[22] = "3"
    return ",".join(parts)


HEADER_LINES = [
    "LOCATION,Kashan,Esfahan,Iran,TMYx,407850,33.98,51.43,3.5,1000",
    "DESIGN CONDITIONS,0",
    "TYPICAL/EXTREME PERIODS,0",
    "GROUND TEMPERATURES,0,10.5,bad-value,12.5",
    "HOLIDAYS/DAYLIGHT SAVINGS,Yes,3,9,0",
    "COMMENTS 1,synthetic test file",
    "COMMENTS 2,second comment",
    "DATA PERIODS,1,1,data",
]

MINIMAL_HEADER_LINES = [
    "LOCATION",
    "DESIGN CONDITIONS",
    "TYPICAL/EXTREME PERIODS",
    "GROUND TEMPERATURES",
    "HOLIDAYS/DAYLIGHT SAVINGS",
    "COMMENTS 1",
    "COMMENTS 2",
    "DATA PERIODS",
]


def _write_epw(lines: list[str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    path = Path(tmp.name) / "synthetic.epw"
    path.write_text("\n".join(lines) + "\n", encoding="latin-1")
    return tmp, path


class TestEPWParserSynthetic(unittest.TestCase):
    def test_parse_full_and_minimal_headers(self):
        tmp, path = _write_epw(
            [
                *HEADER_LINES,
                _data_line(),
                "1,2,3",
                _data_line(month=13),
                "",
                _data_line(hour=25),
                _data_line(dry_bulb="9999"),
            ]
        )
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        self.assertEqual(parser.header.location.city, "Kashan")
        self.assertEqual(parser.header.location.wmo_number, 407850)
        self.assertEqual(parser.header.ground_temperatures, [10.5, 0.0, 12.5])
        self.assertEqual(parser.header.holidays_daylight_savings["dst_observed"], "Yes")
        self.assertEqual(parser.header.data_periods["num_periods"], 1)
        self.assertEqual(len(parser.records), 2)
        self.assertAlmostEqual(parser.records[0].dry_bulb_c, 40.5)
        # Official EPW field order: 14=Global, 15=Direct Normal, 16=Diffuse.
        self.assertAlmostEqual(parser.records[0].ghi_wh_m2, 500.0)
        self.assertAlmostEqual(parser.records[0].dni_wh_m2, 700.0)
        self.assertAlmostEqual(parser.records[0].dhi_wh_m2, 100.0)
        self.assertTrue(math.isnan(parser.records[1].dry_bulb_c))
        self.assertGreaterEqual(len(parser._parse_errors), 3)

    def test_minimal_header_defaults(self):
        tmp, path = _write_epw([*MINIMAL_HEADER_LINES, _data_line()])
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        self.assertEqual(parser.header.location.city, "Unknown")
        self.assertEqual(parser.header.holidays_daylight_savings["dst_observed"], "No")
        self.assertEqual(parser.header.data_periods["num_periods"], 0)
        self.assertEqual(len(parser.records), 1)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            EPWParser("does_not_exist.epw").parse()

    def test_short_file_raises(self):
        tmp, path = _write_epw(["LOCATION,only-one-line"])
        self.addCleanup(tmp.cleanup)
        with self.assertRaises(ValueError):
            EPWParser(path).parse()

    def test_dataframe_and_scenarios(self):
        tmp, path = _write_epw(
            [
                *HEADER_LINES,
                _data_line(hour=13),
                _data_line(hour=14, dry_bulb="44.0"),
                _data_line(day=16, hour=13, dry_bulb="30.0"),
            ]
        )
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        df = parser.to_dataframe()
        self.assertEqual(len(df), 3)
        self.assertIn("dry_bulb_c", df.columns)
        stats = parser.get_statistics()
        self.assertEqual(stats["records_count"], 3)
        self.assertAlmostEqual(stats["temperature"]["max_c"], 44.0)
        self.assertEqual(parser.get_hottest_month(), "july")
        self.assertEqual(len(parser.get_hottest_day()), 2)
        self.assertGreater(len(parser.get_design_day(percentile=0.0)), 0)
        self.assertIsInstance(parser.get_weekly_scenarios(), list)

    def test_to_dataframe_without_parse_raises(self):
        with self.assertRaises(ValueError):
            EPWParser("whatever.epw").to_dataframe()

    def test_leap_day_and_range_warnings_keep_records(self):
        tmp, path = _write_epw(
            [
                *HEADER_LINES,
                _data_line(year=2024, month=2, day=29, hour=24),
                _data_line(dry_bulb="80", rh="150", wind="-2"),
            ]
        )
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        self.assertEqual(len(parser.records), 2)
        first = parser.records[0].timestamp
        self.assertEqual(
            (first.year, first.month, first.day, first.hour), (2024, 2, 29, 23)
        )
        warnings = [e for e in parser._parse_errors if "هشدار" in e]
        self.assertEqual(len(warnings), 3)

    def test_safe_float_missing_markers(self):
        self.assertTrue(math.isnan(EPWParser._safe_float("9999")))
        self.assertTrue(math.isnan(EPWParser._safe_float("-9999")))
        self.assertTrue(math.isnan(EPWParser._safe_float("not-a-number")))
        self.assertEqual(EPWParser._safe_float("12.5"), 12.5)

    def test_records_carry_header_timezone(self):
        # EPW timestamps are local standard time; the header time_zone (3.5 in
        # the synthetic header, like Kashan +03:30) must ride on every record
        # so solar_position converts local->UTC correctly.
        from datetime import timedelta

        tmp, path = _write_epw([*HEADER_LINES, _data_line(hour=13)])
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        ts = parser.records[0].timestamp
        self.assertIsNotNone(ts.tzinfo)
        self.assertEqual(ts.utcoffset(), timedelta(hours=3.5))
        self.assertEqual(ts.hour, 12)

    def test_missing_timezone_defaults_to_utc_aware(self):
        from datetime import timedelta

        tmp, path = _write_epw([*MINIMAL_HEADER_LINES, _data_line(hour=13)])
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        ts = parser.records[0].timestamp
        self.assertIsNotNone(ts.tzinfo)
        self.assertEqual(ts.utcoffset(), timedelta(hours=0))

    def test_solar_elevation_at_local_noon_kashan_summer(self):
        # Local noon in Kashan (33.98N) mid-July: sun elevation > 70 deg
        # (pvlib SPA reference ~77 deg). Guards the D-R6-TZ regression where
        # naive-as-UTC gave ~44 deg.
        from acsim.solar import solar_position

        tmp, path = _write_epw([*HEADER_LINES, _data_line(hour=13)])
        self.addCleanup(tmp.cleanup)
        parser = EPWParser(path).parse()
        pos = solar_position(parser.records[0].timestamp, 33.98, 51.43)
        self.assertGreater(pos.elevation_deg, 70.0)
        self.assertLess(abs(pos.hour_angle_deg), 10.0)


if __name__ == "__main__":
    unittest.main()
