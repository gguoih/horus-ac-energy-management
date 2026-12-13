"""موتور شبیه‌سازی مستقل از رابط کاربری.

موازنه انرژی ناحیه (مدل ۱R1C):
``C × dT_in/dt = Q_envelope + Q_solar + Q_internal + Q_ventilation − Q_cooling``
همه خروجی‌ها SIMULATED هستند مگر داده ورودی کاربر (USER_PROVIDED)؛
توان ورودی نامعلوم دستگاه با برچسب UNKNOWN گزارش می‌شود.
"""

import bisect
import csv
import json
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .air_conditioner import (
    ACPerformanceMap,
    EnhancedFixedSpeedAC,
    EnhancedInverterAC,
)
from .controllers import (
    AdaptiveSetpointController,
    EconomizerController,
    MPCController,
    PIDController,
    baseline_setpoint,
    scheduled_setpoint,
)
from .core import (
    AcMode,
    AcStatus,
    ComfortResult,
    RoomConfiguration,
    UniversalCore,
)
from .electrical import current_from_power, load_summary
from .thermal import Room, WeatherConditions, synthetic_outdoor_temperature
from .weather import load_weather_by_profile


def _valid_positive_number(value: object) -> bool:
    """عدد حقیقی مثبت محدود؛ None/رشته/NaN/بی‌نهایت/صفر نامعتبرند."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 0
    )


def _valid_nonnegative_energy(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def condenser_inlet_delta_c(
    exposure: str,
    canopy: bool,
    clearance_factor: float,
    irradiance_wm2: float,
    pipe_length_m: float = 3.0,
) -> float:
    """افزایش دمای هوای ورودی کندانسور نسبت به هوای بیرون (°C) — ASSUMED.

    بر پایه FSEC-PF-302-96 (اثر واقعی سایه روی یونیت خارجی کوچک است:
    میانگین کاهش دمای ورودی ~0.5°C، اوج بعدازظهر ~1.5°C) و Applied
    Energy 2010 (بهبود COP سایه ایده‌آل ≤2.5٪). آفتاب کامل روی بدنه
    و هوای ورودی +2°C در تابش کامل فرض می‌شود؛ سایبان باز ۷۰٪ آن را
    کم می‌کند؛ انسداد گردش هوا (clearance<1) تا +3°C به هوای ورودی
    اضافه می‌کند (بازچرخش هوای خروجی). لوله بلندتر از 3m افت فشار
    معادل کوچکی دارد. پیش‌فرض neutral/clearance=1/pipe=3k عیناً صفر.
    """
    frac = min(1.0, max(0.0, float(irradiance_wm2) / 800.0))
    base = {"neutral": 0.0, "sun": 2.0, "partial": 0.8, "shade": -0.5}.get(
        exposure, 0.0
    ) * frac
    if canopy:
        base *= 0.3
    clearance = min(1.0, max(0.0, float(clearance_factor)))
    recirculation = (1.0 - clearance) * 3.0
    pipe_extra = min(1.0, max(0.0, (float(pipe_length_m) - 3.0) * 0.05))
    return max(-1.0, min(5.0, base + recirculation + pipe_extra))


def _adjacent_boundary_temp(boundary: object) -> float | None:
    """دمای ثابت فضای مجاور (ASSUMED)؛ exterior یعنی همان هوای بیرون."""
    if boundary == "conditioned":
        return 24.0
    if boundary == "ground":
        return 18.0
    return None


_FAN_SPEED_FACTORS = {"auto": 1.0, "low": 0.55, "med": 0.8, "high": 1.15}


def build_step_schedule(duration_hours: float, dt_minutes: float) -> list[int]:
    """برنامه گام‌های زمانی برحسب ثانیه با حساب صحیح.

    مدت کل باید مضرب دقیقی از یک ثانیه باشد. گام اسمی ``dt_minutes``
    است و اگر مدت باقیمانده داشته باشد، یک گام پایانی کوتاه‌تر اضافه
    می‌شود؛ مثلاً ۲۴ ساعت با گام ۷ دقیقه: ۲۰۵ گام ۷دقیقه‌ای + یک گام
    ۵دقیقه‌ای. مجموع همیشه دقیقاً برابر مدت کل است.
    """
    try:
        total_seconds_float = float(duration_hours) * 3600.0
        dt_seconds_float = float(dt_minutes) * 60.0
    except (TypeError, ValueError) as exc:
        raise ValueError("Duration and time step must be numeric.") from exc
    if not math.isfinite(total_seconds_float) or total_seconds_float <= 0:
        raise ValueError("Simulation duration must be positive.")
    if not math.isfinite(dt_seconds_float) or dt_seconds_float <= 0:
        raise ValueError("Simulation time step must be positive.")
    total_seconds = round(total_seconds_float)
    dt_seconds = round(dt_seconds_float)
    if (
        not math.isclose(total_seconds_float, total_seconds, abs_tol=1e-6)
        or not math.isclose(dt_seconds_float, dt_seconds, abs_tol=1e-6)
        or total_seconds <= 0
        or dt_seconds <= 0
    ):
        raise ValueError("Duration and time step must align to whole seconds.")
    full_steps, remainder = divmod(total_seconds, dt_seconds)
    schedule = [dt_seconds] * full_steps
    if remainder:
        schedule.append(remainder)
    return schedule


def _valid_weather_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _weather_series(
    weather_records: list | None, epw_start_index: int
) -> tuple[
    list[float],
    list[float | None],
    list[float],
    list[float | None],
    list[float | None],
    list[float | None],
    list[float | None],
    list[float | None],
    list[float | None],
    list[datetime | None],
]:
    """سری زمانی آب‌وهوا برای نگاه زمانی موتور.

    برمی‌گرداند: (زمان سپری‌شده، دمای خشک، GHI، DNI، DHI، رطوبت نسبی،
    نقطه شبنم، فشار، سرعت باد، timestamp رکوردها). مقادیر تابش/رطوبت
    ناموجود با ``None`` مشخص می‌شوند تا مسیر تولید بتواند بین رکورد
    دارای DNI/DHI واقعی (EPW) و رکورد فقط-GHI (CSV) تمایز بگذارد.
    اگر رکوردها timestamp داشته باشند زمان از همان ساخته می‌شود؛
    در غیر این صورت فرض می‌شود هر رکورد یک ساعت است (EPW ساعتی).
    ``epw_start_index`` آفست رکوردی ابتدای بازه است.
    """
    empty: tuple[
        list[float],
        list[float | None],
        list[float],
        list[float | None],
        list[float | None],
        list[float | None],
        list[float | None],
        list[float | None],
        list[float | None],
        list[datetime | None],
    ] = ([], [], [], [], [], [], [], [], [], [])
    if not weather_records:
        return empty
    selected = list(weather_records)[epw_start_index:]
    if not selected:
        return empty
    timestamps: list[datetime | None] = []
    for rec in selected:
        ts = getattr(rec, "timestamp", None)
        timestamps.append(ts if isinstance(ts, datetime) else None)
    if all(ts is not None for ts in timestamps):
        stamped = [ts for ts in timestamps if ts is not None]
        base = stamped[0]
        diffs = [(ts - base).total_seconds() / 3600.0 for ts in stamped]
        strictly_increasing = all(diffs[i] > diffs[i - 1] for i in range(1, len(diffs)))
        if strictly_increasing:
            times = diffs
        else:
            # TMYx files concatenate months from different years, so
            # calendar timestamps jump backwards at month boundaries.
            # The records are still consecutive hourly steps of a
            # typical year; use record-index spacing (1 h per record).
            times = [float(j) for j in range(len(selected))]
    else:
        times = [float(j) for j in range(len(selected))]
    temps: list[float | None] = []
    ghi_values: list[float] = []
    dni_values: list[float | None] = []
    dhi_values: list[float | None] = []
    rh_values: list[float | None] = []
    dew_values: list[float | None] = []
    pressure_values: list[float | None] = []
    wind_values: list[float | None] = []
    for rec in selected:
        temps.append(_valid_weather_number(getattr(rec, "dry_bulb_c", None)))
        ghi = _valid_weather_number(getattr(rec, "ghi_wh_m2", 0.0))
        ghi_values.append(max(0.0, ghi) if ghi is not None else 0.0)
        dni = _valid_weather_number(getattr(rec, "dni_wh_m2", None))
        dni_values.append(max(0.0, dni) if dni is not None else None)
        dhi = _valid_weather_number(getattr(rec, "dhi_wh_m2", None))
        dhi_values.append(max(0.0, dhi) if dhi is not None else None)
        rh_values.append(
            _valid_weather_number(getattr(rec, "relative_humidity_pct", None))
        )
        dew_values.append(_valid_weather_number(getattr(rec, "dew_point_c", None)))
        pressure_values.append(
            _valid_weather_number(getattr(rec, "atmospheric_pressure_pa", None))
        )
        wind_values.append(_valid_weather_number(getattr(rec, "wind_speed_ms", None)))
    return (
        times,
        temps,
        ghi_values,
        dni_values,
        dhi_values,
        rh_values,
        dew_values,
        pressure_values,
        wind_values,
        timestamps,
    )


def _interp_series(
    times: list[float], values: list[float | None], elapsed_h: float
) -> float | None:
    """درون‌یابی خطی مقدار در زمان سپری‌شده؛ ابتدا/انتها clamp می‌شود."""
    result: float | None = None
    if times:
        if elapsed_h <= times[0]:
            result = values[0]
        elif elapsed_h >= times[-1]:
            result = values[-1]
        else:
            idx = bisect.bisect_right(times, elapsed_h) - 1
            idx = max(0, min(idx, len(times) - 2))
            t0, t1 = times[idx], times[idx + 1]
            v0, v1 = values[idx], values[idx + 1]
            if v0 is None:
                result = v1
            elif v1 is None:
                result = v0
            elif t1 <= t0:
                result = v1
            else:
                fraction = (elapsed_h - t0) / (t1 - t0)
                result = v0 + (v1 - v0) * fraction
    return result


def run_case(
    config: dict,
    ac_kind: str,
    strategy: str,
    weather_records: list | None = None,
    epw_start_index: int = 0,
    controller_type: str = "legacy",
    use_economizer: bool = False,
):
    sim = config["simulation"]
    room_cfg = config["room"]

    if isinstance(epw_start_index, bool) or int(epw_start_index) != epw_start_index:
        raise ValueError("epw_start_index must be a non-negative integer.")
    if epw_start_index < 0:
        raise ValueError("epw_start_index must be a non-negative integer.")

    step_seconds = build_step_schedule(sim["duration_hours"], sim["dt_minutes"])
    steps = len(step_seconds)
    total_hours = sum(step_seconds) / 3600.0
    (
        weather_times,
        weather_temps,
        weather_ghi,
        weather_dni,
        weather_dhi,
        weather_rh,
        weather_dew,
        weather_pressure,
        weather_wind,
        weather_timestamps,
    ) = _weather_series(weather_records, int(epw_start_index))
    has_direct_radiation = any(v is not None for v in weather_dni) or any(
        v is not None for v in weather_dhi
    )
    weather_base_ts: datetime | None = None
    if weather_timestamps and all(ts is not None for ts in weather_timestamps):
        weather_base_ts = weather_timestamps[0]

    if strategy not in ("baseline", "scheduled", "adaptive"):
        raise ValueError(f"Unknown strategy: {strategy}")

    _win_open = min(
        1.0, max(0.0, float(room_cfg.get("window_open_fraction", 0.0) or 0.0))
    )
    _curtain = min(1.0, max(0.0, float(room_cfg.get("curtain_fraction", 0.0) or 0.0)))
    _shade_coeff = float(room_cfg.get("shading_coefficient", 0.7))
    if _curtain > 0:
        _shade_coeff = _shade_coeff * (1.0 - _curtain) + 0.15 * _curtain
    room = Room(
        room_cfg["ua_w_per_k"],
        room_cfg["thermal_capacity_wh_per_k"],
        sim["initial_indoor_c"],
        use_2r2c=bool(room_cfg.get("use_2r2c", False))
        or room_cfg.get("thermal_model") == "2r2c",
        wall_capacity_wh_per_k=float(room_cfg.get("wall_capacity_wh_per_k", 3375.0)),
        wall_coupling_factor=float(room_cfg.get("wall_coupling_factor", 2.0)),
        window_area_m2=float(room_cfg.get("window_area_m2", 4.0)),
        window_orientation=str(room_cfg.get("window_orientation", "south")),
        window_shading_coeff=_shade_coeff,
        use_solar_incidence=bool(room_cfg.get("use_solar_incidence", True)),
        latitude_deg=float(room_cfg.get("latitude_deg", 33.9667)),
        longitude_deg=float(room_cfg.get("longitude_deg", 51.4801)),
        infiltration_ach=float(room_cfg.get("infiltration_ach", 0.5)) + _win_open * 3.0,
        adjacent_above_temp_c=_adjacent_boundary_temp(room_cfg.get("adjacent_above")),
        adjacent_below_temp_c=_adjacent_boundary_temp(room_cfg.get("adjacent_below")),
    )

    pm = ACPerformanceMap()

    ac_section = config.get("ac", {}) or {}
    capacity_key = (
        "cooling_capacity_w" if ac_kind == "fixed_speed" else "max_cooling_capacity_w"
    )
    input_key = "input_power_w" if ac_kind == "fixed_speed" else "max_input_power_w"
    kind_cfg_raw = (
        ac_section.get("fixed_speed" if ac_kind == "fixed_speed" else "inverter", {})
        or {}
    )
    capacity_raw = kind_cfg_raw.get(capacity_key, pm.rated_cooling_capacity_w)
    input_raw = kind_cfg_raw.get(input_key, pm.rated_input_power_w)
    if not _valid_positive_number(capacity_raw):
        raise ValueError(
            "ظرفیت سرمایشی دستگاه نامعتبر یا نامشخص است؛ "
            "برای شبیه‌سازی مقدار عددی مثبت لازم است."
        )
    power_unknown = bool(ac_section.get("power_unknown", False)) or (
        not _valid_positive_number(input_raw)
    )
    safe_input_power = (
        float(input_raw)
        if _valid_positive_number(input_raw)
        else pm.rated_input_power_w
    )

    if ac_kind == "fixed_speed":
        fs_cfg = config.get("ac", {}).get("fixed_speed", {})
        if fs_cfg:
            pm = ACPerformanceMap(
                rated_cooling_capacity_w=float(capacity_raw),
                rated_input_power_w=safe_input_power,
                min_on_time_h=float(fs_cfg.get("min_on_time_h", pm.min_on_time_h)),
                min_off_time_h=float(fs_cfg.get("min_off_time_h", pm.min_off_time_h)),
                fan_power_w=float(fs_cfg.get("fan_power_w", pm.fan_power_w)),
            )
        ac = EnhancedFixedSpeedAC(pm)
    elif ac_kind == "inverter":
        inv_cfg = config.get("ac", {}).get("inverter", {})
        if inv_cfg:
            pm = ACPerformanceMap(
                rated_cooling_capacity_w=float(capacity_raw),
                rated_input_power_w=safe_input_power,
                min_plr_inverter=float(
                    inv_cfg.get("min_fraction", pm.min_plr_inverter)
                ),
                min_on_time_h=float(inv_cfg.get("min_on_time_h", pm.min_on_time_h)),
                min_off_time_h=float(inv_cfg.get("min_off_time_h", pm.min_off_time_h)),
                fan_power_w=float(inv_cfg.get("fan_power_w", pm.fan_power_w)),
            )
        ac = EnhancedInverterAC(pm)
    else:
        raise ValueError(f"Unknown AC kind: {ac_kind}")

    tolerance = float(config["comfort"].get("comfort_tolerance_c", 1.0))

    indoor_rh_pct = 50.0

    # --- Universal Core integration (Phase 2.1) ---
    core = UniversalCore(
        room_config=RoomConfiguration(
            length_m=float(room_cfg.get("length_m", 4.0)),
            width_m=float(room_cfg.get("width_m", 3.5)),
            height_m=float(room_cfg.get("height_m", 2.7)),
            wall_material=str(room_cfg.get("wall_material", "brick")),
            wall_thickness_cm=float(room_cfg.get("wall_thickness_cm", 20.0)),
            ceiling_material=str(room_cfg.get("ceiling_material", "concrete")),
            floor_material=str(room_cfg.get("floor_material", "tile")),
            window_count=int(room_cfg.get("window_count", 1)),
            window_area_m2=float(room_cfg.get("window_area_m2", 2.0)),
            window_orientation=str(room_cfg.get("window_orientation", "south")),
            window_glass_type=str(room_cfg.get("window_glass_type", "single")),
            shading_coefficient=float(room_cfg.get("shading_coefficient", 0.7)),
            infiltration_ach=float(room_cfg.get("infiltration_ach", 0.5)),
            occupants=int(room_cfg.get("occupants", 2)),
            equipment_gain_w=float(room_cfg.get("equipment_gain_w", 150.0)),
            lighting_gain_w=float(room_cfg.get("lighting_gain_w", 100.0)),
            doors_open=bool(room_cfg.get("doors_open", False)),
            ventilation_on=bool(room_cfg.get("ventilation_on", False)),
        )
    )

    # Initialize advanced controllers
    pid_cfg = config.get("pid", {}) or {}
    pid_controller = (
        PIDController(
            kp=float(pid_cfg.get("kp", 20.0)),
            ki=float(pid_cfg.get("ki", 5.0)),
            kd=float(pid_cfg.get("kd", 1.0)),
            derivative_on_measurement=bool(
                pid_cfg.get("derivative_on_measurement", False)
            ),
            derivative_filter_tau_hours=float(
                pid_cfg.get("derivative_filter_tau_hours", 0.0)
            ),
        )
        if controller_type == "pid"
        else None
    )
    mpc_controller = None
    if controller_type == "mpc":
        ac_cfg = config.get("ac", {})
        if ac_kind == "inverter":
            mpc_capacity = float(
                ac_cfg.get("inverter", {}).get("max_cooling_capacity_w", 5200.0)
            )
            mpc_input = float(
                ac_cfg.get("inverter", {}).get("max_input_power_w", 1700.0)
            )
        else:
            mpc_capacity = float(
                ac_cfg.get("fixed_speed", {}).get("cooling_capacity_w", 7034.0)
            )
            mpc_input = float(
                ac_cfg.get("fixed_speed", {}).get("input_power_w", 1600.0)
            )
        mpc_cop = mpc_capacity / mpc_input if mpc_input > 0 else 3.0
        mpc_cfg = config.get("mpc", {})
        mpc_controller = MPCController(
            ua_w_per_k=float(room_cfg.get("ua_w_per_k", 180.0)),
            thermal_capacity_wh_per_k=float(
                room_cfg.get("thermal_capacity_wh_per_k", 4500.0)
            ),
            horizon_hours=float(mpc_cfg.get("horizon_hours", 2.0)),
            energy_weight=float(mpc_cfg.get("energy_weight", 1.0)),
            comfort_weight=float(mpc_cfg.get("comfort_weight", 10.0)),
            setpoint_c=float(
                config.get("comfort", {}).get("occupied_setpoint_c", 25.0)
            ),
            comfort_band_c=tolerance,
            max_cooling_capacity_w=mpc_capacity,
            cop=mpc_cop,
            optimizer=str(mpc_cfg.get("optimizer", "grid")),
            min_on_steps=int(mpc_cfg.get("min_on_steps", 0)),
            min_off_steps=int(mpc_cfg.get("min_off_steps", 0)),
            max_delta_pct_per_step=float(mpc_cfg.get("max_delta_pct_per_step", 100.0)),
            min_on_output_pct=float(mpc_cfg.get("min_on_output_pct", 25.0)),
            energy_price_irr_per_kwh=(
                float(mpc_cfg["energy_price_irr_per_kwh"])
                if mpc_cfg.get("energy_price_irr_per_kwh") is not None
                else None
            ),
        )
    adaptive_controller = (
        AdaptiveSetpointController() if strategy == "adaptive" else None
    )
    economizer = EconomizerController() if use_economizer else None

    rows = []
    energy_kwh = 0.0
    fan_energy_kwh = 0.0
    max_power_w = 0.0
    eco_energy_kwh = 0.0
    overtemp_degree_hours = 0.0
    undertemp_degree_hours = 0.0

    compressor_starts = 0
    compressor_stops = 0
    condenser_delta_sum = 0.0
    _elec_cfg = (config.get("lab", {}) or {}).get("electrical", {}) or {}
    _supply_v = float(_elec_cfg.get("supply_voltage_v", 220.0) or 220.0)
    _power_factor = float(_elec_cfg.get("power_factor", 0.85) or 0.85)
    compressor_runtime_hours = 0.0
    compressor_was_on = False

    indoor_temperature_sum = 0.0
    indoor_min = float("inf")
    indoor_max = float("-inf")

    occ_start = float(sim.get("occupied_start_hour", 8.0))
    occ_end = float(sim.get("occupied_end_hour", 23.0))
    if not (0.0 <= occ_start <= 24.0 and 0.0 <= occ_end <= 24.0):
        raise ValueError("occupied_start_hour/occupied_end_hour must be within 0-24.")

    elapsed_seconds = 0
    for step_s in step_seconds:
        dt_h = step_s / 3600.0
        hour = elapsed_seconds / 3600.0
        elapsed_seconds += step_s
        hour_of_day = hour % 24.0
        if occ_start <= occ_end:
            occupied = occ_start <= hour_of_day < occ_end
        else:
            occupied = hour_of_day >= occ_start or hour_of_day < occ_end

        # --- Weather / solar ---
        outdoor = _interp_series(weather_times, weather_temps, hour)
        weather_source = "record" if outdoor is not None else "synthetic"
        step_weather: WeatherConditions | None = None
        ghi_value: float | None = None
        dni_value: float | None = None
        dhi_value: float | None = None
        if outdoor is not None:
            ghi = (
                _interp_series(weather_times, [float(v) for v in weather_ghi], hour)
                or 0.0
            )
            ghi_value = ghi
            if has_direct_radiation:
                dni_value = (
                    _interp_series(
                        weather_times,
                        [float(v) if v is not None else 0.0 for v in weather_dni],
                        hour,
                    )
                    or 0.0
                )
                dhi_value = (
                    _interp_series(
                        weather_times,
                        [float(v) if v is not None else 0.0 for v in weather_dhi],
                        hour,
                    )
                    or 0.0
                )
                rh_value = _interp_series(weather_times, weather_rh, hour)
                dew_value = _interp_series(weather_times, weather_dew, hour)
                pressure_value = _interp_series(weather_times, weather_pressure, hour)
                wind_value = _interp_series(weather_times, weather_wind, hour)
                step_ts = (
                    (weather_base_ts + timedelta(hours=hour)).isoformat()
                    if weather_base_ts is not None
                    else "compat"
                )
                step_weather = WeatherConditions(
                    outdoor_dry_bulb_c=outdoor,
                    outdoor_wet_bulb_c=outdoor - 5.0,
                    outdoor_relative_humidity_pct=(
                        rh_value if rh_value is not None else 50.0
                    ),
                    outdoor_dew_point_c=(
                        dew_value if dew_value is not None else outdoor - 10.0
                    ),
                    atmospheric_pressure_pa=(
                        pressure_value
                        if pressure_value is not None and pressure_value > 0
                        else 101325.0
                    ),
                    dni_wh_m2=dni_value,
                    dhi_wh_m2=dhi_value,
                    ghi_wh_m2=ghi,
                    wind_speed_ms=wind_value if wind_value is not None else 1.0,
                    wind_direction_deg=180.0,
                    timestamp=step_ts,
                )
                solar = max(0.0, ghi) * (room_cfg["solar_gain_w_peak"] / 1000.0)
            else:
                solar_scale = room_cfg["solar_gain_w_peak"] / 1000.0
                solar = max(0.0, ghi) * solar_scale
        else:
            outdoor = synthetic_outdoor_temperature(
                hour,
                config["weather"]["mean_outdoor_c"],
                config["weather"]["daily_amplitude_c"],
            )
            solar = room_cfg["solar_gain_w_peak"] * max(
                0.0,
                math.sin(math.pi * ((hour - 6) % 24) / 12),
            )

        # --- Setpoint determination ---
        if strategy == "adaptive" and adaptive_controller is not None:
            setpoint = adaptive_controller.compute(outdoor, occupied)
        elif strategy == "baseline":
            setpoint = baseline_setpoint(hour, occupied, config)
        elif strategy == "scheduled":
            setpoint = scheduled_setpoint(hour, occupied, config)
        else:
            setpoint = baseline_setpoint(hour, occupied, config)

        internal = (
            room_cfg["internal_gain_w_occupied"]
            if occupied
            else room_cfg["internal_gain_w_unoccupied"]
        )

        # --- Economizer (free cooling) ---
        eco_fraction = 0.0
        eco_cooling_w = 0.0
        if economizer is not None:
            eco_fraction = economizer.compute(room.indoor_c, outdoor, indoor_rh_pct)
            if eco_fraction > 0.0:
                eco_cooling_w = eco_fraction * pm.rated_cooling_capacity_w

        # --- V2: condenser microclimate + AC mode (defaults are neutral) ---
        _ou_cfg = config.get("outdoor_unit", {}) or {}
        _clearance_raw = _ou_cfg.get("clearance_factor", 1.0)
        _clearance = 1.0 if _clearance_raw is None else float(_clearance_raw)
        _irradiance = ghi_value if ghi_value is not None else solar
        condenser_delta = condenser_inlet_delta_c(
            str(_ou_cfg.get("exposure", "neutral")),
            bool(_ou_cfg.get("canopy", False)),
            _clearance,
            max(0.0, float(_irradiance or 0.0)),
            float(_ou_cfg.get("pipe_length_m", 3.0) or 3.0),
        )
        condenser_outdoor = outdoor + condenser_delta
        condenser_delta_sum += condenser_delta * dt_h
        ac_mode = str(ac_section.get("mode", "cool"))
        fan_factor = _FAN_SPEED_FACTORS.get(
            str(ac_section.get("fan_speed", "auto")), 1.0
        )

        # --- Controller-based cooling output ---
        cooling_output_pct = 0.0
        controller_fallback = False
        if controller_type == "pid" and pid_controller is not None:
            cooling_output_pct = pid_controller.compute(room.indoor_c, dt_h, setpoint)
        elif controller_type == "mpc" and mpc_controller is not None:
            mpc_controller.setpoint_c = setpoint
            try:
                cooling_output_pct = mpc_controller.compute(
                    room.indoor_c, condenser_outdoor, dt_h
                )
            except Exception:  # noqa: BLE001 — safe fallback to thermostat control
                controller_fallback = True

        # --- AC delivery ---
        forced_fraction = None
        if controller_type in ("pid", "mpc") and not controller_fallback:
            forced_fraction = cooling_output_pct / 100.0
        if ac_mode == "fan":
            forced_fraction = 0.0

        point = ac.deliver(
            room.indoor_c,
            indoor_rh_pct,
            setpoint,
            config["comfort"]["deadband_c"],
            condenser_outdoor,
            dt_h,
            forced_fraction=forced_fraction,
        )

        cooling_w = point.total_capacity_w
        power_w = point.input_power_w
        fan_power_w = point.fan_power_w * fan_factor
        compressor_is_on = point.compressor_on
        if ac_mode == "fan":
            cooling_w = 0.0
            compressor_is_on = False
            fan_power_w = pm.fan_power_w * fan_factor
            power_w = fan_power_w
        elif ac_mode == "dry":
            cooling_w = cooling_w * 0.75

        # Total cooling applied to room = mechanical + free (economizer)
        total_cooling_w = cooling_w + eco_cooling_w

        # Simple RH tracking: cooling dehumidifies, off lets RH rise
        if compressor_is_on:
            _rh_drop = 4.0 if ac_mode == "dry" else 2.0
            indoor_rh_pct = max(20.0, indoor_rh_pct - _rh_drop * dt_h)
        else:
            indoor_rh_pct = min(90.0, indoor_rh_pct + 1.0 * dt_h)

        if compressor_is_on and not compressor_was_on:
            compressor_starts += 1
        elif compressor_was_on and not compressor_is_on:
            compressor_stops += 1

        if compressor_is_on:
            compressor_runtime_hours += dt_h

        compressor_was_on = compressor_is_on

        if step_weather is not None:
            room.step_with_weather(step_weather, internal, total_cooling_w, dt_h)
        else:
            room.step(outdoor, internal, solar, total_cooling_w, dt_h)
        solar_gain_w = room.last_solar_gain_w

        indoor = room.indoor_c
        energy_kwh += power_w * dt_h / 1000.0
        fan_energy_kwh += fan_power_w * dt_h / 1000.0
        max_power_w = max(max_power_w, power_w)
        eco_energy_kwh += eco_cooling_w * dt_h / 1000.0

        # --- Universal Core: environment, comfort, energy, safety ---
        timestamp = datetime.now(UTC).isoformat()
        core.update_environment(
            indoor_temp_c=indoor,
            indoor_rh_pct=indoor_rh_pct,
            outdoor_temp_c=outdoor,
            outdoor_rh_pct=50.0,
            solar_ghi_wh_m2=ghi_value if ghi_value is not None else solar,
            timestamp=timestamp,
        )
        comfort: ComfortResult = core.compute_comfort()
        ac_status = AcStatus(
            power_on=compressor_is_on,
            mode=AcMode.COOL if compressor_is_on else AcMode.OFF,
            setpoint_c=setpoint,
            indoor_temp_c=indoor,
        )
        fault_flags = core.update_safety(ac_status=ac_status)
        core.record_energy(
            timestamp=timestamp,
            ac_power_w=power_w,
            ac_mode=ac_status.mode,
            dt_hours=dt_h,
        )

        indoor_temperature_sum += indoor * dt_h
        indoor_min = min(indoor_min, indoor)
        indoor_max = max(indoor_max, indoor)

        if occupied:
            overtemp_degree_hours += max(0.0, indoor - (setpoint + tolerance)) * dt_h

            undertemp_degree_hours += max(0.0, (setpoint - tolerance) - indoor) * dt_h

        rows.append(
            {
                "time_h": round(hour, 4),
                "dt_h": round(dt_h, 10),
                "weather_source": weather_source,
                "outdoor_c": outdoor,
                "ghi_wh_m2": ghi_value,
                "dni_wh_m2": dni_value,
                "dhi_wh_m2": dhi_value,
                "solar_gain_w": round(solar_gain_w, 4),
                "indoor_c": indoor,
                "setpoint_c": setpoint,
                "occupied": int(occupied),
                "cooling_w": cooling_w,
                "eco_cooling_w": eco_cooling_w,
                "power_w": None if power_unknown else power_w,
                "fan_power_w": None if power_unknown else fan_power_w,
                "current_a": None
                if power_unknown
                else current_from_power(power_w, _supply_v, _power_factor),
                "condenser_inlet_c": condenser_outdoor,
                "condenser_delta_c": condenser_delta,
                "compressor_on": int(compressor_is_on),
                "energy_kwh_cumulative": energy_kwh,
                "comfort_status": comfort.status.value,
                "pmv": comfort.pmv,
                "ppd": comfort.ppd,
                "safe_mode": core.safety.safe_mode,
                "fault_flags": ";".join(fault_flags),
            }
        )

    mean_indoor = (
        indoor_temperature_sum / total_hours if total_hours > 0 else float("nan")
    )

    if power_unknown:
        electrical_summary: dict = {"evidence_level": "UNKNOWN"}
    else:
        _powers = [float(r["power_w"]) for r in rows if r["power_w"] is not None]
        _dts = [float(r["dt_h"]) for r in rows if r["power_w"] is not None]
        _cable_len = float(_elec_cfg.get("cable_length_m", 0.0) or 0.0)
        _cable_mm2 = float(_elec_cfg.get("cable_cross_section_mm2", 2.5) or 2.5)
        electrical_summary = load_summary(
            _powers,
            _dts,
            voltage_v=_supply_v,
            power_factor=_power_factor,
            cable_length_m=_cable_len if _cable_len > 0 else None,
            cable_cross_section_mm2=_cable_mm2 if _cable_len > 0 else None,
        )
        electrical_summary["supply_voltage_v"] = _supply_v
        electrical_summary["power_factor"] = _power_factor
        electrical_summary["evidence_level"] = "SIMULATED"

    summary = {
        "ac_kind": ac_kind,
        "strategy": strategy,
        "controller": controller_type,
        "economizer": use_economizer,
        "energy_kwh": None if power_unknown else energy_kwh,
        "fan_energy_kwh": None if power_unknown else fan_energy_kwh,
        "max_power_w": None if power_unknown else max_power_w,
        "mean_power_w": None
        if power_unknown
        else (energy_kwh * 1000.0 / total_hours)
        if total_hours > 0
        else 0.0,
        "power_evidence_level": "UNKNOWN" if power_unknown else "SIMULATED",
        "eco_energy_kwh": eco_energy_kwh,
        "occupied_overtemp_degree_hours": overtemp_degree_hours,
        "occupied_undertemp_degree_hours": undertemp_degree_hours,
        "occupied_total_comfort_degree_hours": (
            overtemp_degree_hours + undertemp_degree_hours
        ),
        "mean_indoor_c": mean_indoor,
        "min_indoor_c": indoor_min if steps else None,
        "max_indoor_c": indoor_max if steps else None,
        "final_indoor_c": room.indoor_c,
        "compressor_starts": compressor_starts,
        "compressor_stops": compressor_stops,
        "compressor_runtime_hours": compressor_runtime_hours,
        "core_summary": core.get_summary(),
        "electrical": electrical_summary,
        "ac_mode": str(ac_section.get("mode", "cool")),
        "mean_condenser_delta_c": (condenser_delta_sum / total_hours)
        if total_hours > 0
        else 0.0,
    }

    return rows, summary


def compare_summaries(
    baseline: dict, optimized: dict, tariff_per_kwh: float | None = None
) -> dict:
    """مقایسه عددی عملکرد پایه و بهینه‌سازی‌شده تحت شرایط یکسان.

    همه مقادیر خروجی شبیه‌سازی (SIMULATED) هستند؛ صرفه‌جویی اندازه‌گیری‌شده
    واقعی نیازمند داده اندازه‌گیری میدانی است.
    """
    base_energy = _valid_nonnegative_energy(baseline.get("energy_kwh"))
    opt_energy = _valid_nonnegative_energy(optimized.get("energy_kwh"))
    energy_known = base_energy is not None and opt_energy is not None
    savings_kwh: float | None = None
    savings_pct: float | None = None
    costs: tuple[float, float, float, float] | None = None
    if base_energy is not None and opt_energy is not None:
        savings_kwh = base_energy - opt_energy
        if base_energy > 0:
            savings_pct = savings_kwh / base_energy * 100.0
        if tariff_per_kwh is not None:
            tariff = float(tariff_per_kwh)
            costs = (
                tariff,
                base_energy * tariff,
                opt_energy * tariff,
                savings_kwh * tariff,
            )

    result = {
        "evidence_level": "SIMULATED" if energy_known else "UNKNOWN",
        "baseline_energy_kwh": base_energy,
        "optimized_energy_kwh": opt_energy,
        "savings_kwh": savings_kwh,
        "savings_pct": savings_pct,
        "baseline_peak_power_w": _valid_nonnegative_energy(baseline.get("max_power_w")),
        "optimized_peak_power_w": _valid_nonnegative_energy(
            optimized.get("max_power_w")
        ),
        "baseline_mean_power_w": _valid_nonnegative_energy(
            baseline.get("mean_power_w")
        ),
        "optimized_mean_power_w": _valid_nonnegative_energy(
            optimized.get("mean_power_w")
        ),
        "baseline_runtime_hours": float(baseline.get("compressor_runtime_hours", 0.0)),
        "optimized_runtime_hours": float(
            optimized.get("compressor_runtime_hours", 0.0)
        ),
        "baseline_comfort_degree_hours": float(
            baseline.get("occupied_total_comfort_degree_hours", 0.0)
        ),
        "optimized_comfort_degree_hours": float(
            optimized.get("occupied_total_comfort_degree_hours", 0.0)
        ),
        "baseline_starts": int(baseline.get("compressor_starts", 0)),
        "optimized_starts": int(optimized.get("compressor_starts", 0)),
    }
    if costs is not None:
        tariff_value, baseline_cost, optimized_cost, cost_savings = costs
        result["tariff_per_kwh"] = tariff_value
        result["baseline_cost"] = baseline_cost
        result["optimized_cost"] = optimized_cost
        result["cost_savings"] = cost_savings
    return result


def run_all(
    config_path="config.json",
    output_dir="results",
    use_epw=False,
    epw_start_index=0,
    controller_type="legacy",
    use_economizer=False,
    weather_records=None,
    config_data=None,
    weather_profile="kashan",
):
    if config_data is not None:
        config = config_data
    else:
        config = json.loads(Path(config_path).read_text(encoding="utf-8-sig"))

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    if weather_records is None and use_epw:
        sim_cfg = config.get("simulation", {}) or {}
        lab_cfg = config.get("lab", {}) or {}
        resolved_profile = (
            weather_profile
            if weather_profile != "kashan"
            else (
                lab_cfg.get("weather_profile")
                or sim_cfg.get("weather_profile")
                or "kashan"
            )
        )
        parser = load_weather_by_profile(resolved_profile)
        weather_records = parser.records

    all_rows = []
    summaries = []

    for ac_kind in ("fixed_speed", "inverter"):
        for strategy in ("baseline", "scheduled"):
            rows, summary = run_case(
                config,
                ac_kind,
                strategy,
                weather_records=weather_records,
                epw_start_index=epw_start_index,
                controller_type=controller_type,
                use_economizer=use_economizer,
            )
            summaries.append(summary)

            for row in rows:
                all_rows.append(
                    {
                        "ac_kind": ac_kind,
                        "strategy": strategy,
                        **row,
                    }
                )

    csv_path = out / "simulation_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(all_rows[0].keys()) if all_rows else [],
        )
        if all_rows:
            writer.writeheader()
            writer.writerows(all_rows)

    (out / "summary.json").write_text(
        json.dumps(summaries, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    _plot(all_rows, out)
    return summaries


def _plot(rows, out):
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return

    for ac in ("fixed_speed", "inverter"):
        for strategy in ("baseline", "scheduled"):
            subset = [
                row
                for row in rows
                if row["ac_kind"] == ac and row["strategy"] == strategy
            ]

            if not subset:
                continue

            label = f"{ac} / {strategy}"

            fig, ax = plt.subplots(figsize=(11, 5))
            ax.plot(
                [row["time_h"] for row in subset],
                [row["indoor_c"] for row in subset],
                label=label,
            )
            ax.set(
                xlabel="Time (h)",
                ylabel="Indoor temperature (C)",
                title=f"Illustrative indoor temperature: {label}",
            )
            ax.grid(True)
            ax.legend()
            fig.tight_layout()
            fig.savefig(
                out / f"temperature_{ac}_{strategy}.png",
                dpi=150,
            )
            plt.close(fig)

            fig, ax = plt.subplots(figsize=(11, 5))
            ax.step(
                [row["time_h"] for row in subset],
                [row["power_w"] for row in subset],
                where="post",
                label=label,
            )
            ax.set(
                xlabel="Time (h)",
                ylabel="Modeled input power (W)",
                title=f"Illustrative input power: {label}",
            )
            ax.grid(True)
            ax.legend()
            fig.tight_layout()
            fig.savefig(
                out / f"power_{ac}_{strategy}.png",
                dpi=150,
            )
            plt.close(fig)
