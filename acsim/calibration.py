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


def compute_metrics(measured: Sequence[float], simulated: Sequence[float]) -> dict:
    """شاخص‌های خطای شبیه‌سازی نسبت به اندازه‌گیری.

    خطا به‌صورت simulated − measured تعریف می‌شود؛ bias مثبت یعنی
    مدل به‌طور متوسط دما را بالاتر از واقعیت پیش‌بینی می‌کند.
    """
    measured_list, simulated_list = _validated_pair(measured, simulated)
    errors = [s - m for m, s in zip(measured_list, simulated_list, strict=True)]
    n = len(errors)
    mae = sum(abs(e) for e in errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    bias = sum(errors) / n
    return {
        "n": n,
        "mae": mae,
        "rmse": rmse,
        "bias": bias,
        "max_abs_error": max(abs(e) for e in errors),
        "mean_measured": sum(measured_list) / n,
        "mean_simulated": sum(simulated_list) / n,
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
) -> dict:
    """محاسبه شاخص‌ها برای کل سری و جداگانه برای کالیبراسیون و اعتبارسنجی."""
    measured_list, simulated_list = _validated_pair(measured, simulated)
    train_idx, validation_idx = temporal_split(len(measured_list), validation_fraction)
    return {
        "evidence_measured": "USER_PROVIDED",
        "evidence_simulated": "SIMULATED",
        "validation_fraction": validation_fraction,
        "overall": compute_metrics(measured_list, simulated_list),
        "calibration": compute_metrics(
            [measured_list[i] for i in train_idx],
            [simulated_list[i] for i in train_idx],
        ),
        "validation": compute_metrics(
            [measured_list[i] for i in validation_idx],
            [simulated_list[i] for i in validation_idx],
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
