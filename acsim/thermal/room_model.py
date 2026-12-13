"""
مدل حرارتی پیشرفته اتاق — enhanced thermal model

امکانات:
- مدل ۱R1C پیشرفته با ردیابی دما و رطوبت
- استفاده از داده‌های آب‌هوایی واقعی EPW
- مدل بار نهان (latent load) با PsychroLib
- مدل نفوذ هوا (infiltration) جداگانه از UA
- بار خورشیدی بر اساس DNI/DHI/GHI واقعی
- برچسب‌گذاری صریح پارامترهای فرضی (ASSUMED)
- سازگاری با واسط قبلی Room.step()
"""

import math
from dataclasses import dataclass
from datetime import datetime

from acsim.solar import solar_position

try:
    import psychrolib as psy

    PSYCHROLIB_AVAILABLE = True
    psy.SetUnitSystem(psy.SI)
except ImportError:
    PSYCHROLIB_AVAILABLE = False


@dataclass
class RoomParameters:
    """پارامترهای حرارتی اتاق — تمام مقادیر که از محاسبه real-world استخراج نشده‌اند،
    با برچسب ASSUMED مشخص شده‌اند."""

    # ضریب انتقال حرارت کلی فضا-به-بیرون (W/K)
    # ASSUMED: استخراج نشده از ابعاد و مصالحات دیوار/سقف/پنجره
    ua_w_per_k: float = 180.0

    # ظرفیت حرارتی مؤثر اتاق (Wh/K)
    # ASSUMED: شامل دیوار، سقف، فرش، سازه، و arise منقول
    thermal_capacity_wh_per_k: float = 4500.0

    # Optional 2R2C model (Phase 4): air node + wall-mass node behind the
    # same step() interface. Default off keeps the historical 1R1C path.
    # ASSUMED split of thermal_capacity_wh_per_k between air and wall;
    # steady-state equivalence holds when below capacities sum to the total.
    use_2r2c: bool = False
    # ASSUMED wall-mass capacity when use_2r2c (Wh/K); air node gets the rest
    wall_capacity_wh_per_k: float = 3375.0
    # ASSUMED coupling multiplier: air<->wall and wall<->outdoor conductances
    # are each this factor times ua_w_per_k. Their series combination is
    # (factor/2) * ua_w_per_k, so the default factor 2.0 gives exact
    # steady-state equivalence with the 1R1C model (1R1C == 2R2C).
    wall_coupling_factor: float = 2.0

    # Solar incidence-angle projection (Master Directive Phase 3). The
    # legacy orientation-factor approximation remains available via
    # use_solar_incidence=False. Beam component is
    # DNI * max(0, cos(incidence)) on the window plane using NOAA solar
    # position at (latitude_deg, longitude_deg) ASSUMED Kashan defaults;
    # diffuse keeps the isotropic view-factor term.
    # Default flipped ON after the EnergyPlus gate: cross-check MAE
    # 5.605 C -> 2.338 C on the July Kashan week (2026-12-12).
    use_solar_incidence: bool = True
    latitude_deg: float = 33.9667
    longitude_deg: float = 51.4801

    # حجم اتاق (m^3) — برای محاسبه نفوذ هوا
    # ASSUMED: باید با ابعاد واقعی اتاق تست شود
    volume_m3: float = 45.0

    # مساحت پنجره (m^2)
    # ASSUMED
    window_area_m2: float = 4.0

    # جهت پنجره (grade، south، north، east، west)
    window_orientation: str = "south"

    # ضریب سایب پنجره (shading coefficient)
    # ASSUMED: ۰.۷ یعنی ۷۰٪ تابش از طریق شیشه عبور می‌کند
    window_shading_coeff: float = 0.7

    # نرخ نفوذ هوا (air changes per hour)
    # ASSUMED: برای ساختمان بدون عایق‌بندی خاص
    infiltration_ach: float = 0.5

    # بار داخلی افراد (W per person)
    # ASSUMED: مقدار فرضی
    internal_gain_per_person_w: float = 100.0

    # تعداد اشغال در Stunden occupied
    # ASSUMED
    occupants_occupied: int = 3
    occupants_unoccupied: int = 0

    # بار تجهیزات (W)
    # ASSUMED
    equipment_gain_w_occupied: float = 250.0
    equipment_gain_w_unoccupied: float = 50.0

    # دمای مرزی فضای مجاور بالا/پایین (V2، طبقه ساختمان). None یعنی
    # همان دمای بیرون (رفتار تاریخی، پیش‌فرض خنثی)؛ عدد یعنی دمای ثابت
    # فضای مجاور/زمین ASSUMED. فقط در مسیر 1R1C اعمال می‌شود.
    adjacent_above_temp_c: float | None = None
    adjacent_below_temp_c: float | None = None
    # ASSUMED: سهم هرکدام از سقف و کف از UA کل (سهم دیوارها = باقیمانده)
    floor_ceiling_ua_fraction: float = 0.15


