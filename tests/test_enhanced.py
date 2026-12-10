import math
import unittest

from acsim.air_conditioner import (
    EnhancedFixedSpeedAC,
    EnhancedInverterAC,
    compute_shr,
    create_default_performance_map,
    interpolate_cop_plr,
)
from acsim.controllers import (
    AdaptiveSetpointController,
    EconomizerController,
    MPCController,
    PIDController,
    pid_control,
)
from acsim.thermal import (
    EnhancedRoom,
    Room,
    RoomParameters,
    WeatherConditions,
)
from acsim.weather import load_kashan_weather


class TestEPWParser(unittest.TestCase):
    """تست پارس فایل EPW کاشان"""

    def test_load_kashan_weather(self):
        parser = load_kashan_weather()
        self.assertEqual(len(parser.records), 8760)
        self.assertEqual(len(parser._parse_errors), 0)

    def test_temperature_range(self):
        parser = load_kashan_weather()
        df = parser.to_dataframe()
        self.assertGreaterEqual(df["dry_bulb_c"].min(), -20.0)
        self.assertLessEqual(df["dry_bulb_c"].max(), 55.0)

    def test_humidity_range(self):
        parser = load_kashan_weather()
        df = parser.to_dataframe()
        self.assertGreaterEqual(df["relative_humidity_pct"].min(), 0.0)
        self.assertLessEqual(df["relative_humidity_pct"].max(), 100.0)

    def test_columns_exist(self):
        parser = load_kashan_weather()
        df = parser.to_dataframe()
        expected_cols = [
            "dry_bulb_c",
            "dew_point_c",
            "relative_humidity_pct",
            "pressure_pa",
            "dni_wh_m2",
            "dhi_wh_m2",
            "ghi_wh_m2",
            "wind_direction_deg",
            "wind_speed_ms",
        ]
        for col in expected_cols:
            self.assertIn(col, df.columns)


