"""Phase 4 physics tests: ISO 6946 UA, 2R2C equivalence, DOE-2 maps, CoolProp."""

import subprocess
import sys
import unittest
from pathlib import Path

from acsim.air_conditioner.enhanced_ac import (
    ACPerformanceMap,
    BiquadraticCoefficients,
    DatasheetPoint,
    EnhancedFixedSpeedAC,
    EnhancedInverterAC,
    create_default_biquadratic_performance_map,
    create_default_performance_map,
    fit_biquadratic_coefficients,
    interpolate_datasheet_capacity_power,
)
from acsim.lab_state import LabState
from acsim.thermal.envelope import (
    MaterialLayer,
    derive_ua_w_per_k,
    layer_for_material,
    u_value_w_per_m2k,
)
from acsim.thermal.room_model import EnhancedRoom, RoomParameters, WeatherConditions

REPO_ROOT = Path(__file__).resolve().parents[1]


def _weather(
    outdoor_c: float = 35.0, dni: float = 0.0, dhi: float = 0.0
) -> WeatherConditions:
    return WeatherConditions(
        outdoor_dry_bulb_c=outdoor_c,
        outdoor_wet_bulb_c=outdoor_c - 10.0,
        outdoor_relative_humidity_pct=30.0,
        outdoor_dew_point_c=outdoor_c - 18.0,
        atmospheric_pressure_pa=101325.0,
        dni_wh_m2=dni,
        dhi_wh_m2=dhi,
        ghi_wh_m2=dni + dhi,
        wind_speed_ms=1.0,
        wind_direction_deg=180.0,
        timestamp="test",
    )


class TestISO6946(unittest.TestCase):
    def test_single_layer_u_value(self):
        layer = MaterialLayer(thickness_m=0.20, conductivity_w_per_m_k=0.72)
        expected = 1.0 / (0.13 + 0.20 / 0.72 + 0.04)
        self.assertAlmostEqual(u_value_w_per_m2k([layer]), expected, places=9)

    def test_multi_layer_resistances_add(self):
        layers = [layer_for_material("brick", 0.20), layer_for_material("tile", 0.02)]
        expected = 1.0 / (0.13 + 0.20 / 0.72 + 0.02 / 1.30 + 0.04)
        self.assertAlmostEqual(u_value_w_per_m2k(layers), expected, places=9)

    def test_unknown_material_raises(self):
        with self.assertRaises(ValueError):
            layer_for_material("unobtainium", 0.1)

    def test_derive_ua_breakdown_sums(self):
        estimate = derive_ua_w_per_k(
            length_m=5.0,
            width_m=3.6,
            height_m=2.5,
            window_area_m2=4.0,
            window_glass_type="double",
            wall_material="brick",
            wall_thickness_cm=20.0,
        )
        self.assertEqual(estimate.evidence, "ASSUMED")
        self.assertAlmostEqual(
            estimate.ua_w_per_k,
            sum(e.ua_w_per_k for e in estimate.elements),
            places=9,
        )
        by_name = {e.name: e for e in estimate.elements}
        gross_wall = 2 * (5.0 + 3.6) * 2.5
        self.assertAlmostEqual(by_name["walls"].area_m2, gross_wall - 4.0, places=9)
        self.assertAlmostEqual(by_name["window"].u_w_per_m2k, 2.8, places=9)
        self.assertGreater(estimate.ua_w_per_k, 0.0)

    def test_include_floor_false_drops_floor(self):
        with_floor = derive_ua_w_per_k(4.0, 3.5, 2.7, include_floor=True)
        without = derive_ua_w_per_k(4.0, 3.5, 2.7, include_floor=False)
        self.assertLess(without.ua_w_per_k, with_floor.ua_w_per_k)

    def test_derived_default_lab_geometry_near_legacy_ua(self):
        estimate = derive_ua_w_per_k(
            length_m=4.0,
            width_m=3.5,
            height_m=2.7,
            window_area_m2=2.0,
            window_glass_type="single",
            wall_thickness_cm=20.0,
        )
        # ASSUMED derivation of the same nominal room: same order as 180 W/K.
        self.assertTrue(120.0 < estimate.ua_w_per_k < 320.0, estimate.ua_w_per_k)


