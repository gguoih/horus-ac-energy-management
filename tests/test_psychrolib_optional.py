"""PsychroLib is optional: room_model must import and step without it.

Regression test for the unguarded ``psy.SetUnitSystem`` call that raised
NameError on import whenever PsychroLib was absent (clean ``uv sync``
without the research extra). The blocker runs in a subprocess so the
already-importable psychrolib in the parent interpreter cannot leak in.
"""

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

_NO_PSYCHROLIB_PROGRAM = """
import sys


class _PsychroLibBlocker:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "psychrolib" or fullname.startswith("psychrolib."):
            raise ImportError("psychrolib blocked by test")
        return None


sys.meta_path.insert(0, _PsychroLibBlocker())
if "psychrolib" in sys.modules:
    del sys.modules["psychrolib"]

from acsim.thermal.room_model import EnhancedRoom, RoomParameters, WeatherConditions

import acsim.thermal.room_model as room_model

assert room_model.PSYCHROLIB_AVAILABLE is False, "expected PsychroLib unavailable"

room = EnhancedRoom(
    RoomParameters(ua_w_per_k=180.0, thermal_capacity_wh_per_k=4500.0),
    initial_indoor_c=29.0,
    initial_indoor_rh_pct=50.0,
)
weather = WeatherConditions(
    outdoor_dry_bulb_c=35.0,
    outdoor_wet_bulb_c=24.0,
    outdoor_relative_humidity_pct=50.0,
    outdoor_dew_point_c=20.0,
    atmospheric_pressure_pa=101325.0,
    dni_wh_m2=100.0,
    dhi_wh_m2=50.0,
    ghi_wh_m2=150.0,
    wind_speed_ms=1.0,
    wind_direction_deg=180.0,
    timestamp="test",
)
result = room.step(weather=weather, cooling_w=3000.0, dt_hours=0.25, occupied=False)
assert result.indoor_dry_bulb_c < 29.0, result.indoor_dry_bulb_c
print("OK psychrolib-absent step:", round(result.indoor_dry_bulb_c, 3))
"""


class TestPsychroLibOptional(unittest.TestCase):
    def test_room_model_imports_and_steps_without_psychrolib(self):
        result = subprocess.run(  # noqa: S603
            [sys.executable, "-c", _NO_PSYCHROLIB_PROGRAM],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK psychrolib-absent step:", result.stdout)


if __name__ == "__main__":
    unittest.main()
