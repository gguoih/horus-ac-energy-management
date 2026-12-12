"""ComfortCalculator: pythermalcomfort path and handwritten fallback."""

import sys
import unittest

from acsim.core import ComfortCalculator, ComfortStatus


def _has_pythermalcomfort() -> bool:
    if "pythermalcomfort" not in sys.modules:
        try:
            import pythermalcomfort  # noqa: F401
        except ImportError:
            return False
    return sys.modules.get("pythermalcomfort") is not None


class TestComfortFallback(unittest.TestCase):
    def test_fallback_when_library_blocked(self):
        sentinel_top = sys.modules.get("pythermalcomfort")
        sentinel_models = sys.modules.get("pythermalcomfort.models")
        sys.modules["pythermalcomfort"] = None  # type: ignore[assignment]
        sys.modules["pythermalcomfort.models"] = None  # type: ignore[assignment]
        try:
            result = ComfortCalculator.calculate(24.0, 50.0, 35.0)
        finally:
            for name, sentinel in (
                ("pythermalcomfort", sentinel_top),
                ("pythermalcomfort.models", sentinel_models),
            ):
                if sentinel is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = sentinel
        self.assertEqual(result.status, ComfortStatus.COMFORT)
        self.assertAlmostEqual(result.pmv, 0.0, delta=0.01)


@unittest.skipUnless(_has_pythermalcomfort(), "pythermalcomfort not installed")
class TestComfortPythermalcomfort(unittest.TestCase):
    def test_reference_point_near_neutral(self):
        # 25 C, RH 50%, met 1.2, clo 0.5, v 0.1 m/s: Fanger PMV near zero.
        result = ComfortCalculator.calculate(25.0, 50.0, 35.0)
        self.assertLessEqual(abs(result.pmv), 0.35)
        self.assertEqual(result.status, ComfortStatus.COMFORT)
        self.assertGreaterEqual(result.ppd, 5.0)
        self.assertLessEqual(result.ppd, 20.0)

    def test_hot_room_is_overheat(self):
        result = ComfortCalculator.calculate(32.0, 50.0, 40.0)
        self.assertGreater(result.pmv, 0.5)
        self.assertEqual(result.status, ComfortStatus.OVERHEAT)

    def test_cold_room_is_undercool(self):
        result = ComfortCalculator.calculate(18.0, 40.0, 5.0)
        self.assertLess(result.pmv, -0.5)
        self.assertEqual(result.status, ComfortStatus.UNDERCOOL)


if __name__ == "__main__":
    unittest.main()
