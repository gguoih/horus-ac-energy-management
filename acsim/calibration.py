"""ابزار کالیبراسیون مدل در برابر داده اندازه‌گیری‌شده کاربر.

این ماژول فقط خطای بین دو سری هم‌تراز را محاسبه می‌کند و هیچ داده‌ای
تولید نمی‌کند. سری اندازه‌گیری‌شده با برچسب USER_PROVIDED و سری
شبیه‌سازی با برچسب SIMULATED گزارش می‌شود؛ کیفیت نتیجه به صحت
داده ورودی کاربر بستگی دارد.
"""

from __future__ import annotations

import math
from collections.abc import Sequence


def _validated_pair(
    measured: Sequence[float], simulated: Sequence[float]
) -> tuple[list[float], list[float]]:
    measured_list = [float(v) for v in measured]
    simulated_list = [float(v) for v in simulated]
    if not measured_list or not simulated_list:
        raise ValueError("سری اندازه‌گیری‌شده یا شبیه‌سازی‌شده خالی است.")
    if len(measured_list) != len(simulated_list):
        raise ValueError(
            "طول دو سری برابر نیست: "
            f"اندازه‌گیری {len(measured_list)}، شبیه‌سازی {len(simulated_list)}."
        )
    for value in measured_list + simulated_list:
        if not math.isfinite(value):
            raise ValueError("سری ورودی شامل مقدار نامعتبر (NaN یا بی‌نهایت) است.")
    return measured_list, simulated_list