class TestEnhancedRoom(unittest.TestCase):
    """تست مدل حرارتی پیشرفته"""

    def setUp(self):
        self.params = RoomParameters(
            ua_w_per_k=180.0,
            thermal_capacity_wh_per_k=4500.0,
            volume_m3=45.0,
        )
        self.room = EnhancedRoom(
            self.params, initial_indoor_c=29.0, initial_indoor_rh_pct=50.0
        )

    def test_cooling_reduces_temperature(self):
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
        before = self.room.state.indoor_dry_bulb_c
        result = self.room.step(
            weather=weather, cooling_w=3000.0, dt_hours=0.25, occupied=False
        )
        self.assertLess(result.indoor_dry_bulb_c, before)

    def test_heating_increases_temperature(self):
        room = EnhancedRoom(
            RoomParameters(ua_w_per_k=180.0, thermal_capacity_wh_per_k=4500.0),
            initial_indoor_c=25.0,
        )
        weather = WeatherConditions(
            outdoor_dry_bulb_c=35.0,
            outdoor_wet_bulb_c=24.0,
            outdoor_relative_humidity_pct=50.0,
            outdoor_dew_point_c=20.0,
            atmospheric_pressure_pa=101325.0,
            dni_wh_m2=0.0,
            dhi_wh_m2=0.0,
            ghi_wh_m2=0.0,
            wind_speed_ms=0.0,
            wind_direction_deg=0.0,
            timestamp="test",
        )
        before = room.state.indoor_dry_bulb_c
        result = room.step(
            weather=weather, cooling_w=0.0, dt_hours=0.25, occupied=False
        )
        self.assertGreater(result.indoor_dry_bulb_c, before)

    def test_compat_room_internal_gain_applied(self):
        """رگرسیون: Room سازگار باید internal_gain_w ورودی را واقعاً اعمال کند.

        باگ قبلی: پارامتر internal_gain_w نادیده گرفته می‌شد (همیشه gain داخلی
        پیش‌فرض EnhancedRoom با occupied=False اعمال می‌شد).
        """
        room_high = Room(180.0, 4500.0, 29.0)
        room_low = Room(180.0, 4500.0, 29.0)
        for _ in range(48):
            room_high.step(36.0, 350.0, 300.0, 0.0, 5.0 / 60.0)
            room_low.step(36.0, 80.0, 300.0, 0.0, 5.0 / 60.0)
        self.assertGreater(room_high.indoor_c, room_low.indoor_c)

    def test_compat_room_solar_gain_applied(self):
        """رگرسیون: Room سازگار باید solar_gain_w ورودی را اعمال کند."""
        room_sunny = Room(180.0, 4500.0, 29.0)
        room_shaded = Room(180.0, 4500.0, 29.0)
        for _ in range(48):
            room_sunny.step(36.0, 100.0, 1000.0, 0.0, 5.0 / 60.0)
            room_shaded.step(36.0, 100.0, 0.0, 0.0, 5.0 / 60.0)
        self.assertGreater(room_sunny.indoor_c, room_shaded.indoor_c)

    def test_solar_gain_positive(self):
        room = EnhancedRoom(
            RoomParameters(window_area_m2=4.0, window_shading_coeff=0.7),
            initial_indoor_c=25.0,
        )
        weather = WeatherConditions(
            outdoor_dry_bulb_c=30.0,
            outdoor_wet_bulb_c=20.0,
            outdoor_relative_humidity_pct=40.0,
            outdoor_dew_point_c=15.0,
            atmospheric_pressure_pa=101325.0,
            dni_wh_m2=800.0,
            dhi_wh_m2=100.0,
            ghi_wh_m2=700.0,
            wind_speed_ms=1.0,
            wind_direction_deg=180.0,
            timestamp="test",
        )
        result = room.step(
            weather=weather, cooling_w=0.0, dt_hours=0.25, occupied=False
        )
        self.assertGreater(result.solar_gain_w, 0)

    def test_comfort_status(self):
        room = EnhancedRoom(
            RoomParameters(), initial_indoor_c=30.0, initial_indoor_rh_pct=50.0
        )
        weather = WeatherConditions(
            outdoor_dry_bulb_c=40.0,
            outdoor_wet_bulb_c=24.0,
            outdoor_relative_humidity_pct=50.0,
            outdoor_dew_point_c=20.0,
            atmospheric_pressure_pa=101325.0,
            dni_wh_m2=0.0,
            dhi_wh_m2=0.0,
            ghi_wh_m2=0.0,
            wind_speed_ms=0.0,
            wind_direction_deg=0.0,
            timestamp="test",
        )
        result = room.step(weather=weather, cooling_w=0.0, dt_hours=1.0, occupied=False)
        self.assertEqual(result.comfort_status, "overheat")

    def test_enthalpy_calculated(self):
        room = EnhancedRoom(
            RoomParameters(), initial_indoor_c=25.0, initial_indoor_rh_pct=50.0
        )
        self.assertIsNotNone(room.state.indoor_enthalpy_kj_kg)
        self.assertGreater(room.state.indoor_enthalpy_kj_kg, 0)