@dataclass
class RoomState:
    """وضعیت فعلی اتاق"""

    indoor_dry_bulb_c: float
    indoor_relative_humidity_pct: float
    indoor_dew_point_c: float
    indoor_enthalpy_kj_kg: float


@dataclass
class WeatherConditions:
    """شرایط آب‌هوایی برای یک گام زمانی"""

    outdoor_dry_bulb_c: float
    outdoor_wet_bulb_c: float
    outdoor_relative_humidity_pct: float
    outdoor_dew_point_c: float
    atmospheric_pressure_pa: float
    dni_wh_m2: float
    dhi_wh_m2: float
    ghi_wh_m2: float
    wind_speed_ms: float
    wind_direction_deg: float
    timestamp: str


@dataclass
class ThermalStepResult:
    """نتیجه یک گام شبیه‌سازی حرارتی"""

    indoor_dry_bulb_c: float
    indoor_relative_humidity_pct: float
    indoor_dew_point_c: float
    indoor_enthalpy_kj_kg: float
    sensible_load_w: float
    latent_load_w: float
    solar_gain_w: float
    infiltration_load_w: float
    internal_gain_w: float
    cooling_sensible_w: float
    cooling_latent_w: float
    net_heat_w: float
    comfort_status: str  # "comfort", "overheat", "undercool"


