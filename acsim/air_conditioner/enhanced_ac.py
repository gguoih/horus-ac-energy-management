"""
مدل‌های پیشرفته کولر 은conder — Enhanced AC models

امکانات:
- نقشه کارایی (performance map) بر اساس دما خارج و بار جزئی
- تفکیک ظرفیت محسوس و نهان (sensible/latent split)
- کاهش ظرفیت در دماهای بالای خارج (capacity derating)
- circulating loss برای کولر دورثابت
- انورتانر با منحنی کارایی بار جزئی
- تمام پارامترهای فرضی با برچسب ASSUMED
"""

import math
from dataclasses import dataclass, field


@dataclass
class ACOperatingPoint:
    """نقطه کارکرد کولر در یک گام زمانی"""

    total_capacity_w: float  # ظرفیت कुल خنک‌سازی (W)
    sensible_capacity_w: float  # ظرفیت محسوس (W)
    latent_capacity_w: float  # ظرفیت نهان (W)
    input_power_w: float  # قدرت ورودی (W)
    cop: float  # ضریب عملکرد (COP = capacity / power)
    shr: float  # نسبت حرارت محسوس (Sensible Heat Ratio)
    part_load_ratio: float  # نسبت بار جزئی (۰.۰-۱.۰)
    compressor_on: bool  # آیا کمپRESOR فعال است
    cycling_loss_w: float = 0.0  # mất되 الطاقة در cyclнг (برای دورثابت)
    fan_power_w: float = 0.0  # توان فن داخلی هنگام کارکرد (W؛ ۰ = مدل‌نشده)


@dataclass
class ACPerformanceMap:
    """
    نقشه کارایی کولر — تمام مقادیر ASSUMED هستند و باید
    از دیتا شیت واقعی کولر تست득 شوند.
    """

    # ظرفیت خنک‌سازی rated در شرایط استاندارد (W)
    # ASSUMED: ۲۴۰۰۰ BTU/h ≈ ۷۰۳۴ W
    rated_cooling_capacity_w: float = 7034.0

    # قدرت ورودی rated در شرایط استاندارد (W)
    # ASSUMED
    rated_input_power_w: float = 2100.0

    # دماهای مرجع برای نقشه کارایی (°C)
    reference_outdoor_c: float = 35.0
    reference_indoor_c: float = 27.0

    # ضریب کاهش ظرفیت بر muutموت دمای خارج
    # ASSUMED: برای هر ۱°C بالاتر از ۳۵°C، ظرفیت ۰.۵٪ کاهش می‌یابد
    capacity_derating_per_c: float = 0.005

    # ضریب کاهش COP بر muutموت دمای خارج
    # ASSUMED: برای هر ۱°C بالاتر از ۳۵°C، COP ۱٪ کاهش می‌یابد
    cop_derating_per_c: float = 0.01

    # حداقلی نسبت بار جزئی برای انورتانر
    # ASSUMED: انورتانر نمی‌تواند کمتر از ۲۰٪ ظرفیت انجام دهد
    min_plr_inverter: float = 0.20

    # circulating loss برای کولر دورثابت (W/start)
    # ASSUMED: انرژی ضائعشده در هر بار راه‌اندازی کمپRESOR
    cycling_loss_per_start_w: float = 50.0

    # حدacyling loss در هر ساعت
    # ASSUMED
    cycling_loss_per_hour_w: float = 30.0

    # منحنی COP vs part load ratio برای انورتانر
    # ASSUMED: لیست جفت (part_load_ratio, cop_multiplier)
    cop_plr_curve: list[tuple[float, float]] = field(
        default_factory=lambda: [
            (0.20, 0.85),
            (0.40, 0.92),
            (0.60, 0.97),
            (0.80, 1.00),
            (1.00, 0.98),
        ]
    )

    # نسبت حرارت محسوس پایه (SHR) در رطوبت معمولی
    # ASSUMED: ۰.۷۵ یعنی ۷۵٪ ظرفیت محسوس، ۲۵٪ نهان
    base_shr: float = 0.75

    # tangent برای تغییر SHR با رطوبت داخلی
    # ASSUMED: هر ۱۰٪ افزایش RH داخلی، SHR ۰.۰۳ کاهش می‌یابد
    shr_rh_sensitivity: float = 0.003

    # حداقل زمان روشن ماندن کمپرسور پس از استارت (ساعت)
    # ASSUMED: مقدار نمونه ۱۸۰ ثانیه = ۰.۰۵ ساعت؛ ۰ یعنی غیرفعال
    min_on_time_h: float = 0.0

    # حداقل زمان خاموش ماندن کمپرسور پس از توقف (ساعت)
    # ASSUMED: مقدار نمونه ۱۸۰ ثانیه = ۰.۰۵ ساعت؛ ۰ یعنی غیرفعال
    min_off_time_h: float = 0.0

    # توان فن داخلی هنگام کارکرد کمپرسور (W)
    # ASSUMED: مقدار نمونه برای کولر خانگی ده‌ها وات؛ ۰ یعنی فن جداگانه مدل نمی‌شود
    fan_power_w: float = 0.0