class Test2R2C(unittest.TestCase):
    def _params(self, use_2r2c: bool) -> RoomParameters:
        return RoomParameters(
            ua_w_per_k=180.0,
            thermal_capacity_wh_per_k=4500.0,
            volume_m3=45.0,
            window_area_m2=0.0,
            infiltration_ach=0.0,
            use_2r2c=use_2r2c,
            wall_capacity_wh_per_k=3375.0,
            wall_coupling_factor=2.0,
        )

    def test_steady_state_equivalence_exact_flux(self):
        # Tout=35, Tin held at 25 by cooling exactly UA*(35-25)=1800 W.
        # 2R2C wall node at steady profile (30 C) must not drift.
        params = self._params(use_2r2c=True)
        room = EnhancedRoom(params, initial_indoor_c=25.0, initial_indoor_rh_pct=50.0)
        room.wall_temperature_c = 30.0
        result = room.step(
            weather=_weather(35.0),
            cooling_w=1800.0,
            dt_hours=0.25,
            occupied=False,
            internal_gain_override_w=0.0,
            latent_cooling_fraction=0.0,
        )
        self.assertAlmostEqual(result.indoor_dry_bulb_c, 25.0, places=6)
        self.assertAlmostEqual(room.wall_temperature_c, 30.0, places=6)

    def test_long_run_both_converge_to_outdoor(self):
        finals = {}
        for label, use in (("1r1c", False), ("2r2c", True)):
            room = EnhancedRoom(self._params(use), initial_indoor_c=25.0)
            for _ in range(800):  # 200 h at dt=0.25
                result = room.step(
                    weather=_weather(35.0),
                    cooling_w=0.0,
                    dt_hours=0.25,
                    occupied=False,
                    internal_gain_override_w=0.0,
                )
            finals[label] = result.indoor_dry_bulb_c
        self.assertAlmostEqual(finals["1r1c"], 35.0, delta=0.05)
        self.assertAlmostEqual(finals["2r2c"], 35.0, delta=0.05)
        self.assertAlmostEqual(finals["1r1c"], finals["2r2c"], delta=0.1)

    def test_wall_lag_transient_differs(self):
        # Step change in outdoor temperature: 2R2C air node responds slower
        # in the first hour because the wall mass buffers the flux.
        temps = {}
        for label, use in (("1r1c", False), ("2r2c", True)):
            room = EnhancedRoom(self._params(use), initial_indoor_c=25.0)
            for _ in range(4):
                result = room.step(
                    weather=_weather(40.0),
                    cooling_w=0.0,
                    dt_hours=0.25,
                    occupied=False,
                    internal_gain_override_w=0.0,
                )
            temps[label] = result.indoor_dry_bulb_c
        self.assertGreater(temps["1r1c"], temps["2r2c"])
        self.assertGreater(temps["1r1c"] - temps["2r2c"], 0.05)

    def test_invalid_wall_capacity_raises(self):
        with self.assertRaises(ValueError):
            EnhancedRoom(RoomParameters(use_2r2c=True, wall_capacity_wh_per_k=4500.0))

    def test_default_path_is_1r1c_unchanged(self):
        room = EnhancedRoom(self._params(use_2r2c=False), initial_indoor_c=25.0)
        result = room.step(
            weather=_weather(35.0),
            cooling_w=0.0,
            dt_hours=1.0,
            occupied=False,
            internal_gain_override_w=0.0,
        )
        # Legacy: dT = UA*(35-25)*1h / 4500 Wh/K = 0.4 K exactly.
        self.assertAlmostEqual(result.indoor_dry_bulb_c, 25.4, places=9)