def compute_metrics(
    measured: Sequence[float],
    simulated: Sequence[float],
    n_predictors: int = 0,
) -> dict:
    """شاخص‌های خطای شبیه‌سازی نسبت به اندازه‌گیری.

    خطا به‌صورت simulated − measured تعریف می‌شود؛ bias مثبت یعنی
    مدل به‌طور متوسط دما را بالاتر از واقعیت پیش‌بینی می‌کند.
    NMBE و CVRMSE با مخرج ``n - p`` محاسبه می‌شوند (p تعداد
    پارامترهای کالیبره‌شده)؛ میانگین مخرج، میانگین داده
    اندازه‌گیری‌شده است. میانگین اندازه‌گیری صفر یعنی شاخص‌ها
    تعریف‌نشده و ``None`` (UNKNOWN) هستند.
    """
    measured_list, simulated_list = _validated_pair(measured, simulated)
    n = len(measured_list)
    if isinstance(n_predictors, bool) or int(n_predictors) != n_predictors:
        raise ValueError("تعداد پارامترهای کالیبره‌شده (p) باید عدد صحیح باشد.")
    p = int(n_predictors)
    if p < 0 or p >= n:
        raise ValueError(f"تعداد پارامترهای کالیبره‌شده (p={p}) باید بین ۰ و n-۱ باشد.")
    dof = n - p
    errors = [s - m for m, s in zip(measured_list, simulated_list, strict=True)]
    mae = sum(abs(e) for e in errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    bias = sum(errors) / n
    mean_measured = sum(measured_list) / n
    if mean_measured == 0.0:
        nmbe_pct = None
        cvrmse_pct = None
    else:
        nmbe_pct = (sum(errors) / dof) / mean_measured * 100.0
        cvrmse_pct = math.sqrt(sum(e * e for e in errors) / dof) / mean_measured * 100.0
    return {
        "n": n,
        "n_predictors": p,
        "n_minus_p": dof,
        "mae": mae,
        "rmse": rmse,
        "bias": bias,
        "max_abs_error": max(abs(e) for e in errors),
        "mean_measured": mean_measured,
        "mean_simulated": sum(simulated_list) / n,
        "nmbe_pct": nmbe_pct,
        "cvrmse_pct": cvrmse_pct,
    }


_GUIDELINE_14_THRESHOLDS = {
    "hourly": {"nmbe_limit_pct": 10.0, "cvrmse_limit_pct": 30.0},
    "monthly": {"nmbe_limit_pct": 5.0, "cvrmse_limit_pct": 15.0},
}


def ashrae_g14_assessment(metrics: dict, period: str = "hourly") -> dict:
    """ارزیابی شاخص‌ها در برابر آستانه‌های ASHRAE Guideline 14-2014.

    آستانه‌ها (مرجع ثانویه؛ متن کامل استاندارد در این محیط در دسترس
    نیست و تأیید نهایی نسخه/جدول با کاربر است): ساعتی |NMBE| ≤ ۱۰٪ و
    CVRMSE ≤ ۳۰٪؛ ماهانه |NMBE| ≤ ۵٪ و CVRMSE ≤ ۱۵٪. اگر شاخصی
    تعریف‌نشده (None) باشد، نتیجه متناظر و compliant برابر None
    می‌شود، مگر اینکه شاخص دیگر صریحاً مردود باشد که در آن صورت
    compliant برابر False است.
    """
    key = str(period).strip().lower()
    if key not in _GUIDELINE_14_THRESHOLDS:
        raise ValueError(f"بازه نامعتبر برای Guideline 14: {period!r} (hourly/monthly)")
    limits = _GUIDELINE_14_THRESHOLDS[key]
    nmbe = metrics.get("nmbe_pct")
    cvrmse = metrics.get("cvrmse_pct")
    nmbe_within = None if nmbe is None else abs(nmbe) <= limits["nmbe_limit_pct"]
    cvrmse_within = None if cvrmse is None else cvrmse <= limits["cvrmse_limit_pct"]
    if nmbe_within is False or cvrmse_within is False:
        compliant = False
    elif nmbe_within is None or cvrmse_within is None:
        compliant = None
    else:
        compliant = True
    return {
        "period": key,
        "nmbe_pct": nmbe,
        "cvrmse_pct": cvrmse,
        "nmbe_limit_pct": limits["nmbe_limit_pct"],
        "cvrmse_limit_pct": limits["cvrmse_limit_pct"],
        "nmbe_within": nmbe_within,
        "cvrmse_within": cvrmse_within,
        "compliant": compliant,
        "evidence_level": "USER_PROVIDED_vs_SIMULATED",
    }


def temporal_split(
    count: int, validation_fraction: float = 0.2
) -> tuple[list[int], list[int]]:
    """تقسیم زمانی: بخش نخست کالیبراسیون، بخش پایانی اعتبارسنجی."""
    if count < 2:
        raise ValueError("برای تقسیم کالیبراسیون/اعتبارسنجی دست‌کم ۲ نمونه لازم است.")
    if not 0.0 < validation_fraction < 1.0:
        raise ValueError("کسر اعتبارسنجی باید بین ۰ و ۱ باشد.")
    n_validation = max(1, round(count * validation_fraction))
    if n_validation >= count:
        raise ValueError("کسر اعتبارسنجی بخش کالیبراسیون را خالی می‌کند.")
    cut = count - n_validation
    return list(range(cut)), list(range(cut, count))


def evaluate_calibration(
    measured: Sequence[float],
    simulated: Sequence[float],
    validation_fraction: float = 0.2,
    n_predictors: int = 0,
) -> dict:
    """محاسبه شاخص‌ها برای کل سری و جداگانه برای کالیبراسیون و اعتبارسنجی."""
    measured_list, simulated_list = _validated_pair(measured, simulated)
    train_idx, validation_idx = temporal_split(len(measured_list), validation_fraction)
    overall = compute_metrics(measured_list, simulated_list, n_predictors=n_predictors)
    return {
        "evidence_measured": "USER_PROVIDED",
        "evidence_simulated": "SIMULATED",
        "validation_fraction": validation_fraction,
        "n_predictors": int(n_predictors),
        "data_quality": {
            "n_common": len(measured_list),
            "measured_min": min(measured_list),
            "measured_max": max(measured_list),
            "simulated_min": min(simulated_list),
            "simulated_max": max(simulated_list),
        },
        "overall": overall,
        "ashrae_g14": {
            "hourly": ashrae_g14_assessment(overall, "hourly"),
            "monthly": ashrae_g14_assessment(overall, "monthly"),
        },
        "calibration": compute_metrics(
            [measured_list[i] for i in train_idx],
            [simulated_list[i] for i in train_idx],
            n_predictors=n_predictors,
        ),
        "validation": compute_metrics(
            [measured_list[i] for i in validation_idx],
            [simulated_list[i] for i in validation_idx],
            n_predictors=n_predictors,
        ),
    }


def pair_by_timestamp(
    measured_rows: Sequence[dict],
    simulated_rows: Sequence[dict],
    measured_value_key: str,
    simulated_value_key: str,
    time_key: str = "timestamp",
) -> tuple[list[str], list[float], list[float]]:
    """هم‌ترازسازی دو جدول بر اساس ستون زمان مشترک (اشتراک زمانی).

    هر دو جدول باید ستون time_key داشته باشند. خروجی بر اساس زمان
    مرتب شده و فقط زمان‌های مشترک در هر دو جدول نگه داشته می‌شود.
    """

    def _index(rows: Sequence[dict], value_key: str, label: str) -> dict[str, float]:
        indexed: dict[str, float] = {}
        for row in rows:
            if time_key not in row or value_key not in row:
                raise ValueError(
                    f"جدول {label} فاقد ستون «{time_key}» یا «{value_key}» است."
                )
            indexed[str(row[time_key])] = float(row[value_key])
        return indexed

    measured_index = _index(measured_rows, measured_value_key, "اندازه‌گیری")
    simulated_index = _index(simulated_rows, simulated_value_key, "شبیه‌سازی")
    common_times = sorted(set(measured_index) & set(simulated_index))
    if not common_times:
        raise ValueError("هیچ زمان مشترکی بین دو سری یافت نشد.")
    return (
        common_times,
        [measured_index[t] for t in common_times],
        [simulated_index[t] for t in common_times],
    )


def pair_by_timestamp_with_quality(
    measured_rows: Sequence[dict],
    simulated_rows: Sequence[dict],
    measured_value_key: str,
    simulated_value_key: str,
    time_key: str = "timestamp",
) -> dict:
    """هم‌ترازسازی زمانی همراه با آمار کیفیت داده حذف‌شده‌ها.

    علاوه بر سری مشترک، تعداد ردیف‌های هر جدول که زمان مشترک
    نداشتند و کنار گذاشته شدند گزارش می‌شود تا افت داده پنهان نماند.
    """
    times, measured, simulated = pair_by_timestamp(
        measured_rows,
        simulated_rows,
        measured_value_key,
        simulated_value_key,
        time_key=time_key,
    )
    return {
        "times": times,
        "measured": measured,
        "simulated": simulated,
        "n_measured_rows": len(measured_rows),
        "n_simulated_rows": len(simulated_rows),
        "n_common": len(times),
        "n_dropped_measured": len(measured_rows) - len(times),
        "n_dropped_simulated": len(simulated_rows) - len(times),
    }