def interpolate_cop_plr(plr: float, curve: list[tuple[float, float]]) -> float:
    """انتخاب ضریب COP بر اساس بار جزئی با انترپولیشن خطی."""
    if plr <= curve[0][0]:
        return curve[0][1]
    if plr >= curve[-1][0]:
        return curve[-1][1]
    for i in range(len(curve) - 1):
        x0, y0 = curve[i]
        x1, y1 = curve[i + 1]
        if x0 <= plr <= x1:
            t = (plr - x0) / (x1 - x0) if x1 > x0 else 0.0
            return y0 + t * (y1 - y0)
    return curve[-1][1]


def compute_shr(
    indoor_rh_pct: float, base_shr: float, shr_rh_sensitivity: float
) -> float:
    """
    محاسبه نسبت حرارت محسوس (SHR) بر اساس رطوبت داخلی.

    ⚠️ ASSUMED: رابط线ي سادده، باید از داده‌های واقعی کولرderive شود.
    """
    rh_deviation = (indoor_rh_pct - 50.0) / 100.0  # deviations from 50% RH
    shr = base_shr - shr_rh_sensitivity * rh_deviation * 10.0
    return max(0.40, min(0.95, shr))


def create_default_performance_map() -> ACPerformanceMap:
    """ایجاد نقشه کارایی پیش‌فرض (همه مقادیر ASSUMED)."""
    return ACPerformanceMap()


def _safe_base_cop(performance_map: ACPerformanceMap) -> float:
    """COP پایه؛ توان ورودی نامعتبر/صفر یعنی ۰ (خروجی توان مکانیکی است و در لایه شبیه‌سازی UNKNOWN گزارش می‌شود)."""
    rated_input = performance_map.rated_input_power_w
    if (
        rated_input is None
        or not math.isfinite(rated_input)
        or rated_input <= 0
    ):
        return 0.0
    return performance_map.rated_cooling_capacity_w / rated_input


def apply_compressor_protection(
    target_on: bool,
    is_on: bool,
    on_elapsed_h: float,
    off_elapsed_h: float,
    min_on_h: float,
    min_off_h: float,
) -> bool:
    """اعمال حداقل زمان روشن/خاموش کمپرسور (ASSUMED؛ ۰ یعنی غیرفعال)."""
    if target_on and not is_on and off_elapsed_h < min_off_h:
        return False
    if not target_on and is_on and on_elapsed_h < min_on_h:
        return True
    return target_on