class TestEnhancedAC(unittest.TestCase):
    """تست مدل‌های پیشرفته کولر"""

    def setUp(self):
        self.pm = create_default_performance_map()

    def test_fixed_speed_on_state(self):
        ac = EnhancedFixedSpeedAC(self.pm)
        point = ac.deliver(
            indoor_c=30.0,
            indoor_rh_pct=55.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=38.0,
            dt_hours=0.25,
        )
        self.assertTrue(point.compressor_on)
        self.assertGreater(point.total_capacity_w, 0)
        self.assertGreater(point.input_power_w, 0)
        self.assertGreater(point.cop, 0)

    def test_fixed_speed_off_state(self):
        ac = EnhancedFixedSpeedAC(self.pm)
        point = ac.deliver(
            indoor_c=23.0,
            indoor_rh_pct=55.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=38.0,
            dt_hours=0.25,
        )
        self.assertFalse(point.compressor_on)
        self.assertEqual(point.total_capacity_w, 0.0)
        self.assertEqual(point.input_power_w, 0.0)

    def test_inverter_partial_load(self):
        ac = EnhancedInverterAC(self.pm)
        point = ac.deliver(
            indoor_c=27.0,
            indoor_rh_pct=60.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=35.0,
            dt_hours=0.25,
        )
        self.assertTrue(point.compressor_on)
        self.assertGreater(point.total_capacity_w, 0)
        self.assertLess(point.total_capacity_w, self.pm.rated_cooling_capacity_w)
        self.assertGreaterEqual(point.part_load_ratio, self.pm.min_plr_inverter)

    def test_inverter_forced_fraction_below_min_load_clamped(self):
        """رگرسیون: خروجی اجباری زیر حداقل بار پایدار اینورتر باید به min_plr برسد."""
        ac = EnhancedInverterAC(self.pm)
        point = ac.deliver(
            indoor_c=27.0,
            indoor_rh_pct=55.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=35.0,
            dt_hours=0.25,
            forced_fraction=0.05,
        )
        self.assertTrue(point.compressor_on)
        self.assertGreaterEqual(point.part_load_ratio, self.pm.min_plr_inverter)

    def test_fixed_speed_min_off_blocks_restart(self):
        """استارت مجدد پیش از min_off_time نباید کمپرسور را روشن کند."""
        from acsim.air_conditioner import ACPerformanceMap

        pm = ACPerformanceMap(min_on_time_h=0.0, min_off_time_h=0.5)
        ac = EnhancedFixedSpeedAC(pm)
        kwargs = {
            "indoor_rh_pct": 55.0,
            "setpoint_c": 25.0,
            "deadband_c": 2.0,
            "outdoor_c": 35.0,
            "dt_hours": 0.1,
        }
        self.assertTrue(ac.deliver(indoor_c=28.0, **kwargs).compressor_on)
        self.assertFalse(ac.deliver(indoor_c=24.0, **kwargs).compressor_on)
        # درخواست روشن‌شدن بلافاصله پس از خاموشی: مسدود
        self.assertFalse(ac.deliver(indoor_c=28.0, **kwargs).compressor_on)
        for _ in range(4):
            ac.deliver(indoor_c=24.0, **kwargs)
        # پس از ۰.۵ ساعت خاموشی، استارت مجاز است
        self.assertTrue(ac.deliver(indoor_c=28.0, **kwargs).compressor_on)

    def test_fixed_speed_min_on_blocks_stop(self):
        """توقف پیش از min_on_time نباید کمپرسور را خاموش کند."""
        from acsim.air_conditioner import ACPerformanceMap

        pm = ACPerformanceMap(min_on_time_h=0.3, min_off_time_h=0.0)
        ac = EnhancedFixedSpeedAC(pm)
        kwargs = {
            "indoor_rh_pct": 55.0,
            "setpoint_c": 25.0,
            "deadband_c": 2.0,
            "outdoor_c": 35.0,
            "dt_hours": 0.1,
        }
        self.assertTrue(ac.deliver(indoor_c=28.0, **kwargs).compressor_on)
        self.assertTrue(ac.deliver(indoor_c=24.0, **kwargs).compressor_on)
        self.assertTrue(ac.deliver(indoor_c=24.0, **kwargs).compressor_on)
        self.assertFalse(ac.deliver(indoor_c=24.0, **kwargs).compressor_on)

    def test_inverter_min_on_keeps_min_load(self):
        """اینورترِ گیرکرده زیر min_on باید دست‌کم در min_plr کار کند."""
        from acsim.air_conditioner import ACPerformanceMap

        pm = ACPerformanceMap(min_on_time_h=0.3, min_off_time_h=0.0)
        ac = EnhancedInverterAC(pm)
        kwargs = {
            "indoor_rh_pct": 55.0,
            "setpoint_c": 25.0,
            "deadband_c": 2.0,
            "outdoor_c": 35.0,
            "dt_hours": 0.1,
        }
        ac.deliver(indoor_c=28.0, **kwargs)
        point = ac.deliver(indoor_c=24.0, **kwargs)
        self.assertTrue(point.compressor_on)
        self.assertGreaterEqual(point.part_load_ratio, pm.min_plr_inverter)

    def test_fan_power_added_only_while_on(self):
        """توان فن فقط هنگام کارکرد به توان ورودی اضافه می‌شود."""
        from acsim.air_conditioner import ACPerformanceMap

        kwargs = {
            "indoor_rh_pct": 55.0,
            "setpoint_c": 25.0,
            "deadband_c": 2.0,
            "outdoor_c": 35.0,
            "dt_hours": 0.25,
        }
        with_fan = EnhancedFixedSpeedAC(ACPerformanceMap(fan_power_w=45.0))
        without_fan = EnhancedFixedSpeedAC(ACPerformanceMap(fan_power_w=0.0))
        point_fan = with_fan.deliver(indoor_c=28.0, **kwargs)
        point_no_fan = without_fan.deliver(indoor_c=28.0, **kwargs)
        self.assertEqual(point_fan.fan_power_w, 45.0)
        self.assertAlmostEqual(
            point_fan.input_power_w - point_no_fan.input_power_w, 45.0
        )
        off_point = with_fan.deliver(indoor_c=24.0, **kwargs)
        self.assertEqual(off_point.fan_power_w, 0.0)

    def test_simulation_fan_energy_and_protection_from_config(self):
        """کلیدهای فن/محافظت در config به خلاصه شبیه‌سازی می‌رسند."""
        import copy
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            base_config = json.load(f)

        no_fan = copy.deepcopy(base_config)
        no_fan["ac"]["fixed_speed"]["fan_power_w"] = 0.0
        _, summary_no_fan = run_case(no_fan, "fixed_speed", "baseline")
        self.assertEqual(summary_no_fan["fan_energy_kwh"], 0.0)

        with_fan = copy.deepcopy(base_config)
        with_fan["ac"]["fixed_speed"]["fan_power_w"] = 100.0
        _, summary_fan = run_case(with_fan, "fixed_speed", "baseline")
        self.assertGreater(summary_fan["fan_energy_kwh"], 0.0)
        self.assertLessEqual(summary_fan["fan_energy_kwh"], summary_fan["energy_kwh"])

        protected = copy.deepcopy(base_config)
        protected["ac"]["fixed_speed"]["fan_power_w"] = 0.0
        protected["ac"]["fixed_speed"]["min_off_time_h"] = 5.0
        protected["ac"]["fixed_speed"]["min_on_time_h"] = 0.0
        _, summary_protected = run_case(protected, "fixed_speed", "baseline")
        self.assertLessEqual(
            summary_protected["compressor_starts"],
            summary_no_fan["compressor_starts"],
        )

    def test_inverter_off_state(self):
        ac = EnhancedInverterAC(self.pm)
        point = ac.deliver(
            indoor_c=24.0,
            indoor_rh_pct=55.0,
            setpoint_c=25.0,
            deadband_c=2.0,
            outdoor_c=35.0,
            dt_hours=0.25,
        )
        self.assertFalse(point.compressor_on)
        self.assertEqual(point.total_capacity_w, 0.0)

    def test_shr_within_range(self):
        shr = compute_shr(50.0, 0.75, 0.003)
        self.assertGreaterEqual(shr, 0.40)
        self.assertLessEqual(shr, 0.95)

    def test_shr_decreases_with_humidity(self):
        shr_low = compute_shr(30.0, 0.75, 0.003)
        shr_high = compute_shr(70.0, 0.75, 0.003)
        self.assertGreater(shr_low, shr_high)

    def test_interpolate_cop_plr(self):
        curve = [(0.2, 0.85), (0.5, 0.95), (1.0, 1.0)]
        self.assertAlmostEqual(interpolate_cop_plr(0.2, curve), 0.85)
        self.assertAlmostEqual(interpolate_cop_plr(1.0, curve), 1.0)
        self.assertAlmostEqual(interpolate_cop_plr(0.35, curve), 0.90)


