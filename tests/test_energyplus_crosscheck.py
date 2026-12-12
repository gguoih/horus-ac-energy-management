"""EnergyPlus cross-check runs only when a binary is available."""

import os
import shutil
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
_env_binary = os.environ.get("ENERGYPLUS_BIN")
HAS_BINARY = shutil.which("energyplus") is not None or (
    _env_binary is not None and Path(_env_binary).is_file()
)


@unittest.skipUnless(
    HAS_BINARY, "energyplus binary not on PATH (or set ENERGYPLUS_BIN)"
)
class TestEnergyPlusCrosscheck(unittest.TestCase):
    def test_crosscheck_metrics_are_finite_and_reported(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "energyplus_crosscheck", REPO_ROOT / "scripts" / "energyplus_crosscheck.py"
        )
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        metrics = module.compare(shutil.which("energyplus") or _env_binary)
        self.assertGreater(metrics["mae_c"], 0.0)
        self.assertLess(metrics["mae_c"], 10.0)
        report = REPO_ROOT / "docs" / "ENERGYPLUS_CROSSCHECK.md"
        self.assertTrue(report.is_file())


if __name__ == "__main__":
    unittest.main()