class EnhancedFixedSpeedAC:
    """
    مدل پیشرفته کولر دورثابت با circulating loss و کاهش ظرفیت.

    کولر دورثابت فقط می‌تواندłącz یا منقطع باشد. در حالت ajan،
    circulating loss به دلیل راه‌اندازی متكرر erkennbar است.
    """

    def __init__(self, performance_map: ACPerformanceMap | None = None):
        self.pm = performance_map or create_default_performance_map()
        self.is_on = False
        self.cycling_count = 0
        self.total_runtime_hours = 0.0
        self._on_elapsed_h = 0.0
        self._off_elapsed_h = float("inf")

    def deliver(
        self,
        indoor_c: float,
        indoor_rh_pct: float,
        setpoint_c: float,
        deadband_c: float,
        outdoor_c: float,
        dt_hours: float,
        forced_fraction: float | None = None,
    ) -> ACOperatingPoint:
        """
        محاسبه نقاط کارکرد کولر دورثابت.

        Args:
            indoor_c: دما داخلی (°C)
            indoor_rh_pct: رطوبت داخلی (٪)
            setpoint_c: نقطهظیم دما (°C)
            deadband_c: دلتایrelief (°C)
            outdoor_c: دما خارج (°C)
            dt_hours: طول گام زمانی (ساعت)
            forced_fraction: اگر تعیین شود، منطق ترموستات نادیده گرفته و کولر با این نسبت بار forced می‌شود (۰-۱)

        Returns:
            ACOperatingPoint با جزئیات کارکرد
        """
        # Determine if compressor should be on
        if forced_fraction is not None:
            target_on = forced_fraction > 0.0
        elif indoor_c >= setpoint_c + deadband_c / 2:
            target_on = True
        elif indoor_c <= setpoint_c - deadband_c / 2:
            target_on = False
        else:
            target_on = self.is_on  # maintain current state in deadband

        protected_on = apply_compressor_protection(
            target_on,
            self.is_on,
            self._on_elapsed_h,
            self._off_elapsed_h,
            self.pm.min_on_time_h,
            self.pm.min_off_time_h,
        )
        forced_on_by_protection = protected_on and not target_on
        target_on = protected_on

        was_on = self.is_on
        self.is_on = target_on
        if target_on:
            self._on_elapsed_h += dt_hours
            self._off_elapsed_h = 0.0
        else:
            self._off_elapsed_h += dt_hours
            self._on_elapsed_h = 0.0

        # Cycling loss
        cycling_loss_w = 0.0
        if target_on and not was_on:
            self.cycling_count += 1
            cycling_loss_w = self.pm.cycling_loss_per_start_w
        elif target_on:
            cycling_loss_w = self.pm.cycling_loss_per_hour_w * dt_hours

        if not target_on:
            return ACOperatingPoint(
                total_capacity_w=0.0,
                sensible_capacity_w=0.0,
                latent_capacity_w=0.0,
                input_power_w=0.0,
                cop=float("inf"),
                shr=self.pm.base_shr,
                part_load_ratio=0.0,
                compressor_on=False,
                cycling_loss_w=cycling_loss_w,
            )

        # Capacity derating due to outdoor temperature
        outdoor_derating = 1.0 - self.pm.capacity_derating_per_c * (
            outdoor_c - self.pm.reference_outdoor_c
        )
        outdoor_derating = max(0.5, min(1.2, outdoor_derating))

        # Fixed-speed compressor is bang-bang: it cannot modulate capacity.
        # forced_fraction (from PID/MPC) is interpreted as duty cycle within
        # this timestep — cooling energy and electrical energy both scale by
        # the same fraction (energy-conserving duty-cycle averaging).
        part_load_ratio = forced_fraction if forced_fraction is not None else 1.0
        if forced_on_by_protection:
            part_load_ratio = 1.0
        part_load_ratio = max(0.0, min(1.0, part_load_ratio))

        total_capacity_w = (
            self.pm.rated_cooling_capacity_w * outdoor_derating * part_load_ratio
        )

        # COP derating due to outdoor temperature
        cop_derating = 1.0 - self.pm.cop_derating_per_c * (
            outdoor_c - self.pm.reference_outdoor_c
        )
        cop_derating = max(0.5, min(1.5, cop_derating))
        base_cop = _safe_base_cop(self.pm)
        cop = base_cop * cop_derating

        fan_power_w = self.pm.fan_power_w
        input_power_w = (
            total_capacity_w / cop + cycling_loss_w + fan_power_w
            if cop > 0
            else cycling_loss_w + fan_power_w
        )

        # Sensible/latent split
        shr = compute_shr(indoor_rh_pct, self.pm.base_shr, self.pm.shr_rh_sensitivity)
        sensible_capacity_w = total_capacity_w * shr
        latent_capacity_w = total_capacity_w * (1.0 - shr)

        if target_on:
            self.total_runtime_hours += dt_hours

        return ACOperatingPoint(
            total_capacity_w=total_capacity_w,
            sensible_capacity_w=sensible_capacity_w,
            latent_capacity_w=latent_capacity_w,
            input_power_w=input_power_w,
            cop=cop,
            shr=shr,
            part_load_ratio=part_load_ratio,
            compressor_on=True,
            cycling_loss_w=cycling_loss_w,
            fan_power_w=fan_power_w,
        )