class EnhancedRoom:
    """
    مدل حرارتی پیشرفته اتاق با ردیابی دما و رطوبت.

    استفاده از مدل ۱R1C پیشرفته با جداسازی بار محسوس (sensible) و بار نهان (latent).
    """

    def __init__(
        self,
        params: RoomParameters,
        initial_indoor_c: float = 29.0,
        initial_indoor_rh_pct: float = 50.0,
        atmospheric_pressure_pa: float = 101325.0,
    ):
        self.params = params
        self.pressure_pa = atmospheric_pressure_pa
        if params.use_2r2c:
            if (
                not 0.0
                < params.wall_capacity_wh_per_k
                < params.thermal_capacity_wh_per_k
            ):
                raise ValueError(
                    "wall_capacity_wh_per_k must be between 0 and "
                    "thermal_capacity_wh_per_k for the 2R2C model."
                )
            if params.wall_coupling_factor <= 1.0:
                raise ValueError(
                    "wall_coupling_factor must be > 1 so each 2R2C conductance "
                    "exceeds the series UA."
                )
        self.wall_temperature_c: float = initial_indoor_c
        self.state = RoomState(
            indoor_dry_bulb_c=initial_indoor_c,
            indoor_relative_humidity_pct=initial_indoor_rh_pct,
            indoor_dew_point_c=0.0,
            indoor_enthalpy_kj_kg=0.0,
        )
        self._update_derived_state()

    @property
    def _air_capacity_wh_per_k(self) -> float:
        if self.params.use_2r2c:
            return (
                self.params.thermal_capacity_wh_per_k
                - self.params.wall_capacity_wh_per_k
            )
        return self.params.thermal_capacity_wh_per_k

    @property
    def _ua_air_wall_w_per_k(self) -> float:
        return self.params.wall_coupling_factor * self.params.ua_w_per_k

    @property
    def _ua_wall_outdoor_w_per_k(self) -> float:
        return self.params.wall_coupling_factor * self.params.ua_w_per_k

    def _update_derived_state(self) -> None:
        """به‌روزرسانی نقطه شبنم و انثالپی از دما و رطوبت"""
        if PSYCHROLIB_AVAILABLE:
            try:
                t = self.state.indoor_dry_bulb_c
                rh = self.state.indoor_relative_humidity_pct / 100.0
                w = psy.GetHumRatioFromRelHum(t, rh, self.pressure_pa)
                self.state.indoor_dew_point_c = psy.GetTDewPointFromHumRatio(
                    t, w, self.pressure_pa
                )
                self.state.indoor_enthalpy_kj_kg = psy.GetMoistAirEnthalpy(t, w)
            except Exception:  # noqa: BLE001 — intentional psychrolib fallback
                # اگر psychrolib خطا داد، مقادیر پیش‌فرض
                self.state.indoor_dew_point_c = self.state.indoor_dry_bulb_c - 10.0
                self.state.indoor_enthalpy_kj_kg = (
                    1.006 * self.state.indoor_dry_bulb_c
                    + self.state.indoor_relative_humidity_pct
                    / 100.0
                    * (2501 + 1.86 * self.state.indoor_dry_bulb_c)
                    * 0.001
                )
        else:
            # تقریب ساده بدون psychrolib
            self.state.indoor_dew_point_c = self.state.indoor_dry_bulb_c - 10.0
            self.state.indoor_enthalpy_kj_kg = (
                1.006 * self.state.indoor_dry_bulb_c
                + self.state.indoor_relative_humidity_pct
                / 100.0
                * (2501 + 1.86 * self.state.indoor_dry_bulb_c)
                * 0.001
            )

    def _compute_solar_gain(self, weather: WeatherConditions, hour: float) -> float:
        """
        محاسبه بار خورشیدی وارد اتاق از طریق پنجره.

        استفاده از GHIreal + جزء مستقیم بر اساس جهت پنجره.
        """
        # Teil مستقیم بر اساس جهت پنجره (تقریبی)
        orientation_factor = {
            "south": 1.0,
            "south_east": 0.8,
            "south_west": 0.8,
            "east": 0.6,
            "west": 0.6,
            "north": 0.3,
            "north_east": 0.4,
            "north_west": 0.4,
            "flat": 0.5,
        }.get(self.params.window_orientation, 0.5)

        # جزء مستقیم تابش (DNI) و جزء scattered (DHI)
        if self.params.use_solar_incidence:
            direct_component = self._beam_on_window_plane(weather)
            if self.params.window_orientation == "flat":
                diffuse_component = weather.dhi_wh_m2
            else:
                diffuse_component = weather.dhi_wh_m2 * 0.5
        else:
            direct_component = weather.dni_wh_m2 * orientation_factor * 0.8
            diffuse_component = weather.dhi_wh_m2 * 0.5

        solar_incident_w_m2 = direct_component + diffuse_component

        # جذب از طریق شیشه
        solar_gain_w = (
            solar_incident_w_m2
            * self.params.window_area_m2
            * self.params.window_shading_coeff
        )

        return max(0.0, solar_gain_w)

    def _beam_on_window_plane(self, weather: WeatherConditions) -> float:
        """Beam irradiance on the window plane [W/m2] via solar incidence.

        Falls back to the legacy orientation-factor estimate when the
        weather timestamp cannot be parsed (synthetic unit tests).
        """
        try:
            when = datetime.fromisoformat(weather.timestamp)
        except (TypeError, ValueError):
            factor = 0.8
            return weather.dni_wh_m2 * factor
        position = solar_position(
            when, self.params.latitude_deg, self.params.longitude_deg
        )
        if position.elevation_deg <= 0.0:
            return 0.0
        elevation_rad = math.radians(position.elevation_deg)
        if self.params.window_orientation == "flat":
            return weather.dni_wh_m2 * math.sin(elevation_rad)
        surface_azimuth_deg = {
            "south": 180.0,
            "south_east": 135.0,
            "east": 90.0,
            "south_west": 225.0,
            "west": 270.0,
            "north": 0.0,
            "north_east": 45.0,
            "north_west": 315.0,
        }.get(self.params.window_orientation, 180.0)
        cos_incidence = math.cos(elevation_rad) * math.cos(
            math.radians(position.azimuth_deg - surface_azimuth_deg)
        )
        return weather.dni_wh_m2 * max(0.0, cos_incidence)

    def _compute_infiltration_load(
        self, weather: WeatherConditions, dt_hours: float
    ) -> float:
        """
        محاسبه بار نفوذ هوا (infiltration) جداگانه ازUA.

        فرمول: Q = ach * volume * rho * cp * (Tout - Tin) / 3600 * dt
        """
        if PSYCHROLIB_AVAILABLE:
            try:
                rho = psy.GetMoistAirDensity(
                    weather.outdoor_dry_bulb_c,
                    psy.GetHumRatioFromRelHum(
                        weather.outdoor_dry_bulb_c,
                        weather.outdoor_relative_humidity_pct / 100.0,
                        self.pressure_pa,
                    ),
                    self.pressure_pa,
                )
            except Exception:  # noqa: BLE001 — intentional psychrolib fallback
                rho = 1.2  # kg/m^3 approximation
        else:
            rho = 1.2

        cp = 1.006  # kJ/kg.K for dry air
        ach = self.params.infiltration_ach  # air changes per hour

        # تراز هوا که در ساعت dfenter می‌شود
        air_volume_per_hour = ach * self.params.volume_m3  # m^3/h
        mass_flow_kg_h = air_volume_per_hour * rho  # kg/h

        # بار حرارتی نفوذ
        infiltration_load_w = (
            mass_flow_kg_h
            * cp
            * (weather.outdoor_dry_bulb_c - self.state.indoor_dry_bulb_c)
            / 3600.0  # convert to W
        )

        return infiltration_load_w

    def _compute_internal_gain(self, occupied: bool) -> float:
        """بار داخلی (افراد + تجهیزات)"""
        n_people = (
            self.params.occupants_occupied
            if occupied
            else self.params.occupants_unoccupied
        )
        people_gain = n_people * self.params.internal_gain_per_person_w
        equipment_gain = (
            self.params.equipment_gain_w_occupied
            if occupied
            else self.params.equipment_gain_w_unoccupied
        )
        return people_gain + equipment_gain

    def step(
        self,
        weather: WeatherConditions,
        cooling_w: float,
        dt_hours: float,
        occupied: bool = False,
        latent_cooling_fraction: float = 0.3,
        internal_gain_override_w: float | None = None,
    ) -> ThermalStepResult:
        """
        پیشرفت یک گام زمانی مدل حرارتی.

        Args:
            weather: شرایط آب‌هوایی خارجی
            cooling_w: ظرفیت سرمایشی محسوس کولر (W) — مثبت حذف حرارت می‌کند
            dt_hours: طول گام زمانی (ساعت)
            occupied: آیا اتاق اشغال شده است؟
            latent_cooling_fraction: سهم بار نهان که توسط کولر حذف می‌شود (۰.۰-۱.۰)

        Returns:
            ThermalStepResult با تمام متغیرهای حالت و بار
        """
        if self.params.thermal_capacity_wh_per_k <= 0 or dt_hours <= 0:
            raise ValueError("Thermal capacity and time step must be positive.")

        # ۱. بار هدایتی از دیوار/سقف (conduction through envelope)
        # 1R1C: direct UA flux. 2R2C: heat flux from the wall-mass node
        # into the air node; the wall node itself is updated below.
        if self.params.use_2r2c:
            envelope_load_w = self._ua_air_wall_w_per_k * (
                self.wall_temperature_c - self.state.indoor_dry_bulb_c
            )
        else:
            _t_out = weather.outdoor_dry_bulb_c
            _t_above = (
                self.params.adjacent_above_temp_c
                if self.params.adjacent_above_temp_c is not None
                else _t_out
            )
            _t_below = (
                self.params.adjacent_below_temp_c
                if self.params.adjacent_below_temp_c is not None
                else _t_out
            )
            _f = self.params.floor_ceiling_ua_fraction
            _tin = self.state.indoor_dry_bulb_c
            envelope_load_w = self.params.ua_w_per_k * (
                (1.0 - 2.0 * _f) * (_t_out - _tin)
                + _f * (_t_above - _tin)
                + _f * (_t_below - _tin)
            )

        # ۲. بار خورشیدی (solar)
        solar_gain_w = self._compute_solar_gain(weather, 0.0)

        # ۳. بار نفوذ هوا (infiltration)
        infiltration_load_w = self._compute_infiltration_load(weather, dt_hours)

        # ۴. بار داخلی
        if internal_gain_override_w is not None:
            internal_gain_w = internal_gain_override_w
        else:
            internal_gain_w = self._compute_internal_gain(occupied)

        # ۵. بار محسوس کل وارد
        sensible_load_w = (
            envelope_load_w + solar_gain_w + infiltration_load_w + internal_gain_w
        )

        # ۶. بار نهان (latent) — از رطوبت خارجی و personnes
        # تقریبی: latent load از فرق رطوبت و उत्पत्तPersons
        if PSYCHROLIB_AVAILABLE:
            try:
                w_out = psy.GetHumRatioFromRelHum(
                    weather.outdoor_dry_bulb_c,
                    weather.outdoor_relative_humidity_pct / 100.0,
                    self.pressure_pa,
                )
                w_in = psy.GetHumRatioFromRelHum(
                    self.state.indoor_dry_bulb_c,
                    self.state.indoor_relative_humidity_pct / 100.0,
                    self.pressure_pa,
                )
                # Latent load from infiltration moisture difference
                latent_infiltration_w = (
                    self.params.infiltration_ach
                    * self.params.volume_m3
                    * psy.GetMoistAirDensity(
                        weather.outdoor_dry_bulb_c, w_out, self.pressure_pa
                    )
                    * (w_out - w_in)
                    * 2501.0
                    / 3600.0
                )
                # Latent load from occupants (approx 40g/h per person = 0.04 kg/h)
                n_people = (
                    self.params.occupants_occupied
                    if occupied
                    else self.params.occupants_unoccupied
                )
                latent_people_w = n_people * 0.04 * 2501.0 / 3600.0  # W
                latent_load_w = max(0.0, latent_infiltration_w + latent_people_w)
            except Exception:  # noqa: BLE001 — intentional psychrolib fallback
                latent_load_w = internal_gain_w * 0.2  # approximation
        else:
            latent_load_w = internal_gain_w * 0.2

        # ۷. اثر سرمایش فعال کولر
        # ظرفیت سرمایش به دو بخش محسوس و نهان تقسیم می‌شود
        cooling_sensible_w = cooling_w * (1.0 - latent_cooling_fraction)
        cooling_latent_w = cooling_w * latent_cooling_fraction

        # ۸. Net heat balance
        net_heat_w = sensible_load_w - cooling_sensible_w

        # ۹. به‌روزرسانی دما داخلی (Forward-Euler)
        delta_t_c = (net_heat_w / self._air_capacity_wh_per_k) * dt_hours
        new_indoor_c = self.state.indoor_dry_bulb_c + delta_t_c

        # 2R2C wall-mass node: explicit substeps (max 3 min) against the
        # new air temperature; stable for the durations this model is used.
        if self.params.use_2r2c:
            substeps = max(1, math.ceil(dt_hours / 0.05))
            sub_dt_h = dt_hours / substeps
            for _ in range(substeps):
                q_from_outdoor_w = self._ua_wall_outdoor_w_per_k * (
                    weather.outdoor_dry_bulb_c - self.wall_temperature_c
                )
                q_to_air_w = self._ua_air_wall_w_per_k * (
                    self.wall_temperature_c - new_indoor_c
                )
                self.wall_temperature_c += (
                    (q_from_outdoor_w - q_to_air_w) / self.params.wall_capacity_wh_per_k
                ) * sub_dt_h

        # ۱۰. به‌روزرسانی رطوبت داخلی (تقریبی)
        # اگر کولر فعال است و latent_cooling > 0، رطوبت می‌کاهد
        net_latent_w = latent_load_w - cooling_latent_w
        # تقریبی: هر ۲۵۰۱ وات ساعت Bar latent = ۱ kgr Ab
        moisture_change_kg = net_latent_w * dt_hours / 2501.0  # kg
        # تبدیل به تغییر درصدی رطوبت (تقریبی)
        air_mass_kg = (
            self.params.volume_m3
            * psy.GetMoistAirDensity(
                self.state.indoor_dry_bulb_c,
                psy.GetHumRatioFromRelHum(
                    self.state.indoor_dry_bulb_c,
                    self.state.indoor_relative_humidity_pct / 100.0,
                    self.pressure_pa,
                ),
                self.pressure_pa,
            )
            if PSYCHROLIB_AVAILABLE
            else self.params.volume_m3 * 1.2
        )
        humidity_ratio_change = moisture_change_kg / air_mass_kg  # kg/kg
        new_rh_pct = self.state.indoor_relative_humidity_pct + (
            humidity_ratio_change * 100.0 * 10.0
        )  # scale factor approximation
        new_rh_pct = max(10.0, min(99.0, new_rh_pct))

        # ۱۱. به‌روزرسانی وضعیت
        self.state.indoor_dry_bulb_c = new_indoor_c
        self.state.indoor_relative_humidity_pct = new_rh_pct
        self._update_derived_state()

        # ۱۲. تعیین وضعیت آسایش
        if new_indoor_c > 27.0:
            comfort_status = "overheat"
        elif new_indoor_c < 20.0:
            comfort_status = "undercool"
        else:
            comfort_status = "comfort"

        return ThermalStepResult(
            indoor_dry_bulb_c=new_indoor_c,
            indoor_relative_humidity_pct=new_rh_pct,
            indoor_dew_point_c=self.state.indoor_dew_point_c,
            indoor_enthalpy_kj_kg=self.state.indoor_enthalpy_kj_kg,
            sensible_load_w=sensible_load_w,
            latent_load_w=latent_load_w,
            solar_gain_w=solar_gain_w,
            infiltration_load_w=infiltration_load_w,
            internal_gain_w=internal_gain_w,
            cooling_sensible_w=cooling_sensible_w,
            cooling_latent_w=cooling_latent_w,
            net_heat_w=net_heat_w,
            comfort_status=comfort_status,
        )


