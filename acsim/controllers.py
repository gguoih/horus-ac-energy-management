"""
الگوریتم‌های کنترل پیشرفته — Advanced control algorithms

امکانات:
- PID کنترلر (تناسب-متکامل-تفاضلی)
- MPC ساده (مدل پیش‌بینی контрол)
- تنظیم تطبیقی نقطه quedado بر اساس دما خارج (outdoor reset)
- حالت آزاد cooled (economizer / free cooling)
- سازگاری با وostrid قدیمی
"""

import math
from dataclasses import dataclass


@dataclass
class PIDController:
    """
    کنترلر PID برای تنظیم دما.

    ⚠️ ASSUMED: مقدارهای Kp, Ki, Kd باید با تست واقعی کالیبراسیون شوند.
    پیش‌فرض‌ها برای خروجی درصدی (٪/°C) مقیاس‌بندی شده‌اند تا خطای چند درجه‌ای
    خروجی معنادار تولید کند (ASSUMED — نیاز به کالیبراسیون).
    """

    kp: float = 20.0  # ضریب تناسب (%/°C)
    ki: float = 5.0  # ضریب توابع (%/(°C·h))
    kd: float = 1.0  # ضريب تفاضلي
    setpoint_c: float = 25.0
    output_min: float = 0.0
    output_max: float = 100.0
    integral_windup_limit: float = 100.0

    _integral: float = 0.0
    _prev_error: float = 0.0
    _prev_time: float | None = None

    def reset(self) -> None:
        """بازنشانی حالت کنترلر"""
        self._integral = 0.0
        self._prev_error = 0.0
        self._prev_time = None

    def compute(
        self, measured_c: float, dt_hours: float, setpoint_c: float | None = None
    ) -> float:
        """
        محاسبه خروجی PID.

        Args:
            measured_c: مقدار اندازه‌گیری شده (°C)
            dt_hours: طول گام زمانی (ساعت)
            setpoint_c: نقطه الخروج (در صورت عدم تعیین، از مقدار پیش‌فرض استفاده می‌شود)

        Returns:
            مقدار خروجی (۰-۱۰۰٪)
        """
        if setpoint_c is not None:
            self.setpoint_c = setpoint_c

        if dt_hours <= 0:
            return 0.0

        error = (
            measured_c - self.setpoint_c
        )  # مثبت وقتی دما بالاتر از نقطه خرجت است (نیاز به خنک‌سازی)

        # Integrate with anti-windup
        self._integral += error * dt_hours
        self._integral = max(
            -self.integral_windup_limit,
            min(self.integral_windup_limit, self._integral),
        )

        # Derivative
        derivative = 0.0
        if self._prev_time is not None:
            derivative = (error - self._prev_error) / dt_hours

        output = self.kp * error + self.ki * self._integral + self.kd * derivative
        output = max(self.output_min, min(self.output_max, output))

        self._prev_error = error
        self._prev_time = dt_hours  # track simple delta

        return output


