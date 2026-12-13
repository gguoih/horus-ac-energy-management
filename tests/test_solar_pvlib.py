"""Cross-check acsim.solar (NOAA formulas) against pvlib SPA.

pvlib is a research-extra dependency; when absent the whole module is
skipped. Tolerances are documented per assertion: SPA is the reference
implementation, NOAA worksheet formulas agree well inside them.
"""

import unittest
from datetime import UTC, datetime

from acsim.solar import solar_position

try:
    import pvlib
    from pvlib import solarposition

    HAS_PVLIB = True
except ImportError:
    HAS_PVLIB = False

KASHAN_LAT = 33.9667
KASHAN_LON = 51.4801

# (label, datetime UTC, elevation tolerance deg, azimuth tolerance deg)
# Measured NOAA-vs-SPA diffs at Kashan are <=0.006 deg elevation and
# <=0.01 deg azimuth; tolerances below keep >10x margin.
CASES = [
    ("equinox solar noon-ish", datetime(2025, 3, 20, 9, 0, tzinfo=UTC), 0.1, 0.5),
    ("June morning", datetime(2025, 6, 21, 4, 30, tzinfo=UTC), 0.1, 0.5),
    ("June evening", datetime(2025, 6, 21, 14, 30, tzinfo=UTC), 0.1, 0.5),
    ("December morning", datetime(2025, 12, 21, 8, 0, tzinfo=UTC), 0.1, 0.5),
    ("nowcast midday", datetime(2025, 9, 10, 10, 0, tzinfo=UTC), 0.1, 0.5),
]


def _spa_value(spa, column: str) -> float:
    value = spa[column]
    return float(value.iloc[0]) if hasattr(value, "iloc") else float(value)


def _angle_diff_deg(a: float, b: float) -> float:
    diff = (a - b + 180.0) % 360.0 - 180.0
    return diff


@unittest.skipUnless(HAS_PVLIB, "pvlib not installed (research extra)")
class TestSolarAgainstPvlib(unittest.TestCase):
    def test_elevation_azimuth_match_spa(self):
        for label, dt, elev_tol, az_tol in CASES:
            with self.subTest(label=label):
                ours = solar_position(dt, KASHAN_LAT, KASHAN_LON)
                spa = solarposition.spa_python(dt, KASHAN_LAT, KASHAN_LON)
                self.assertAlmostEqual(
                    ours.elevation_deg, _spa_value(spa, "elevation"), delta=elev_tol
                )
                self.assertAlmostEqual(
                    _angle_diff_deg(ours.azimuth_deg, _spa_value(spa, "azimuth")),
                    0.0,
                    delta=az_tol,
                )


@unittest.skipUnless(HAS_PVLIB, "pvlib not installed (research extra)")
class TestPvlibEpwRead(unittest.TestCase):
    def test_read_epw_kashan_matches_internal_parser(self):
        from pathlib import Path

        from acsim.weather import load_kashan_weather

        epw_path = Path(
            "weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw"
        )
        self.assertTrue(epw_path.exists(), f"missing Kashan EPW: {epw_path}")
        pv_data, _meta = pvlib.iotools.read_epw(str(epw_path))
        ours = load_kashan_weather().records
        self.assertEqual(len(pv_data), len(ours))
        # First full day dry-bulb agreement (both parse the same EPW file).
        # pvlib names the EPW temperature column ``temp_air``.
        for idx in (0, 100, 1000, 5000):
            self.assertAlmostEqual(
                float(pv_data["temp_air"].iloc[idx]),
                ours[idx].dry_bulb_c,
                delta=0.2,
            )
            self.assertAlmostEqual(
                float(pv_data["ghi"].iloc[idx]),
                ours[idx].ghi_wh_m2,
                delta=1.0,
            )

    def test_read_epw_all_six_profiles_match_internal_parser(self):
        # R8: pvlib read_epw cross-check for every TMYx profile.
        from pathlib import Path

        from acsim.weather.epw_parser import (
            WEATHER_PROFILES,
            load_weather_by_profile,
        )

        for name, profile in sorted(WEATHER_PROFILES.items()):
            with self.subTest(profile=name):
                epw_path = Path(profile.relative_path)
                self.assertTrue(epw_path.is_file(), f"missing EPW: {epw_path}")
                pv_data, _meta = pvlib.iotools.read_epw(str(epw_path))
                ours = load_weather_by_profile(name).records
                self.assertEqual(len(pv_data), 8760)
                self.assertEqual(len(ours), 8760)
                for idx in (0, 100, 1000, 5000, 8759):
                    self.assertAlmostEqual(
                        float(pv_data["temp_air"].iloc[idx]),
                        ours[idx].dry_bulb_c,
                        delta=0.2,
                    )
                    self.assertAlmostEqual(
                        float(pv_data["ghi"].iloc[idx]),
                        ours[idx].ghi_wh_m2 or 0.0,
                        delta=1.0,
                    )


if __name__ == "__main__":
    unittest.main()