class TestBiquadraticAndDatasheet(unittest.TestCase):
    def test_biquadratic_at_rated_point(self):
        pm = create_default_biquadratic_performance_map()
        ac = EnhancedFixedSpeedAC(pm)
        point = ac.deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=35.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        self.assertAlmostEqual(
            point.total_capacity_w, pm.rated_cooling_capacity_w, places=6
        )
        self.assertAlmostEqual(point.cop, 7034.0 / 2100.0, places=6)

    def test_biquadratic_hotter_outdoor_less_capacity_more_power(self):
        pm = create_default_biquadratic_performance_map()
        mild = EnhancedInverterAC(pm).deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=35.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        hot = EnhancedInverterAC(pm).deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=45.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        self.assertLess(hot.total_capacity_w, mild.total_capacity_w)
        self.assertGreater(hot.input_power_w, mild.input_power_w)

    def test_legacy_path_unchanged_without_map(self):
        pm = create_default_performance_map()
        self.assertIsNone(pm.biquadratic_capacity)
        self.assertEqual(pm.datasheet_points, [])
        point = EnhancedFixedSpeedAC(pm).deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=45.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        # Legacy linear derating: 1 - 0.005*(45-35) = 0.95
        self.assertAlmostEqual(
            point.total_capacity_w, pm.rated_cooling_capacity_w * 0.95, places=6
        )

    def test_datasheet_bilinear_exact_and_midpoint_and_clamp(self):
        points = [
            DatasheetPoint(35.0, 27.0, 7000.0, 2100.0),
            DatasheetPoint(35.0, 21.0, 6600.0, 1900.0),
            DatasheetPoint(25.0, 27.0, 7600.0, 1800.0),
            DatasheetPoint(25.0, 21.0, 7200.0, 1600.0),
        ]
        cap, _power = interpolate_datasheet_capacity_power(points, 35.0, 27.0)
        self.assertAlmostEqual(cap, 7000.0, places=9)
        cap_mid, power_mid = interpolate_datasheet_capacity_power(points, 30.0, 24.0)
        self.assertAlmostEqual(
            cap_mid, (7000.0 + 6600.0 + 7600.0 + 7200.0) / 4, places=9
        )
        self.assertAlmostEqual(
            power_mid, (2100.0 + 1900.0 + 1800.0 + 1600.0) / 4, places=9
        )
        cap_clamped, _ = interpolate_datasheet_capacity_power(points, 60.0, 27.0)
        self.assertAlmostEqual(cap_clamped, 7000.0, places=9)

    def test_datasheet_incomplete_grid_raises(self):
        points = [DatasheetPoint(35.0, 27.0, 7000.0, 2100.0)] * 4
        with self.assertRaises(ValueError):
            interpolate_datasheet_capacity_power(points, 35.0, 27.0)

    def test_fit_biquadratic_recovers_coefficients(self):
        truth = BiquadraticCoefficients(
            c0=1.0, c1=-0.01, c2=-0.0002, c3=0.015, c4=0.0001, c5=-0.0003
        )
        points = []
        for t_out in (25.0, 35.0, 45.0):
            for t_in in (21.0, 24.0, 27.0):
                factor = truth.factor(t_out - 35.0, t_in - 27.0)
                points.append(
                    DatasheetPoint(t_out, t_in, 7000.0 * factor, 2100.0 * factor)
                )
        fitted = fit_biquadratic_coefficients(points, 7000.0, 35.0, 27.0, "capacity")
        for got, want in zip(
            (fitted.c0, fitted.c1, fitted.c2, fitted.c3, fitted.c4, fitted.c5),
            (truth.c0, truth.c1, truth.c2, truth.c3, truth.c4, truth.c5),
            strict=True,
        ):
            self.assertAlmostEqual(got, want, delta=1e-6)

    def test_datasheet_map_drives_capacity(self):
        points = [
            DatasheetPoint(35.0, 27.0, 7000.0, 2100.0),
            DatasheetPoint(35.0, 21.0, 6600.0, 1900.0),
            DatasheetPoint(25.0, 27.0, 7600.0, 1800.0),
            DatasheetPoint(25.0, 21.0, 7200.0, 1600.0),
        ]
        pm = ACPerformanceMap(datasheet_points=points)
        point = EnhancedFixedSpeedAC(pm).deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=35.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        self.assertAlmostEqual(point.total_capacity_w, 7000.0, places=6)
        self.assertAlmostEqual(point.cop, 7000.0 / 2100.0, places=6)


class TestSolarIncidence(unittest.TestCase):
    def _room(self, orientation: str, incidence: bool) -> EnhancedRoom:
        return EnhancedRoom(
            RoomParameters(
                window_area_m2=4.0,
                window_orientation=orientation,
                use_solar_incidence=incidence,
            ),
            initial_indoor_c=25.0,
        )

    def _weather(self, timestamp: str) -> WeatherConditions:
        return WeatherConditions(
            outdoor_dry_bulb_c=35.0,
            outdoor_wet_bulb_c=20.0,
            outdoor_relative_humidity_pct=30.0,
            outdoor_dew_point_c=15.0,
            atmospheric_pressure_pa=101325.0,
            dni_wh_m2=800.0,
            dhi_wh_m2=100.0,
            ghi_wh_m2=900.0,
            wind_speed_ms=1.0,
            wind_direction_deg=180.0,
            timestamp=timestamp,
        )

    def test_july_noon_south_beam_reduced_vs_legacy(self):
        # Kashan July noon: sun elevation ~78 deg, south vertical plane
        # receives far less beam than the legacy 0.8*DNI approximation.
        when = "2026-07-01T12:00:00"
        legacy = self._room("south", incidence=False)._compute_solar_gain(
            self._weather(when), 12.0
        )
        incidence = self._room("south", incidence=True)._compute_solar_gain(
            self._weather(when), 12.0
        )
        self.assertLess(incidence, legacy * 0.6)

    def test_night_beam_zero_with_incidence(self):
        room = self._room("south", incidence=True)
        gain = room._compute_solar_gain(self._weather("2026-07-01T00:00:00"), 0.0)
        # Only diffuse term remains at night (DHI=100 in fixture -> small).
        self.assertLess(gain, 4.0 * 100.0 * 0.5 * 0.7 + 1.0)

    def test_unparseable_timestamp_falls_back(self):
        room = self._room("south", incidence=True)
        gain = room._compute_solar_gain(self._weather("test"), 12.0)
        # Fallback factor 0.8 on DNI, same as legacy south path.
        expected = (800.0 * 0.8 + 100.0 * 0.5) * 4.0 * 0.7
        self.assertAlmostEqual(gain, expected, places=6)

    def test_default_is_incidence_on(self):
        self.assertTrue(RoomParameters().use_solar_incidence)