# ============================================================================
# Backward compatibility wrapper — old Room class interface
# ============================================================================


class Room:
    """
    واسط سازگار با کد قبلی acsim/thermal.py

    استفاده از EnhancedRoom در پس‌زمینه، اما واسط متد step() قبلی را حفظ می‌کند.
    """

    def __init__(
        self,
        ua_w_per_k: float,
        thermal_capacity_wh_per_k: float,
        indoor_c: float,
        use_2r2c: bool = False,
        wall_capacity_wh_per_k: float = 3375.0,
        wall_coupling_factor: float = 2.0,
        window_area_m2: float = 4.0,
        window_orientation: str = "south",
        window_shading_coeff: float = 0.7,
        use_solar_incidence: bool = True,
        latitude_deg: float = 33.9667,
        longitude_deg: float = 51.4801,
        infiltration_ach: float = 0.5,
        adjacent_above_temp_c: float | None = None,
        adjacent_below_temp_c: float | None = None,
    ):
        if window_area_m2 < 0:
            raise ValueError("window_area_m2 must be non-negative.")
        if not 0.0 <= window_shading_coeff <= 1.0:
            raise ValueError("window_shading_coeff must be within [0, 1].")
        self._enhanced = EnhancedRoom(
            params=RoomParameters(
                ua_w_per_k=ua_w_per_k,
                thermal_capacity_wh_per_k=thermal_capacity_wh_per_k,
                use_2r2c=use_2r2c,
                wall_capacity_wh_per_k=wall_capacity_wh_per_k,
                wall_coupling_factor=wall_coupling_factor,
                window_area_m2=window_area_m2,
                window_orientation=window_orientation,
                window_shading_coeff=window_shading_coeff,
                use_solar_incidence=use_solar_incidence,
                latitude_deg=latitude_deg,
                longitude_deg=longitude_deg,
                infiltration_ach=infiltration_ach,
                adjacent_above_temp_c=adjacent_above_temp_c,
                adjacent_below_temp_c=adjacent_below_temp_c,
            ),
            initial_indoor_c=indoor_c,
        )
        self.ua_w_per_k = ua_w_per_k
        self.thermal_capacity_wh_per_k = thermal_capacity_wh_per_k
        self.indoor_c = indoor_c
        self.last_solar_gain_w = 0.0

    def step(
        self,
        outdoor_c: float,
        internal_gain_w: float,
        solar_gain_w: float,
        cooling_w: float,
        dt_hours: float,
    ) -> float:
        """Front-Euler 1R1C model — backward compatible interface."""
        # Create a minimal weather object from synthetic inputs
        weather = WeatherConditions(
            outdoor_dry_bulb_c=outdoor_c,
            outdoor_wet_bulb_c=outdoor_c - 5.0,
            outdoor_relative_humidity_pct=50.0,
            outdoor_dew_point_c=outdoor_c - 10.0,
            atmospheric_pressure_pa=101325.0,
            dni_wh_m2=solar_gain_w / max(1.0, self._enhanced.params.window_area_m2),
            dhi_wh_m2=solar_gain_w
            * 0.5
            / max(1.0, self._enhanced.params.window_area_m2),
            ghi_wh_m2=solar_gain_w,
            wind_speed_ms=1.0,
            wind_direction_deg=180.0,
            timestamp="compat",
        )

        result = self._enhanced.step(
            weather=weather,
            cooling_w=cooling_w,
            dt_hours=dt_hours,
            occupied=False,
            internal_gain_override_w=internal_gain_w,
        )

        self.indoor_c = result.indoor_dry_bulb_c
        self.last_solar_gain_w = result.solar_gain_w
        return self.indoor_c

    def step_with_weather(
        self,
        weather: WeatherConditions,
        internal_gain_w: float,
        cooling_w: float,
        dt_hours: float,
    ) -> ThermalStepResult:
        """Step the enhanced room with an explicit weather object (R6).

        Used by the production simulation when records carry real
        DNI/DHI/timestamps, so solar-incidence projection engages
        exactly as in the EnergyPlus cross-check harness.
        """
        result = self._enhanced.step(
            weather=weather,
            cooling_w=cooling_w,
            dt_hours=dt_hours,
            occupied=False,
            internal_gain_override_w=internal_gain_w,
        )
        self.indoor_c = result.indoor_dry_bulb_c
        self.last_solar_gain_w = result.solar_gain_w
        return result


def synthetic_outdoor_temperature(
    hour: float, mean_c: float, amplitude_c: float
) -> float:
    """
    دمای خارجی sintetیک — برای سازگاری با کد قدیمی.

    ⚠️ ASSUMED: پروفایل ساده سینوسوئیدي، نه داده واقعی EPW.
    برای شبیه‌سازی واقعی از EPWParser استفاده کنید.
    """
    # Warmest around 15:00; smooth illustrative daily profile.
    return mean_c + amplitude_c * math.sin(2 * math.pi * (hour - 9.0) / 24.0)


def create_default_room_params() -> RoomParameters:
    """
    ایجاد پارامترهای پیش‌فرض اتاق.

    ⚠️ کلیه مقادیر ASSUMED هستند و باید با داده‌های gerçek اتاق تست کالیبراسیون شوند.
    """
    return RoomParameters()