class TestControllers(unittest.TestCase):
    """تست کنترلرهای پیشرفته"""

    def test_pid_cooling_output_positive(self):
        pid = PIDController(kp=2.0, ki=0.1, kd=0.05, setpoint_c=25.0)
        output = pid.compute(30.0, 0.25)
        self.assertGreater(output, 0)
        self.assertLessEqual(output, 100.0)

    def test_pid_at_setpoint_zero_output(self):
        pid = PIDController(kp=2.0, ki=0.1, kd=0.05, setpoint_c=25.0)
        pid.compute(30.0, 0.25)
        output = pid.compute(25.0, 0.25)
        self.assertAlmostEqual(output, 0.0, places=1)

    def test_mpc_output_within_range(self):
        mpc = MPCController(setpoint_c=25.0)
        output = mpc.compute(indoor_c=30.0, outdoor_c=38.0, dt_hours=0.25)
        self.assertGreaterEqual(output, 0)
        self.assertLessEqual(output, 100)

    def test_mpc_cools_when_indoor_above_setpoint_small_dt(self):
        """رگرسیون: با گام زمانی کوچک (۵ دقیقه) هم MPC باید خنک کند.

        باگ قبلی: افق بر حسب گام ثابت (۶ گام) بود؛ با dt=۵ دقیقه افق فقط
        ۳۰ دقیقه می‌شد و سود خنک‌سازی از هزینه انرژی کمتر می‌شد → خروجی صفر.
        """
        mpc = MPCController(setpoint_c=25.0)
        output = mpc.compute(indoor_c=29.0, outdoor_c=38.0, dt_hours=5.0 / 60.0)
        self.assertGreater(output, 0)

    def test_mpc_output_independent_of_dt(self):
        """افق پیش‌بینی بر حسب ساعت است؛ خروجی نباید به dt وابسته باشد."""
        mpc = MPCController(setpoint_c=25.0)
        out_coarse = mpc.compute(indoor_c=29.0, outdoor_c=38.0, dt_hours=0.25)
        out_fine = mpc.compute(indoor_c=29.0, outdoor_c=38.0, dt_hours=5.0 / 60.0)
        self.assertAlmostEqual(out_coarse, out_fine, delta=15.0)

    def test_fixed_speed_forced_fraction_conserves_energy(self):
        """رگرسیون: کولر دورثابت با forced_fraction جزئی نباید خنک‌سازی رایگان بدهد.

        باگ قبلی: ظرفیت کامل تحویل داده می‌شد ولی توان ورودی با کسر ضرب می‌شد.
        """
        pm = create_default_performance_map()
        ac_full = EnhancedFixedSpeedAC(pm)
        ac_half = EnhancedFixedSpeedAC(pm)
        point_full = ac_full.deliver(
            30.0, 50.0, 25.0, 0.6, 38.0, 5.0 / 60.0, forced_fraction=1.0
        )
        point_half = ac_half.deliver(
            30.0, 50.0, 25.0, 0.6, 38.0, 5.0 / 60.0, forced_fraction=0.5
        )
        self.assertAlmostEqual(
            point_half.total_capacity_w, 0.5 * point_full.total_capacity_w, delta=1.0
        )
        # توان ورودی هم تقریباً نصف شود (به‌جز circulating loss در استارت)
        self.assertLess(point_half.input_power_w, 0.65 * point_full.input_power_w)

    def test_mpc_scenario_consumes_energy(self):
        """رگرسیون یکپارچه: سناریوی MPC در شبیه‌سازی کامل انرژی مصرف می‌کند."""
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
        _, summary = run_case(config, "fixed_speed", "baseline", controller_type="mpc")
        self.assertGreater(summary["energy_kwh"], 0.0)
        self.assertLess(summary["occupied_total_comfort_degree_hours"], 20.0)

    def test_occupancy_schedule_is_configurable(self):
        """پنجره حضور از config خوانده می‌شود؛ حضور دائمی گرم‌تر از عدم حضور است."""
        import copy
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            base_config = json.load(f)

        always_config = copy.deepcopy(base_config)
        always_config["simulation"]["occupied_start_hour"] = 0.0
        always_config["simulation"]["occupied_end_hour"] = 24.0
        _, always_summary = run_case(always_config, "fixed_speed", "baseline")

        never_config = copy.deepcopy(base_config)
        never_config["simulation"]["occupied_start_hour"] = 8.0
        never_config["simulation"]["occupied_end_hour"] = 8.0
        _, never_summary = run_case(never_config, "fixed_speed", "baseline")

        self.assertGreater(always_summary["energy_kwh"], never_summary["energy_kwh"])
        self.assertGreater(
            always_summary["occupied_total_comfort_degree_hours"],
            never_summary["occupied_total_comfort_degree_hours"],
        )

    def test_occupancy_schedule_invalid_hours_rejected(self):
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
        config["simulation"]["occupied_start_hour"] = 30.0
        with self.assertRaises(ValueError):
            run_case(config, "fixed_speed", "baseline")

    def test_mpc_higher_energy_weight_reduces_output(self):
        """وزن انرژی بالاتر نباید خروجی بیشتری از وزن عادی بدهد."""
        normal = MPCController(setpoint_c=25.0, energy_weight=1.0, comfort_weight=10.0)
        frugal = MPCController(
            setpoint_c=25.0, energy_weight=100.0, comfort_weight=10.0
        )
        out_normal = normal.compute(indoor_c=27.0, outdoor_c=38.0, dt_hours=0.25)
        out_frugal = frugal.compute(indoor_c=27.0, outdoor_c=38.0, dt_hours=0.25)
        self.assertLessEqual(out_frugal, out_normal)

    def test_mpc_nonfinite_indoor_uses_safe_fallback(self):
        """دمای داخلی نامعتبر → سرمایش کامل محافظتی (۱۰۰٪)."""
        mpc = MPCController(setpoint_c=25.0)
        self.assertEqual(mpc.compute(indoor_c=float("nan"), outdoor_c=38.0), 100.0)

    def test_mpc_config_weights_affect_simulation_energy(self):
        """وزن انرژی بالا در config مصرف سناریوی MPC را کم می‌کند."""
        import copy
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            base_config = json.load(f)
        _, default_summary = run_case(
            copy.deepcopy(base_config), "inverter", "baseline", controller_type="mpc"
        )
        frugal_config = copy.deepcopy(base_config)
        frugal_config["mpc"] = {"energy_weight": 50.0, "comfort_weight": 10.0}
        _, frugal_summary = run_case(
            frugal_config, "inverter", "baseline", controller_type="mpc"
        )
        self.assertLessEqual(
            frugal_summary["energy_kwh"], default_summary["energy_kwh"]
        )

    def test_summary_includes_peak_and_mean_power(self):
        import json

        from acsim.simulation import run_case

        with open("config.json", encoding="utf-8") as f:
            config = json.load(f)
        config["simulation"]["duration_hours"] = 4
        _, summary = run_case(config, "fixed_speed", "baseline")
        self.assertGreater(summary["max_power_w"], 0.0)
        self.assertGreater(summary["mean_power_w"], 0.0)
        self.assertLessEqual(summary["mean_power_w"], summary["max_power_w"])

    def test_compare_summaries_savings_and_cost(self):
        from acsim.simulation import compare_summaries

        baseline = {
            "energy_kwh": 20.0,
            "max_power_w": 2000.0,
            "mean_power_w": 1000.0,
            "compressor_runtime_hours": 12.0,
            "occupied_total_comfort_degree_hours": 1.5,
            "compressor_starts": 10,
        }
        optimized = {
            "energy_kwh": 15.0,
            "max_power_w": 1500.0,
            "mean_power_w": 750.0,
            "compressor_runtime_hours": 9.0,
            "occupied_total_comfort_degree_hours": 1.0,
            "compressor_starts": 8,
        }
        result = compare_summaries(baseline, optimized, tariff_per_kwh=100.0)
        self.assertEqual(result["evidence_level"], "SIMULATED")
        self.assertAlmostEqual(result["savings_kwh"], 5.0)
        self.assertAlmostEqual(result["savings_pct"], 25.0)
        self.assertAlmostEqual(result["cost_savings"], 500.0)
        self.assertAlmostEqual(result["baseline_cost"], 2000.0)

    def test_compare_summaries_without_tariff_has_no_cost(self):
        from acsim.simulation import compare_summaries

        result = compare_summaries({"energy_kwh": 10.0}, {"energy_kwh": 8.0})
        self.assertNotIn("cost_savings", result)
        self.assertAlmostEqual(result["savings_pct"], 20.0)

    def test_adaptive_setpoint_higher_outdoor_higher_setpoint(self):
        asc = AdaptiveSetpointController(base_setpoint_c=25.0)
        sp_35 = asc.compute(outdoor_c=35.0, occupied=True)
        sp_42 = asc.compute(outdoor_c=42.0, occupied=True)
        self.assertGreater(sp_42, sp_35)

    def test_adaptive_setpoint_unoccupied_max(self):
        asc = AdaptiveSetpointController(base_setpoint_c=25.0, max_setpoint_c=28.0)
        sp = asc.compute(outdoor_c=35.0, occupied=False)
        self.assertEqual(sp, 28.0)

    def test_economizer_cool_outdoor(self):
        eco = EconomizerController()
        frac = eco.compute(indoor_c=28.0, outdoor_c=22.0, indoor_rh_pct=50.0)
        self.assertGreater(frac, 0)
        self.assertLessEqual(frac, 1.0)

    def test_economizer_hot_outdoor_zero(self):
        eco = EconomizerController()
        frac = eco.compute(indoor_c=28.0, outdoor_c=38.0, indoor_rh_pct=50.0)
        self.assertEqual(frac, 0.0)

    def test_economizer_high_humidity_zero(self):
        eco = EconomizerController()
        frac = eco.compute(indoor_c=28.0, outdoor_c=22.0, indoor_rh_pct=80.0)
        self.assertEqual(frac, 0.0)

    def test_stateless_pid(self):
        output, _integral, error = pid_control(30.0, 25.0, 0.25)
        self.assertGreater(output, 0)
        self.assertGreater(error, 0)