class EnhancedInverterAC:
    """
    مدل پیشرفته کولر انورتانر با명تن بار جزئی.

    انورتانر می‌تواند سرعت کمپRESOR را تغییر دهد و در بارهای جزئی
    کارایی بهتری دارد. منحنی COP vs PLR را مدل می‌کند.
    """

    def __init__(self, performance_map: ACPerformanceMap | None = None):
        self.pm = performance_map or create_default_performance_map()
        self.is_on = False
        self.total_runtime_hours = 0.0
        self._on_elapsed_h = 0.0
        self._off_elapsed_h = float("inf")

    def deliver(
        self,
        indoor_c: float,
        indoor_rh_pct: float,
        setpoint_c: float,
        deadband_c: float,
        outdoor_c: float,
        dt_hours: float,
        forced_fraction: float | None = None,
    ) -> ACOperatingPoint:
        """
        محاسبه نقاط کارکرد کولر انورتانر.
        """
        error = indoor_c - setpoint_c

        if forced_fraction is not None:
            fraction = max(0.0, min(1.0, forced_fraction))
            target_on = fraction > 0.0
            if target_on and fraction < self.pm.min_plr_inverter:
                fraction = self.pm.min_plr_inverter
        elif error <= 0:
            target_on = False
            fraction = 0.0
        elif error >= deadband_c / 2:
            target_on = True
            # Proportional control: larger error → higher fraction
            fraction = min(1.0, max(self.pm.min_plr_inverter, error / 4.0))
        else:
            # In deadband — maintain current state
            target_on = self.is_on
            fraction = 1.0 if self.is_on else 0.0

        protected_on = apply_compressor_protection(
            target_on,
            self.is_on,
            self._on_elapsed_h,
            self._off_elapsed_h,
            self.pm.min_on_time_h,
            self.pm.min_off_time_h,
        )
        if protected_on and not target_on:
            target_on = True
            fraction = max(fraction, self.pm.min_plr_inverter)
        elif not protected_on and target_on:
            target_on = False
            fraction = 0.0

        self.is_on = target_on
        if target_on:
            self._on_elapsed_h += dt_hours
            self._off_elapsed_h = 0.0
        else:
            self._off_elapsed_h += dt_hours
            self._on_elapsed_h = 0.0

        if not target_on:
            return ACOperatingPoint(
                total_capacity_w=0.0,
                sensible_capacity_w=0.0,
                latent_capacity_w=0.0,
                input_power_w=0.0,
                cop=float("inf"),
                shr=self.pm.base_shr,
                part_load_ratio=0.0,
                compressor_on=False,
            )

        # Capacity derating due to outdoor temperature
        outdoor_derating = 1.0 - self.pm.capacity_derating_per_c * (
            outdoor_c - self.pm.reference_outdoor_c
        )
        outdoor_derating = max(0.5, min(1.2, outdoor_derating))

        max_capacity_w = self.pm.rated_cooling_capacity_w * outdoor_derating
        total_capacity_w = max_capacity_w * fraction
        part_load_ratio = fraction

        # COP derating due to outdoor temperature
        cop_derating = 1.0 - self.pm.cop_derating_per_c * (
            outdoor_c - self.pm.reference_outdoor_c
        )
        cop_derating = max(0.5, min(1.5, cop_derating))
        base_cop = _safe_base_cop(self.pm)

        # Part-load COP multiplier from curve
        cop_plr_multiplier = interpolate_cop_plr(part_load_ratio, self.pm.cop_plr_curve)
        cop = base_cop * cop_derating * cop_plr_multiplier

        fan_power_w = self.pm.fan_power_w
        input_power_w = total_capacity_w / cop + fan_power_w if cop > 0 else fan_power_w

        # Sensible/latent split
        shr = compute_shr(indoor_rh_pct, self.pm.base_shr, self.pm.shr_rh_sensitivity)
        sensible_capacity_w = total_capacity_w * shr
        latent_capacity_w = total_capacity_w * (1.0 - shr)

        if target_on:
            self.total_runtime_hours += dt_hours

        return ACOperatingPoint(
            total_capacity_w=total_capacity_w,
            sensible_capacity_w=sensible_capacity_w,
            latent_capacity_w=latent_capacity_w,
            input_power_w=input_power_w,
            cop=cop,
            shr=shr,
            part_load_ratio=part_load_ratio,
            compressor_on=True,
            fan_power_w=fan_power_w,
        )