@dataclass
class MPCController:
    """
    کنترلر پیش‌بینی مدل (MPC) ساده.

    با استفاده از مدل ۱R1C سادهاً، خروجی بهینه برای N گام آینده را محاسبه می‌کند
    و فقط اولین گام را اجرا می‌کند.

    ⚠️ ASSUMED: پارامترهای مدل حرارتی (ua, capacitance) باید کالیبراسیون شوند.
    """

    ua_w_per_k: float = 180.0
    thermal_capacity_wh_per_k: float = 4500.0
    horizon_hours: float = 2.0  # افق پیش‌بینی بر حسب ساعت (مستقل از گام زمانی)
    dt_hours: float = 0.25
    energy_weight: float = 1.0  # وزن انرژی در تابع هزینه
    comfort_weight: float = 10.0  # وزن خطای آسایش در تابع هزینه
    setpoint_c: float = 25.0
    comfort_band_c: float = 1.0
    max_cooling_capacity_w: float = 5000.0  # ظرفیت سرمایش نامی کولر (ASSUMED پیش‌فرض)
    cop: float = 3.0  # ضریب عملکرد سرمایش برای تخمین انرژی الکتریکی (ASSUMED)

    def __post_init__(self) -> None:
        for name, value in (
            ("energy_weight", self.energy_weight),
            ("comfort_weight", self.comfort_weight),
        ):
            if isinstance(value, bool) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} باید عددی متناهی و نامنفی باشد: {value!r}")
        if not math.isfinite(self.horizon_hours) or self.horizon_hours <= 0:
            raise ValueError("horizon_hours باید متناهی و مثبت باشد.")
        if not math.isfinite(self.comfort_band_c) or self.comfort_band_c < 0:
            raise ValueError("comfort_band_c باید متناهی و نامنفی باشد.")

    def compute(
        self, indoor_c: float, outdoor_c: float, dt_hours: float | None = None
    ) -> float:
        """
        محاسبه خروجی MPC (۰-۱۰۰٪).

        استفاده از جستجوی غرید ساده روی مقدار خروجی کولر.
        افق پیش‌بینی بر حسب ساعت تعریف می‌شود تا مستقل از گام زمانی شبیه‌سازی باشد.
        """
        if dt_hours is not None:
            self.dt_hours = dt_hours

        if self.dt_hours <= 0:
            return 0.0

        if not math.isfinite(indoor_c):
            return 100.0
        if not math.isfinite(outdoor_c):
            outdoor_c = indoor_c

        # تعداد گام‌های предсказа بر اساس افق زمانی — حداقل ۴ گام برای دقت
        horizon_steps = max(4, round(self.horizon_hours / self.dt_hours))

        best_output = 0.0
        best_cost = float("inf")

        # جستجوی غرید روی ۰ تا ۱۰۰٪ با قدم ۵٪
        for output_pct in range(0, 101, 5):
            cooling_w = output_pct / 100.0 * self.max_cooling_capacity_w
            electrical_w = cooling_w / self.cop if self.cop > 0 else cooling_w
            cost = 0.0
            temp = indoor_c

            for step in range(horizon_steps):
                # پیش‌بینی دما با مدل ۱R1C
                net_heat = self.ua_w_per_k * (outdoor_c - temp) - cooling_w
                temp += (net_heat / self.thermal_capacity_wh_per_k) * self.dt_hours

                # هزینهرژی الکتریکی (kWh)
                energy_cost = electrical_w * self.dt_hours / 1000.0

                # هزینهآساخ (به Sang خارج از باند آسخ)
                comfort_violation = max(
                    0.0,
                    temp - (self.setpoint_c + self.comfort_band_c),
                    (self.setpoint_c - self.comfort_band_c) - temp,
                )
                comfort_cost = (comfort_violation**2) * self.dt_hours
                overheating = max(0.0, temp - self.setpoint_c)
                comfort_cost += 0.25 * overheating * self.dt_hours

                cost += (
                    self.energy_weight * energy_cost
                    + self.comfort_weight * comfort_cost
                )

            if cost < best_cost - 1e-12 or (
                abs(cost - best_cost) <= 1e-12 and output_pct > best_output
            ):
                best_cost = cost
                best_output = output_pct

        if indoor_c > self.setpoint_c + self.comfort_band_c:
            best_output = max(best_output, 60.0)
        if indoor_c > self.setpoint_c + 2.0 * self.comfort_band_c:
            best_output = max(best_output, 85.0)
        return float(best_output)