class TestBackwardCompatibility(unittest.TestCase):
    """تست سازگاری با کد قبلی"""

    def test_old_room_interface(self):
        room = Room(100.0, 5000.0, 30.0)
        before = room.indoor_c
        room.step(30.0, 0.0, 0.0, 1000.0, 1 / 12)
        self.assertLess(room.indoor_c, before)

    def test_old_fixed_speed_interface(self):
        from acsim.air_conditioner import FixedSpeedACWrapper

        ac = FixedSpeedACWrapper(cooling_capacity_w=7034, input_power_w=2237)
        capacity, power = ac.deliver(30.0, 25.0, 0.6)
        self.assertGreater(capacity, 0)
        self.assertGreater(power, 0)


class TestPropertyBased(unittest.TestCase):
    """تست‌های پراپرتی-베ভس با Hypothesis برای اعتبارسنجی عمق‌تر مدل‌ها"""

    def test_pid_output_always_in_range(self):
        """خروجی PID همیشه در [۰، ۱۰۰] بماند، هر چه ورودی باشد."""
        from hypothesis import given
        from hypothesis import strategies as st

        @given(
            indoor_c=st.floats(min_value=-20.0, max_value=60.0, allow_nan=False),
            setpoint_c=st.floats(min_value=10.0, max_value=40.0, allow_nan=False),
            dt_hours=st.floats(min_value=0.01, max_value=1.0, allow_nan=False),
            kp=st.floats(min_value=0.1, max_value=10.0, allow_nan=False),
            ki=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
            kd=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
        )
        def check_pid(indoor_c, setpoint_c, dt_hours, kp, ki, kd):
            pid = PIDController(kp=kp, ki=ki, kd=kd, setpoint_c=setpoint_c)
            output = pid.compute(indoor_c, dt_hours)
            self.assertGreaterEqual(output, 0.0)
            self.assertLessEqual(output, 100.0)

        check_pid()

    def test_enhanced_room_no_nan_temperature(self):
        """دما داخلی هرگز NaN نشده باشد، هر چه بار ورودی باشد."""
        from hypothesis import given
        from hypothesis import strategies as st

        @given(
            outdoor_c=st.floats(min_value=-30.0, max_value=60.0, allow_nan=False),
            internal_gain=st.floats(min_value=0.0, max_value=5000.0, allow_nan=False),
            solar_gain=st.floats(min_value=0.0, max_value=3000.0, allow_nan=False),
            cooling_w=st.floats(min_value=0.0, max_value=5000.0, allow_nan=False),
            dt_hours=st.floats(min_value=0.01, max_value=1.0, allow_nan=False),
        )
        def check_no_nan(outdoor_c, internal_gain, solar_gain, cooling_w, dt_hours):
            room = EnhancedRoom(
                RoomParameters(),
                initial_indoor_c=25.0,
                initial_indoor_rh_pct=50.0,
            )
            weather = WeatherConditions(
                outdoor_dry_bulb_c=outdoor_c,
                outdoor_wet_bulb_c=outdoor_c - 5.0,
                outdoor_relative_humidity_pct=50.0,
                outdoor_dew_point_c=outdoor_c - 10.0,
                atmospheric_pressure_pa=101325.0,
                dni_wh_m2=solar_gain,
                dhi_wh_m2=solar_gain * 0.5,
                ghi_wh_m2=solar_gain,
                wind_speed_ms=1.0,
                wind_direction_deg=180.0,
                timestamp="test",
            )
            result = room.step(
                weather=weather,
                cooling_w=cooling_w,
                dt_hours=dt_hours,
                occupied=False,
            )
            self.assertFalse(math.isnan(result.indoor_dry_bulb_c))
            self.assertFalse(math.isinf(result.indoor_dry_bulb_c))

        check_no_nan()

    def test_enhanced_ac_capacity_never_exceeds_rated(self):
        """ظرفیت کولر هرگز از rated capacity بیشتر نشود."""
        from hypothesis import given
        from hypothesis import strategies as st

        pm = create_default_performance_map()

        @given(
            indoor_c=st.floats(min_value=15.0, max_value=45.0, allow_nan=False),
            indoor_rh=st.floats(min_value=10.0, max_value=90.0, allow_nan=False),
            setpoint_c=st.floats(min_value=18.0, max_value=30.0, allow_nan=False),
            deadband_c=st.floats(min_value=0.5, max_value=4.0, allow_nan=False),
            outdoor_c=st.floats(min_value=20.0, max_value=50.0, allow_nan=False),
            dt_hours=st.floats(min_value=0.01, max_value=1.0, allow_nan=False),
        )
        def check_fixed_speed(
            indoor_c, indoor_rh, setpoint_c, deadband_c, outdoor_c, dt_hours
        ):
            ac = EnhancedFixedSpeedAC(pm)
            point = ac.deliver(
                indoor_c=indoor_c,
                indoor_rh_pct=indoor_rh,
                setpoint_c=setpoint_c,
                deadband_c=deadband_c,
                outdoor_c=outdoor_c,
                dt_hours=dt_hours,
            )
            if point.compressor_on:
                self.assertLessEqual(
                    point.total_capacity_w, pm.rated_cooling_capacity_w * 1.1
                )
                self.assertLessEqual(point.input_power_w, pm.rated_input_power_w * 2.0)

        check_fixed_speed()

    def test_shr_always_in_valid_range(self):
        """SHR همیشه در [۰.۴، ۰.۹۵] باشد."""
        from hypothesis import given
        from hypothesis import strategies as st

        @given(
            rh=st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        )
        def check_shr(rh):
            shr = compute_shr(rh, 0.75, 0.003)
            self.assertGreaterEqual(shr, 0.40)
            self.assertLessEqual(shr, 0.95)

        check_shr()

    def test_economizer_fraction_always_valid(self):
        """بخش سرمایش آزاد (اکونومایزر) همیشه در [۰، ۱] باشد."""
        from hypothesis import HealthCheck, given, settings
        from hypothesis import strategies as st

        eco = EconomizerController()

        @given(
            indoor_c=st.floats(min_value=15.0, max_value=40.0, allow_nan=False),
            outdoor_c=st.floats(min_value=10.0, max_value=45.0, allow_nan=False),
            rh=st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
        )
        @settings(
            max_examples=50,
            deadline=2000,
            suppress_health_check=[HealthCheck.too_slow],
        )
        def check_economizer(indoor_c, outdoor_c, rh):
            frac = eco.compute(indoor_c=indoor_c, outdoor_c=outdoor_c, indoor_rh_pct=rh)
            self.assertGreaterEqual(frac, 0.0)
            self.assertLessEqual(frac, 1.0)

        check_economizer()


if __name__ == "__main__":
    unittest.main()
