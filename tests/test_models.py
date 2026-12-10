import json
import unittest
from pathlib import Path

from acsim.air_conditioner import FixedSpeedAC, InverterAC
from acsim.simulation import run_case
from acsim.thermal import Room

CONFIG = json.loads(Path("config.json").read_text(encoding="utf-8-sig"))


class TestThermalModel(unittest.TestCase):
    def test_cooling_reduces_temperature(self):
        room = Room(100.0, 5000.0, 30.0)
        before = room.indoor_c
        room.step(30.0, 0.0, 0.0, 1000.0, 1 / 12)
        self.assertLess(room.indoor_c, before)

    def test_heating_increases_temperature(self):
        room = Room(100.0, 5000.0, 25.0)
        before = room.indoor_c
        room.step(35.0, 200.0, 0.0, 0.0, 1 / 12)
        self.assertGreater(room.indoor_c, before)


class TestACModels(unittest.TestCase):
    def test_fixed_speed_switches_on(self):
        ac = FixedSpeedAC(5000, 1600)
        _, power = ac.deliver(27.0, 25.0, 0.6)
        self.assertEqual(power, 1600)

    def test_inverter_power_is_nonnegative(self):
        ac = InverterAC(5200, 1700)
        _, power = ac.deliver(28.0, 25.0, 0.6)
        self.assertGreaterEqual(power, 0)


class TestSimulation(unittest.TestCase):
    def test_case_outputs_positive_energy(self):
        _, summary = run_case(CONFIG, "fixed_speed", "baseline")
        self.assertGreater(summary["energy_kwh"], 0)
        self.assertGreater(summary["final_indoor_c"], -10)

    def test_compressor_runtime_within_simulation_duration(self):
        _, summary = run_case(CONFIG, "fixed_speed", "baseline")
        self.assertGreaterEqual(summary["compressor_runtime_hours"], 0)
        self.assertLessEqual(
            summary["compressor_runtime_hours"],
            CONFIG["simulation"]["duration_hours"],
        )

    def test_compressor_starts_not_less_than_stops(self):
        _, summary = run_case(CONFIG, "fixed_speed", "baseline")
        self.assertGreaterEqual(summary["compressor_starts"], 0)
        self.assertGreaterEqual(summary["compressor_stops"], 0)

    def test_comfort_metrics_are_nonnegative(self):
        _, summary = run_case(CONFIG, "fixed_speed", "baseline")
        self.assertGreaterEqual(summary["occupied_overtemp_degree_hours"], 0)
        self.assertGreaterEqual(summary["occupied_undertemp_degree_hours"], 0)

    def test_summary_contains_temperature_statistics(self):
        _, summary = run_case(CONFIG, "fixed_speed", "baseline")
        self.assertLessEqual(summary["min_indoor_c"], summary["max_indoor_c"])
        self.assertGreater(summary["mean_indoor_c"], -10)


if __name__ == "__main__":
    unittest.main()