# Backward-compatible wrappers — same interface as original FixedSpeedAC/InverterAC


class FixedSpeedACWrapper:
    """Wrapper برای سازگاری با واسط قبلی FixedSpeedAC.deliver()"""

    def __init__(self, cooling_capacity_w: float, input_power_w: float):
        self.cooling_capacity_w = cooling_capacity_w
        self.input_power_w = input_power_w
        self.is_on = False
        self._enhanced = EnhancedFixedSpeedAC(
            ACPerformanceMap(
                rated_cooling_capacity_w=cooling_capacity_w,
                rated_input_power_w=input_power_w,
            )
        )

    def deliver(self, indoor_c: float, setpoint_c: float, deadband_c: float):
        """Old interface: (indoor_c, setpoint_c, deadband_c) -> (capacity_w, power_w)"""
        # Use default indoor RH and outdoor temp for backward compat
        point = self._enhanced.deliver(
            indoor_c=indoor_c,
            indoor_rh_pct=50.0,
            setpoint_c=setpoint_c,
            deadband_c=deadband_c,
            outdoor_c=35.0,
            dt_hours=1.0,
        )
        self.is_on = point.compressor_on
        return (point.total_capacity_w, point.input_power_w)


class InverterACWrapper:
    """Wrapper برای سازگاری با واسط قبلی InverterAC.deliver()"""

    def __init__(
        self,
        max_cooling_capacity_w: float,
        max_input_power_w: float,
        min_fraction: float = 0.22,
    ):
        self.max_cooling_capacity_w = max_cooling_capacity_w
        self.max_input_power_w = max_input_power_w
        self.min_fraction = min_fraction
        self._enhanced = EnhancedInverterAC(
            ACPerformanceMap(
                rated_cooling_capacity_w=max_cooling_capacity_w,
                rated_input_power_w=max_input_power_w,
                min_plr_inverter=min_fraction,
            )
        )

    def deliver(self, indoor_c: float, setpoint_c: float, deadband_c: float):
        """Old interface: (indoor_c, setpoint_c, deadband_c) -> (capacity_w, power_w)"""
        point = self._enhanced.deliver(
            indoor_c=indoor_c,
            indoor_rh_pct=50.0,
            setpoint_c=setpoint_c,
            deadband_c=deadband_c,
            outdoor_c=35.0,
            dt_hours=1.0,
        )
        return (point.total_capacity_w, point.input_power_w)
