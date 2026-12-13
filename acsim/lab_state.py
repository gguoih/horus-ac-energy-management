"""وضعیت آزمایشگاه شبیه‌سازی (LabState) — منبع واحد پارامترها برای داشبورد و موتور.

``LabState`` به dict پیکربندی مورد انتظار ``acsim.simulation.run_case``
تبدیل می‌شود (``to_config``) و از آن نیز خوانده می‌شود (``from_config``).
همهٔ پارامترهای پیش‌فرض برچسب ``ASSUMED`` دارند تا وقتی با دادهٔ واقعی
کالیبره شوند.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields
from typing import Any

from acsim.thermal.envelope import derive_ua_w_per_k

PARAMETER_EVIDENCE = "ASSUMED"
AC_KINDS = ("fixed_speed", "inverter")
STRATEGIES = ("baseline", "scheduled", "adaptive")
CONTROLLER_TYPES = ("legacy", "pid", "mpc")
THERMAL_MODELS = ("1r1c", "2r2c")
UA_DERIVATIONS = ("direct", "iso6946")
WEATHER_PROFILE_NAMES = (
    "kashan",
    "tehran",
    "ahvaz",
    "bandar_abbas",
    "rasht",
    "mashhad",
)
MPC_EVIDENCE_LABEL = "ASSUMED - uncalibrated MPC weights"

_NUMERIC_FIELDS = (
    "duration_hours",
    "dt_minutes",
    "initial_indoor_c",
    "occupied_start_hour",
    "occupied_end_hour",
    "ua_w_per_k",
    "thermal_capacity_wh_per_k",
    "wall_capacity_wh_per_k",
    "wall_coupling_factor",
    "internal_gain_w_occupied",
    "internal_gain_w_unoccupied",
    "solar_gain_w_peak",
    "length_m",
    "width_m",
    "height_m",
    "wall_thickness_cm",
    "window_count",
    "window_area_m2",
    "latitude_deg",
    "longitude_deg",
    "shading_coefficient",
    "infiltration_ach",
    "occupants",
    "equipment_gain_w",
    "lighting_gain_w",
    "cooling_capacity_w",
    "input_power_w",
    "min_on_time_h",
    "min_off_time_h",
    "fan_power_w",
    "min_fraction",
    "occupied_setpoint_c",
    "unoccupied_setpoint_c",
    "comfort_tolerance_c",
    "deadband_c",
    "mpc_horizon_hours",
    "mpc_energy_weight",
    "mpc_comfort_weight",
    "mpc_max_delta_pct_per_step",
    "mpc_min_on_output_pct",
    "mpc_energy_price_irr_per_kwh",
    "pid_kp",
    "pid_ki",
    "pid_kd",
    "pid_derivative_filter_tau_hours",
    "tariff_per_kwh",
    "window_open_fraction",
    "curtain_fraction",
    "window_azimuth_deg",
    "outdoor_clearance_factor",
    "outdoor_wall_azimuth_deg",
    "outdoor_height_above_ground_m",
    "pipe_length_m",
    "supply_voltage_v",
    "power_factor",
    "cable_length_m",
    "cable_cross_section_mm2",
)

_BOOL_FIELDS = (
    "doors_open",
    "ventilation_on",
    "use_economizer",
    "power_unknown",
    "use_solar_incidence",
    "pid_derivative_on_measurement",
    "is_top_floor",
    "outdoor_canopy",
    "swing_enabled",
)

ADJACENT_BOUNDARIES = ("exterior", "conditioned", "ground")
OUTDOOR_EXPOSURES = ("neutral", "sun", "partial", "shade")
AC_MODES = ("cool", "dry", "fan")
FAN_SPEEDS = ("auto", "low", "med", "high")


@dataclass
class LabState:
    """همهٔ پارامترهای یک آزمایش شبیه‌سازی کولر گازی."""

    duration_hours: float = 24.0
    dt_minutes: float = 5.0
    initial_indoor_c: float = 29.0
    occupied_start_hour: float = 8.0
    occupied_end_hour: float = 23.0
    ua_w_per_k: float = 180.0
    ua_derivation: str = "direct"
    thermal_model: str = "1r1c"
    wall_capacity_wh_per_k: float = 3375.0
    wall_coupling_factor: float = 2.0
    thermal_capacity_wh_per_k: float = 4500.0
    internal_gain_w_occupied: float = 350.0
    internal_gain_w_unoccupied: float = 80.0
    solar_gain_w_peak: float = 650.0
    length_m: float = 4.0
    width_m: float = 3.5
    height_m: float = 2.7
    wall_material: str = "brick"
    wall_thickness_cm: float = 20.0
    ceiling_material: str = "concrete"
    floor_material: str = "tile"
    window_count: int = 1
    window_area_m2: float = 2.0
    window_orientation: str = "south"
    window_glass_type: str = "single"
    use_solar_incidence: bool = True
    latitude_deg: float = 33.9667
    longitude_deg: float = 51.4801
    shading_coefficient: float = 0.7
    infiltration_ach: float = 0.5
    occupants: int = 2
    equipment_gain_w: float = 150.0
    lighting_gain_w: float = 100.0
    doors_open: bool = False
    ventilation_on: bool = False
    ac_kind: str = "fixed_speed"
    cooling_capacity_w: float = 7034.0
    input_power_w: float = 1600.0
    min_on_time_h: float = 0.05
    min_off_time_h: float = 0.05
    fan_power_w: float = 45.0
    min_fraction: float = 0.22
    power_unknown: bool = False
    occupied_setpoint_c: float = 25.0
    unoccupied_setpoint_c: float = 27.0
    comfort_tolerance_c: float = 1.0
    deadband_c: float = 0.6
    strategy: str = "baseline"
    controller_type: str = "legacy"
    use_economizer: bool = False
    mpc_horizon_hours: float = 2.0
    mpc_energy_weight: float = 1.0
    mpc_comfort_weight: float = 10.0
    mpc_optimizer: str = "grid"
    mpc_min_on_steps: int = 0
    mpc_min_off_steps: int = 0
    mpc_max_delta_pct_per_step: float = 100.0
    mpc_min_on_output_pct: float = 25.0
    mpc_energy_price_irr_per_kwh: float = 0.0
    pid_kp: float = 20.0
    pid_ki: float = 5.0
    pid_kd: float = 1.0
    pid_derivative_on_measurement: bool = False
    pid_derivative_filter_tau_hours: float = 0.0
    tariff_per_kwh: float = 0.0
    weather_profile: str = "kashan"
    floor_level: int = 0
    is_top_floor: bool = False
    adjacent_above: str = "exterior"
    adjacent_below: str = "exterior"
    window_open_fraction: float = 0.0
    curtain_fraction: float = 0.0
    window_azimuth_deg: float = 180.0
    outdoor_unit_exposure: str = "neutral"
    outdoor_canopy: bool = False
    outdoor_clearance_factor: float = 1.0
    outdoor_wall_azimuth_deg: float = 180.0
    outdoor_height_above_ground_m: float = 1.0
    pipe_length_m: float = 3.0
    supply_voltage_v: float = 220.0
    power_factor: float = 0.85
    cable_length_m: float = 0.0
    cable_cross_section_mm2: float = 2.5
    ac_mode: str = "cool"
    fan_speed: str = "auto"
    swing_enabled: bool = False
    device_preset_id: str = ""
    parameter_evidence: str = PARAMETER_EVIDENCE

    def validate(self) -> list[str]:
        errors: list[str] = []
        vals: dict[str, float] = {}
        for name in _NUMERIC_FIELDS:
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
            ):
                errors.append(f"{name} باید عدد متناهی باشد.")
            else:
                vals[name] = float(value)

        def chk(name: str, ok: bool, message: str) -> None:
            if name in vals and not ok:
                errors.append(message)

        chk(
            "duration_hours",
            vals.get("duration_hours", 1) > 0,
            "duration_hours باید مثبت باشد.",
        )
        chk(
            "dt_minutes",
            0 < vals.get("dt_minutes", 1) <= 1440,
            "dt_minutes باید در بازه (۰، ۱۴۴۰] باشد.",
        )
        chk(
            "initial_indoor_c",
            -10 <= vals.get("initial_indoor_c", 0) <= 60,
            "initial_indoor_c خارج از بازه فیزیکی است.",
        )
        for name in ("occupied_start_hour", "occupied_end_hour"):
            chk(name, 0 <= vals.get(name, -1) <= 24, f"{name} باید بین ۰ و ۲۴ باشد.")
        chk("ua_w_per_k", vals.get("ua_w_per_k", 1) > 0, "ua_w_per_k باید مثبت باشد.")
        chk(
            "thermal_capacity_wh_per_k",
            vals.get("thermal_capacity_wh_per_k", 1) > 0,
            "thermal_capacity_wh_per_k باید مثبت باشد.",
        )
        for name in ("length_m", "width_m", "height_m", "wall_thickness_cm"):
            chk(name, vals.get(name, 1) > 0, f"{name} باید مثبت باشد.")
        chk(
            "window_area_m2",
            vals.get("window_area_m2", 0) >= 0,
            "window_area_m2 نباید منفی باشد.",
        )
        chk(
            "shading_coefficient",
            0 <= vals.get("shading_coefficient", -1) <= 1,
            "shading_coefficient باید بین ۰ و ۱ باشد.",
        )
        chk(
            "latitude_deg",
            -90 <= vals.get("latitude_deg", 999) <= 90,
            "latitude_deg باید بین -۹۰ و ۹۰ باشد.",
        )
        chk(
            "longitude_deg",
            -180 <= vals.get("longitude_deg", 999) <= 180,
            "longitude_deg باید بین -۱۸۰ و ۱۸۰ باشد.",
        )
        chk(
            "infiltration_ach",
            0 <= vals.get("infiltration_ach", -1) <= 20,
            "infiltration_ach خارج از بازه معتبر است.",
        )
        for name in _NUMERIC_FIELDS:
            if name.endswith("_gain_w") or name in (
                "internal_gain_w_occupied",
                "internal_gain_w_unoccupied",
                "solar_gain_w_peak",
            ):
                chk(name, vals.get(name, 0) >= 0, f"{name} نباید منفی باشد.")
        for name in ("occupants", "window_count"):
            if name in vals and (vals[name] != int(vals[name]) or vals[name] < 0):
                errors.append(f"{name} باید عدد صحیح نامنفی باشد.")
        chk(
            "cooling_capacity_w",
            vals.get("cooling_capacity_w", 1) > 0,
            "cooling_capacity_w باید مثبت باشد.",
        )
        if not self.power_unknown:
            chk(
                "input_power_w",
                vals.get("input_power_w", 1) > 0,
                "input_power_w باید مثبت باشد (یا power_unknown=True).",
            )
        chk(
            "min_on_time_h",
            vals.get("min_on_time_h", 0) >= 0,
            "min_on_time_h نباید منفی باشد.",
        )
        chk(
            "min_off_time_h",
            vals.get("min_off_time_h", 0) >= 0,
            "min_off_time_h نباید منفی باشد.",
        )
        chk(
            "fan_power_w",
            vals.get("fan_power_w", 0) >= 0,
            "fan_power_w نباید منفی باشد.",
        )
        chk(
            "min_fraction",
            0 < vals.get("min_fraction", 0) <= 1,
            "min_fraction باید در بازه (۰، ۱] باشد.",
        )
        chk(
            "comfort_tolerance_c",
            vals.get("comfort_tolerance_c", -1) >= 0,
            "comfort_tolerance_c نباید منفی باشد.",
        )
        chk(
            "deadband_c",
            vals.get("deadband_c", -1) >= 0,
            "deadband_c نباید منفی باشد.",
        )
        chk(
            "mpc_horizon_hours",
            vals.get("mpc_horizon_hours", 0) > 0,
            "mpc_horizon_hours باید مثبت باشد.",
        )
        chk(
            "mpc_energy_weight",
            vals.get("mpc_energy_weight", -1) >= 0,
            "mpc_energy_weight نباید منفی باشد.",
        )
        chk(
            "mpc_comfort_weight",
            vals.get("mpc_comfort_weight", -1) >= 0,
            "mpc_comfort_weight نباید منفی باشد.",
        )
        chk(
            "mpc_max_delta_pct_per_step",
            0 < vals.get("mpc_max_delta_pct_per_step", 0) <= 100,
            "mpc_max_delta_pct_per_step باید در بازه (۰، ۱۰۰] باشد.",
        )
        chk(
            "mpc_min_on_output_pct",
            0 <= vals.get("mpc_min_on_output_pct", -1) <= 100,
            "mpc_min_on_output_pct باید در بازه [۰، ۱۰۰] باشد.",
        )
        chk(
            "mpc_energy_price_irr_per_kwh",
            vals.get("mpc_energy_price_irr_per_kwh", -1) >= 0,
            "mpc_energy_price_irr_per_kwh نباید منفی باشد (۰ یعنی بدون قیمت).",
        )
        chk(
            "pid_derivative_filter_tau_hours",
            vals.get("pid_derivative_filter_tau_hours", -1) >= 0,
            "pid_derivative_filter_tau_hours نباید منفی باشد.",
        )
        if self.mpc_optimizer not in ("grid", "slsqp"):
            errors.append(
                f"mpc_optimizer نامعتبر است: {self.mpc_optimizer!r} (مجاز: ('grid', 'slsqp'))."
            )
        for step_field in ("mpc_min_on_steps", "mpc_min_off_steps"):
            step_value = getattr(self, step_field)
            if (
                isinstance(step_value, bool)
                or not isinstance(step_value, int)
                or step_value < 0
            ):
                errors.append(f"{step_field} باید عدد صحیح نامنفی باشد.")
        chk(
            "tariff_per_kwh",
            vals.get("tariff_per_kwh", -1) >= 0,
            "tariff_per_kwh نباید منفی باشد.",
        )
        if self.ac_kind not in AC_KINDS:
            errors.append(f"ac_kind نامعتبر است: {self.ac_kind!r} (مجاز: {AC_KINDS}).")
        if self.strategy not in STRATEGIES:
            errors.append(
                f"strategy نامعتبر است: {self.strategy!r} (مجاز: {STRATEGIES})."
            )
        if self.controller_type not in CONTROLLER_TYPES:
            errors.append(
                f"controller_type نامعتبر است: {self.controller_type!r} (مجاز: {CONTROLLER_TYPES})."
            )
        if self.thermal_model not in THERMAL_MODELS:
            errors.append(
                f"thermal_model نامعتبر است: {self.thermal_model!r} (مجاز: {THERMAL_MODELS})."
            )
        if self.ua_derivation not in UA_DERIVATIONS:
            errors.append(
                f"ua_derivation نامعتبر است: {self.ua_derivation!r} (مجاز: {UA_DERIVATIONS})."
            )
        if self.weather_profile not in WEATHER_PROFILE_NAMES:
            errors.append(
                f"weather_profile نامعتبر است: {self.weather_profile!r} "
                f"(مجاز: {WEATHER_PROFILE_NAMES})."
            )
        for _frac in (
            "window_open_fraction",
            "curtain_fraction",
            "outdoor_clearance_factor",
        ):
            chk(_frac, 0 <= vals.get(_frac, -1) <= 1, f"{_frac} باید بین ۰ و ۱ باشد.")
        for _az in ("window_azimuth_deg", "outdoor_wall_azimuth_deg"):
            chk(_az, 0 <= vals.get(_az, -1) <= 360, f"{_az} باید بین ۰ و ۳۶۰ باشد.")
        chk(
            "outdoor_height_above_ground_m",
            vals.get("outdoor_height_above_ground_m", -1) >= 0,
            "outdoor_height_above_ground_m نباید منفی باشد.",
        )
        chk(
            "pipe_length_m",
            vals.get("pipe_length_m", 0) > 0,
            "pipe_length_m باید مثبت باشد.",
        )
        chk(
            "supply_voltage_v",
            100 <= vals.get("supply_voltage_v", 0) <= 300,
            "supply_voltage_v باید بین ۱۰۰ و ۳۰۰ ولت باشد.",
        )
        chk(
            "power_factor",
            0 < vals.get("power_factor", 0) <= 1,
            "power_factor باید در بازه (۰، ۱] باشد.",
        )
        chk(
            "cable_length_m",
            vals.get("cable_length_m", -1) >= 0,
            "cable_length_m نباید منفی باشد.",
        )
        chk(
            "cable_cross_section_mm2",
            vals.get("cable_cross_section_mm2", 0) > 0,
            "cable_cross_section_mm2 باید مثبت باشد.",
        )
        if (
            isinstance(self.floor_level, bool)
            or not isinstance(self.floor_level, int)
            or not 0 <= self.floor_level <= 50
        ):
            errors.append("floor_level باید عدد صحیح بین ۰ و ۵۰ باشد.")
        if self.adjacent_above not in ADJACENT_BOUNDARIES:
            errors.append(f"adjacent_above نامعتبر است: {self.adjacent_above!r}.")
        if self.adjacent_below not in ADJACENT_BOUNDARIES:
            errors.append(f"adjacent_below نامعتبر است: {self.adjacent_below!r}.")
        if self.outdoor_unit_exposure not in OUTDOOR_EXPOSURES:
            errors.append(
                f"outdoor_unit_exposure نامعتبر است: {self.outdoor_unit_exposure!r}."
            )
        if self.ac_mode not in AC_MODES:
            errors.append(f"ac_mode نامعتبر است: {self.ac_mode!r} (مجاز: {AC_MODES}).")
        if self.fan_speed not in FAN_SPEEDS:
            errors.append(
                f"fan_speed نامعتبر است: {self.fan_speed!r} (مجاز: {FAN_SPEEDS})."
            )
        if self.thermal_model == "2r2c":
            chk(
                "wall_capacity_wh_per_k",
                0
                < vals.get("wall_capacity_wh_per_k", 0)
                < vals.get("thermal_capacity_wh_per_k", 0),
                "wall_capacity_wh_per_k باید بین ۰ و thermal_capacity_wh_per_k باشد.",
            )
            chk(
                "wall_coupling_factor",
                vals.get("wall_coupling_factor", 0) > 1,
                "wall_coupling_factor باید بزرگ‌تر از ۱ باشد.",
            )
        for name in _BOOL_FIELDS:
            if not isinstance(getattr(self, name), bool):
                errors.append(f"{name} باید bool باشد.")
        return errors

    def to_config(self) -> dict[str, Any]:
        errors = self.validate()
        if errors:
            raise ValueError("LabState نامعتبر: " + "; ".join(errors))
        effective_ua_w_per_k = self.ua_w_per_k
        if self.ua_derivation == "iso6946":
            effective_ua_w_per_k = derive_ua_w_per_k(
                length_m=self.length_m,
                width_m=self.width_m,
                height_m=self.height_m,
                window_area_m2=self.window_area_m2,
                window_glass_type=self.window_glass_type,
                wall_material=self.wall_material,
                wall_thickness_cm=self.wall_thickness_cm,
                ceiling_material=self.ceiling_material,
                floor_material=self.floor_material,
            ).ua_w_per_k
        ac_typed: dict[str, Any] = {
            "fixed_speed": {
                "cooling_capacity_w": self.cooling_capacity_w,
                "input_power_w": self.input_power_w,
                "min_on_time_h": self.min_on_time_h,
                "min_off_time_h": self.min_off_time_h,
                "fan_power_w": self.fan_power_w,
            },
            "inverter": {
                "max_cooling_capacity_w": self.cooling_capacity_w,
                "max_input_power_w": self.input_power_w,
                "min_fraction": self.min_fraction,
                "min_on_time_h": self.min_on_time_h,
                "min_off_time_h": self.min_off_time_h,
                "fan_power_w": self.fan_power_w,
            },
            "power_unknown": self.power_unknown,
            "mode": self.ac_mode,
            "fan_speed": self.fan_speed,
            "swing_enabled": self.swing_enabled,
        }
        return {
            "simulation": {
                "duration_hours": self.duration_hours,
                "dt_minutes": self.dt_minutes,
                "initial_indoor_c": self.initial_indoor_c,
                "occupied_start_hour": self.occupied_start_hour,
                "occupied_end_hour": self.occupied_end_hour,
                "weather_profile": self.weather_profile,
            },
            "room": {
                "ua_w_per_k": effective_ua_w_per_k,
                "ua_derivation": self.ua_derivation,
                "thermal_model": self.thermal_model,
                "use_2r2c": self.thermal_model == "2r2c",
                "wall_capacity_wh_per_k": self.wall_capacity_wh_per_k,
                "wall_coupling_factor": self.wall_coupling_factor,
                "thermal_capacity_wh_per_k": self.thermal_capacity_wh_per_k,
                "internal_gain_w_occupied": self.internal_gain_w_occupied,
                "internal_gain_w_unoccupied": self.internal_gain_w_unoccupied,
                "solar_gain_w_peak": self.solar_gain_w_peak,
                "length_m": self.length_m,
                "width_m": self.width_m,
                "height_m": self.height_m,
                "wall_material": self.wall_material,
                "wall_thickness_cm": self.wall_thickness_cm,
                "ceiling_material": self.ceiling_material,
                "floor_material": self.floor_material,
                "window_count": self.window_count,
                "window_area_m2": self.window_area_m2,
                "window_orientation": self.window_orientation,
                "window_glass_type": self.window_glass_type,
                "use_solar_incidence": self.use_solar_incidence,
                "latitude_deg": self.latitude_deg,
                "longitude_deg": self.longitude_deg,
                "shading_coefficient": self.shading_coefficient,
                "infiltration_ach": self.infiltration_ach,
                "occupants": self.occupants,
                "equipment_gain_w": self.equipment_gain_w,
                "lighting_gain_w": self.lighting_gain_w,
                "doors_open": self.doors_open,
                "ventilation_on": self.ventilation_on,
                "floor_level": self.floor_level,
                "is_top_floor": self.is_top_floor,
                "adjacent_above": self.adjacent_above,
                "adjacent_below": self.adjacent_below,
                "window_open_fraction": self.window_open_fraction,
                "curtain_fraction": self.curtain_fraction,
                "window_azimuth_deg": self.window_azimuth_deg,
            },
            "outdoor_unit": {
                "exposure": self.outdoor_unit_exposure,
                "canopy": self.outdoor_canopy,
                "clearance_factor": self.outdoor_clearance_factor,
                "wall_azimuth_deg": self.outdoor_wall_azimuth_deg,
                "height_above_ground_m": self.outdoor_height_above_ground_m,
                "pipe_length_m": self.pipe_length_m,
            },
            "ac": ac_typed,
            "comfort": {
                "occupied_setpoint_c": self.occupied_setpoint_c,
                "unoccupied_setpoint_c": self.unoccupied_setpoint_c,
                "comfort_tolerance_c": self.comfort_tolerance_c,
                "deadband_c": self.deadband_c,
            },
            "mpc": {
                "horizon_hours": self.mpc_horizon_hours,
                "energy_weight": self.mpc_energy_weight,
                "comfort_weight": self.mpc_comfort_weight,
                "optimizer": self.mpc_optimizer,
                "min_on_steps": self.mpc_min_on_steps,
                "min_off_steps": self.mpc_min_off_steps,
                "max_delta_pct_per_step": self.mpc_max_delta_pct_per_step,
                "min_on_output_pct": self.mpc_min_on_output_pct,
                "energy_price_irr_per_kwh": (
                    self.mpc_energy_price_irr_per_kwh
                    if self.mpc_energy_price_irr_per_kwh > 0
                    else None
                ),
                "evidence": MPC_EVIDENCE_LABEL,
            },
            "pid": {
                "kp": self.pid_kp,
                "ki": self.pid_ki,
                "kd": self.pid_kd,
                "derivative_on_measurement": self.pid_derivative_on_measurement,
                "derivative_filter_tau_hours": self.pid_derivative_filter_tau_hours,
                "evidence": MPC_EVIDENCE_LABEL,
            },
            "lab": {
                "tariff_per_kwh": self.tariff_per_kwh,
                "weather_profile": self.weather_profile,
                "parameter_evidence": self.parameter_evidence,
                "ac_kind": self.ac_kind,
                "strategy": self.strategy,
                "controller_type": self.controller_type,
                "use_economizer": self.use_economizer,
                "device_preset_id": self.device_preset_id,
                "electrical": {
                    "supply_voltage_v": self.supply_voltage_v,
                    "power_factor": self.power_factor,
                    "cable_length_m": self.cable_length_m,
                    "cable_cross_section_mm2": self.cable_cross_section_mm2,
                },
            },
        }

    @classmethod
    def from_config(
        cls, config: dict[str, Any], ac_kind: str = "fixed_speed"
    ) -> LabState:
        sim = config.get("simulation", {}) or {}
        room = config.get("room", {}) or {}
        ac = config.get("ac", {}) or {}
        comfort = config.get("comfort", {}) or {}
        mpc = config.get("mpc", {}) or {}
        lab = config.get("lab", {}) or {}
        ou = config.get("outdoor_unit", {}) or {}
        elec = lab.get("electrical", {}) or {}
        ac_all = config.get("ac", {}) or {}
        kind = ac.get("inverter" if ac_kind == "inverter" else "fixed_speed", {}) or {}
        if ac_kind == "inverter":
            capacity = kind.get("max_cooling_capacity_w", 5200.0)
            input_power = kind.get("max_input_power_w", 1700.0)
        else:
            capacity = kind.get("cooling_capacity_w", 7034.0)
            input_power = kind.get("input_power_w", 1600.0)
        return cls(
            duration_hours=sim.get("duration_hours", 24.0),
            dt_minutes=sim.get("dt_minutes", 5.0),
            initial_indoor_c=sim.get("initial_indoor_c", 29.0),
            occupied_start_hour=sim.get("occupied_start_hour", 8.0),
            occupied_end_hour=sim.get("occupied_end_hour", 23.0),
            ua_w_per_k=room.get("ua_w_per_k", 180.0),
            ua_derivation=room.get("ua_derivation", "direct"),
            thermal_model=room.get(
                "thermal_model",
                "2r2c" if room.get("use_2r2c") else "1r1c",
            ),
            wall_capacity_wh_per_k=room.get("wall_capacity_wh_per_k", 3375.0),
            wall_coupling_factor=room.get("wall_coupling_factor", 2.0),
            thermal_capacity_wh_per_k=room.get("thermal_capacity_wh_per_k", 4500.0),
            internal_gain_w_occupied=room.get("internal_gain_w_occupied", 350.0),
            internal_gain_w_unoccupied=room.get("internal_gain_w_unoccupied", 80.0),
            solar_gain_w_peak=room.get("solar_gain_w_peak", 650.0),
            length_m=room.get("length_m", 4.0),
            width_m=room.get("width_m", 3.5),
            height_m=room.get("height_m", 2.7),
            wall_material=room.get("wall_material", "brick"),
            wall_thickness_cm=room.get("wall_thickness_cm", 20.0),
            ceiling_material=room.get("ceiling_material", "concrete"),
            floor_material=room.get("floor_material", "tile"),
            window_count=room.get("window_count", 1),
            window_area_m2=room.get("window_area_m2", 2.0),
            window_orientation=room.get("window_orientation", "south"),
            window_glass_type=room.get("window_glass_type", "single"),
            use_solar_incidence=bool(room.get("use_solar_incidence", True)),
            latitude_deg=room.get("latitude_deg", 33.9667),
            longitude_deg=room.get("longitude_deg", 51.4801),
            shading_coefficient=room.get("shading_coefficient", 0.7),
            infiltration_ach=room.get("infiltration_ach", 0.5),
            occupants=room.get("occupants", 2),
            equipment_gain_w=room.get("equipment_gain_w", 150.0),
            lighting_gain_w=room.get("lighting_gain_w", 100.0),
            doors_open=room.get("doors_open", False),
            ventilation_on=room.get("ventilation_on", False),
            ac_kind=lab.get("ac_kind", ac_kind),
            cooling_capacity_w=capacity,
            input_power_w=input_power,
            min_on_time_h=kind.get("min_on_time_h", 0.05),
            min_off_time_h=kind.get("min_off_time_h", 0.05),
            fan_power_w=kind.get("fan_power_w", 45.0),
            min_fraction=kind.get("min_fraction", 0.22),
            power_unknown=bool(ac.get("power_unknown", False)),
            occupied_setpoint_c=comfort.get("occupied_setpoint_c", 25.0),
            unoccupied_setpoint_c=comfort.get("unoccupied_setpoint_c", 27.0),
            comfort_tolerance_c=comfort.get("comfort_tolerance_c", 1.0),
            deadband_c=comfort.get("deadband_c", 0.6),
            strategy=lab.get("strategy", "baseline"),
            controller_type=lab.get("controller_type", "legacy"),
            use_economizer=bool(lab.get("use_economizer", False)),
            mpc_horizon_hours=mpc.get("horizon_hours", 2.0),
            mpc_energy_weight=mpc.get("energy_weight", 1.0),
            mpc_comfort_weight=mpc.get("comfort_weight", 10.0),
            mpc_optimizer=mpc.get("optimizer", "grid"),
            mpc_min_on_steps=mpc.get("min_on_steps", 0),
            mpc_min_off_steps=mpc.get("min_off_steps", 0),
            mpc_max_delta_pct_per_step=mpc.get("max_delta_pct_per_step", 100.0),
            mpc_min_on_output_pct=mpc.get("min_on_output_pct", 25.0),
            mpc_energy_price_irr_per_kwh=(mpc.get("energy_price_irr_per_kwh") or 0.0),
            pid_kp=(config.get("pid", {}) or {}).get("kp", 20.0),
            pid_ki=(config.get("pid", {}) or {}).get("ki", 5.0),
            pid_kd=(config.get("pid", {}) or {}).get("kd", 1.0),
            pid_derivative_on_measurement=bool(
                (config.get("pid", {}) or {}).get("derivative_on_measurement", False)
            ),
            pid_derivative_filter_tau_hours=(
                (config.get("pid", {}) or {}).get("derivative_filter_tau_hours", 0.0)
            ),
            tariff_per_kwh=lab.get("tariff_per_kwh", 0.0),
            weather_profile=(
                lab.get("weather_profile") or sim.get("weather_profile") or "kashan"
            ),
            floor_level=int(room.get("floor_level", 0)),
            is_top_floor=bool(room.get("is_top_floor", False)),
            adjacent_above=str(room.get("adjacent_above", "exterior")),
            adjacent_below=str(room.get("adjacent_below", "exterior")),
            window_open_fraction=float(room.get("window_open_fraction", 0.0)),
            curtain_fraction=float(room.get("curtain_fraction", 0.0)),
            window_azimuth_deg=float(room.get("window_azimuth_deg", 180.0)),
            outdoor_unit_exposure=str(ou.get("exposure", "neutral")),
            outdoor_canopy=bool(ou.get("canopy", False)),
            outdoor_clearance_factor=float(ou.get("clearance_factor", 1.0)),
            outdoor_wall_azimuth_deg=float(ou.get("wall_azimuth_deg", 180.0)),
            outdoor_height_above_ground_m=float(ou.get("height_above_ground_m", 1.0)),
            pipe_length_m=float(ou.get("pipe_length_m", 3.0)),
            supply_voltage_v=float(elec.get("supply_voltage_v", 220.0)),
            power_factor=float(elec.get("power_factor", 0.85)),
            cable_length_m=float(elec.get("cable_length_m", 0.0)),
            cable_cross_section_mm2=float(elec.get("cable_cross_section_mm2", 2.5)),
            ac_mode=str(ac_all.get("mode", "cool")),
            fan_speed=str(ac_all.get("fan_speed", "auto")),
            swing_enabled=bool(ac_all.get("swing_enabled", False)),
            device_preset_id=str(lab.get("device_preset_id", "")),
            parameter_evidence=lab.get("parameter_evidence", PARAMETER_EVIDENCE),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LabState:
        if not isinstance(data, dict):
            raise TypeError("data باید dict باشد.")
        known = {f.name for f in fields(cls)}
        unknown = sorted(set(data) - known)
        if unknown:
            raise ValueError(f"کلیدهای ناشناخته در LabState: {unknown}")
        return cls(**data)