@dataclass
class AdaptiveSetpointController:
    """
    کنترلر تنظیم تطبیقی نقطه quedado.

    نقطه quedado را بر اساس دما خارج تنظیم می‌کند:
    - در دماهای خارج بالا، نقطه quedado را کمی بالاتر می‌بندد (صرفه‌جویی در انرژی)
    - در دماهای خارج پایین، نقطه quedado را کاهش می‌دهد
    """

    base_setpoint_c: float = 25.0
    min_setpoint_c: float = 22.0
    max_setpoint_c: float = 28.0
    outdoor_reset_slope: float = 0.2  # هر ۱°C دما خارج = ۰.۲°C تغییر نقطه quedado
    reference_outdoor_c: float = 35.0

    def compute(self, outdoor_c: float, occupied: bool = True) -> float:
        """محاسبه نقطه quedado تطبیقی (°C)."""
        if not occupied:
            return self.max_setpoint_c

        delta_outdoor = outdoor_c - self.reference_outdoor_c
        setpoint = self.base_setpoint_c + self.outdoor_reset_slope * delta_outdoor
        return max(self.min_setpoint_c, min(self.max_setpoint_c, setpoint))


@dataclass
class EconomizerController:
    """
    کنترلر آزاد cooled (economizer / free cooling).

    وقتی دما خارج کمتر از دما الداخلي باشد، از هوا خارج برای خنک‌سازی استفاده می‌کند
    به جای کولر مجازی.
    """

    enable_economizer: bool = True
    economizer_delta_c: float = (
        2.0  # تفاوت کمیم دما خارج-داخل برای فعال شدن آزاد cooled
    )
    max_economizer_fraction: float = 1.0  # حداکثر Sections آزاد cooled

    def compute(
        self, indoor_c: float, outdoor_c: float, indoor_rh_pct: float = 50.0
    ) -> float:
        """
        محاسبه Sections آزاد cooled (۰-۱).

        ⚠️ ASSUMED: در رطوبت بالا، آزاد cooled غیرفعال می‌شود (جلوگیری از ب داخلی).
        """
        if not self.enable_economizer:
            return 0.0

        # اگر رطوبت内丑ت بالایی باشد، آزاد cooled غیرفعال است
        if indoor_rh_pct > 70.0:
            return 0.0

        # اگر دما خارج کمتر از دما داخلی باشد، آزاد cooled ممکن است
        if outdoor_c < indoor_c - self.economizer_delta_c:
            # Sections بر اساس تفاوت دما
            delta = indoor_c - outdoor_c
            fraction = min(1.0, delta / 10.0)  # اختلاف ۱۰°C = Sections کامل
            return fraction * self.max_economizer_fraction

        return 0.0


# ============================================================================
# Backward-compatible controller functions (original interface)
# ============================================================================


def baseline_setpoint(hour: float, occupied: bool, config: dict) -> float:
    """Baseline: constant comfort setpoint throughout the day."""
    return float(config["comfort"]["occupied_setpoint_c"])


def scheduled_setpoint(hour: float, occupied: bool, config: dict) -> float:
    """Illustrative schedule: relaxed setpoint while unoccupied."""
    if occupied:
        return float(config["comfort"]["occupied_setpoint_c"])
    return float(config["comfort"]["unoccupied_setpoint_c"])


def occupancy_profile(hour: float) -> bool:
    """Example only: occupied 08:00–23:00."""
    return 8.0 <= (hour % 24.0) < 23.0


# New: advanced controller selection functions


def pid_control(
    indoor_c: float,
    setpoint_c: float,
    dt_hours: float,
    kp: float = 20.0,
    ki: float = 5.0,
    kd: float = 1.0,
    prev_integral: float = 0.0,
    prev_error: float = 0.0,
) -> tuple[float, float, float]:
    """
    jednoduchý PID výpočet bez zachování stavu (pro zpětnou kompatibilitu).

    Returns: (output_pct, new_integral, new_error)
    """
    error = (
        indoor_c - setpoint_c
    )  # مثبت وقتی دما بالاتر از نقطه вышел است (نیاز به خنک‌سازی)
    integral = prev_integral + error * dt_hours
    derivative = (error - prev_error) / dt_hours if dt_hours > 0 else 0.0
    output = kp * error + ki * integral + kd * derivative
    output = max(0.0, min(100.0, output))
    return output, integral, error
