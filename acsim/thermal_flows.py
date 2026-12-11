"""جریان‌های حرارتی اتاق (thermal flows) و دمای تعادل پایا.

قرارداد علامت: توان مثبت یعنی گرما **وارد** اتاق می‌شود؛ سرمایش
(``cooling_w``) به‌عنوان توان مثبتِ حذف گرما وارد و کسر می‌شود.

ضریب حجمی هوای نفوذی (۰٫۳۳ Wh/(m³·K) ≈ ۱۲۰۰ J/(m³·K)) یک فرض
``ASSUMED`` رایج در محاسبات بار ساختمان است.
"""

from __future__ import annotations

import math

AIR_VOLUMETRIC_HEAT_WH_PER_M3_K = 0.33


def _number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} باید عدد باشد.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} باید متناهی باشد.")
    return number


def infiltration_heat_coef_w_per_k(volume_m3: float, ach: float) -> float:
    volume = _number(volume_m3, "volume_m3")
    rate = _number(ach, "ach")
    if volume < 0 or rate < 0:
        raise ValueError("volume_m3 و ach نباید منفی باشند.")
    return AIR_VOLUMETRIC_HEAT_WH_PER_M3_K * volume * rate


def conduction_load_w(ua_w_per_k: float, outdoor_c: float, indoor_c: float) -> float:
    ua = _number(ua_w_per_k, "ua_w_per_k")
    if ua < 0:
        raise ValueError("ua_w_per_k نباید منفی باشد.")
    return ua * (_number(outdoor_c, "outdoor_c") - _number(indoor_c, "indoor_c"))


def infiltration_load_w(
    volume_m3: float, ach: float, outdoor_c: float, indoor_c: float
) -> float:
    coef = infiltration_heat_coef_w_per_k(volume_m3, ach)
    return coef * (_number(outdoor_c, "outdoor_c") - _number(indoor_c, "indoor_c"))


def steady_state_indoor_c(
    outdoor_c: float,
    ua_w_per_k: float,
    volume_m3: float,
    ach: float,
    internal_gain_w: float,
    solar_gain_w: float = 0.0,
) -> float:
    ua = _number(ua_w_per_k, "ua_w_per_k")
    if ua < 0:
        raise ValueError("ua_w_per_k نباید منفی باشد.")
    out_c = _number(outdoor_c, "outdoor_c")
    gains = _number(internal_gain_w, "internal_gain_w") + _number(
        solar_gain_w, "solar_gain_w"
    )
    total_coef = ua + infiltration_heat_coef_w_per_k(volume_m3, ach)
    if total_coef <= 0:
        raise ValueError("مجموع ضرایب انتقال حرارت باید مثبت باشد.")
    return out_c + gains / total_coef


def flow_breakdown(
    outdoor_c: float,
    indoor_c: float,
    ua_w_per_k: float,
    volume_m3: float,
    ach: float,
    internal_gain_w: float,
    solar_gain_w: float = 0.0,
    cooling_w: float = 0.0,
) -> dict[str, float]:
    cooling = _number(cooling_w, "cooling_w")
    if cooling < 0:
        raise ValueError("cooling_w نباید منفی باشد.")
    conduction = conduction_load_w(ua_w_per_k, outdoor_c, indoor_c)
    infiltration = infiltration_load_w(volume_m3, ach, outdoor_c, indoor_c)
    internal = _number(internal_gain_w, "internal_gain_w")
    solar = _number(solar_gain_w, "solar_gain_w")
    net = conduction + infiltration + internal + solar - cooling
    return {
        "conduction_w": conduction,
        "infiltration_w": infiltration,
        "internal_gain_w": internal,
        "solar_gain_w": solar,
        "cooling_w": -cooling,
        "net_w": net,
    }