class TestLabStatePhase4(unittest.TestCase):
    def test_defaults_are_legacy(self):
        state = LabState()
        self.assertEqual(state.thermal_model, "1r1c")
        self.assertEqual(state.ua_derivation, "direct")
        room = state.to_config()["room"]
        self.assertEqual(room["ua_w_per_k"], 180.0)
        self.assertFalse(room["use_2r2c"])

    def test_iso6946_derivation_in_config(self):
        state = LabState(ua_derivation="iso6946")
        room = state.to_config()["room"]
        expected = derive_ua_w_per_k(
            length_m=state.length_m,
            width_m=state.width_m,
            height_m=state.height_m,
            window_area_m2=state.window_area_m2,
            window_glass_type=state.window_glass_type,
            wall_material=state.wall_material,
            wall_thickness_cm=state.wall_thickness_cm,
            ceiling_material=state.ceiling_material,
            floor_material=state.floor_material,
        ).ua_w_per_k
        self.assertAlmostEqual(room["ua_w_per_k"], expected, places=9)

    def test_2r2c_fields_roundtrip(self):
        state = LabState(thermal_model="2r2c")
        room = state.to_config()["room"]
        self.assertTrue(room["use_2r2c"])
        restored = LabState.from_dict(state.to_dict())
        self.assertEqual(restored.thermal_model, "2r2c")
        self.assertEqual(restored.to_dict(), state.to_dict())

    def test_invalid_thermal_model_rejected(self):
        state = LabState(thermal_model="3r3c")
        self.assertTrue(any("thermal_model" in e for e in state.validate()))

    def test_from_config_legacy_defaults(self):
        state = LabState.from_config({"room": {"ua_w_per_k": 200.0}})
        self.assertEqual(state.thermal_model, "1r1c")
        self.assertEqual(state.ua_derivation, "direct")


_NO_COOLPROP_PROGRAM = """
import sys


class _Blocker:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "CoolProp" or fullname.startswith("CoolProp."):
            raise ImportError("CoolProp blocked by test")
        return None


sys.meta_path.insert(0, _Blocker())
if "CoolProp" in sys.modules:
    del sys.modules["CoolProp"]

from acsim.refrigerant import coolprop_available, saturation_density_kg_m3

assert coolprop_available() is False
assert saturation_density_kg_m3("R410A", 25.0) is None
print("OK coolprop-absent fallback")
"""


class TestCoolPropOptional(unittest.TestCase):
    def test_module_imports_and_fallback_without_coolprop(self):
        result = subprocess.run(  # noqa: S603
            [sys.executable, "-c", _NO_COOLPROP_PROGRAM],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK coolprop-absent fallback", result.stdout)

    def test_density_when_available(self):
        from acsim.refrigerant import coolprop_available, saturation_density_kg_m3

        if not coolprop_available():
            self.skipTest("CoolProp not installed in this environment")
        density = saturation_density_kg_m3("R410A", 25.0, vapor_quality=1.0)
        self.assertIsNotNone(density)
        self.assertTrue(20.0 < density < 80.0)  # type: ignore[operator]

    def test_flag_off_by_default_no_density(self):
        pm = create_default_performance_map()
        point = EnhancedFixedSpeedAC(pm).deliver(
            indoor_c=27.0,
            indoor_rh_pct=50.0,
            setpoint_c=25.0,
            deadband_c=0.6,
            outdoor_c=35.0,
            dt_hours=0.25,
            forced_fraction=1.0,
        )
        self.assertIsNone(point.suction_density_kg_m3)


if __name__ == "__main__":
    unittest.main()
