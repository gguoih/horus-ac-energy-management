"""تحلیل عدم‌قطعیت خروجی شبیه‌سازی با روش Monte Carlo.

پارامترهای ASSUMED مدل (مانند UA اتاق یا ظرفیت حرارتی) با پهنای
فرضی مشخص نمونه‌برداری می‌شوند و شبیه‌سازی برای هر نمونه دوباره
اجرا می‌شود. خروجی‌ها SIMULATED هستند و فقط گستره ناشی از فرضیه‌های
ورودی را نشان می‌دهند؛ اندازه‌گیری واقعی یا کالیبراسیون محسوب
نمی‌شوند. وقتی توان ورودی دستگاه نامعلوم باشد، انرژی نمونه‌ها
UNKNOWN می‌ماند ولی شاخص‌های حرارتی همچنان محاسبه می‌شوند.
"""

from __future__ import annotations

import copy
import csv
import io
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from acsim.simulation import run_case

_MIN_FACTOR = 0.05


@dataclass(frozen=True)
class PerturbationSpec:
    """مشخصه یک پارامتر قابل‌نمونه‌برداری در config.

    path مسیر نقطه‌ای در دیکشنری config است (مثلاً room.ua_w_per_k).
    kind برابر relative یعنی ضرب در (1 + نویز نرمال با std برابر scale)،
    absolute یعنی جمع نویز نرمال، و uniform_relative/uniform_absolute
    یعنی نویز یکنواخت در بازه ‎[-scale, +scale]‎. کران‌های lower/upper
    اختیاری‌اند و بعد از نمونه‌برداری clamp می‌شوند.
    """

    path: str
    kind: str = "relative"
    scale: float = 0.1
    lower: float | None = None
    upper: float | None = None

    def __post_init__(self) -> None:
        if not self.path or "." not in self.path:
            raise ValueError(
                f"مسیر پارامتر باید دست‌کم دو بخش داشته باشد: {self.path!r}"
            )
        if self.kind not in (
            "relative",
            "absolute",
            "uniform_relative",
            "uniform_absolute",
        ):
            raise ValueError(f"نوع نمونه‌برداری نامعتبر است: {self.kind!r}")
        if not math.isfinite(self.scale) or self.scale <= 0:
            raise ValueError(
                f"پهنای نمونه‌برداری باید مثبت و متناهی باشد: {self.scale!r}"
            )
        for name, bound in (("lower", self.lower), ("upper", self.upper)):
            if bound is not None and not math.isfinite(bound):
                raise ValueError(f"کران {name} باید متناهی باشد: {bound!r}")
        if (
            self.lower is not None
            and self.upper is not None
            and self.lower >= self.upper
        ):
            raise ValueError("کران پایین باید کوچک‌تر از کران بالا باشد.")

    def to_dict(self) -> dict[str, Any]:
        """تبدیل به دیکشنری ساده برای گزارش."""
        return {
            "path": self.path,
            "kind": self.kind,
            "scale": self.scale,
            "lower": self.lower,
            "upper": self.upper,
            "evidence_level": "ASSUMED",
        }


DEFAULT_SPECS: tuple[PerturbationSpec, ...] = (
    PerturbationSpec("room.ua_w_per_k", "relative", 0.15),
    PerturbationSpec("room.thermal_capacity_wh_per_k", "relative", 0.15),
    PerturbationSpec("comfort.occupied_setpoint_c", "absolute", 0.5),
)


def _get_path(config: dict, path: str) -> Any:
    node: Any = config
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"مسیر پارامتر در config یافت نشد: {path}")
        node = node[part]
    return node


def _set_path(config: dict, path: str, value: float) -> None:
    parts = path.split(".")
    node: dict = config
    for part in parts[:-1]:
        node = node[part]
    node[parts[-1]] = value


def sample_config(
    base_config: dict,
    specs: list[PerturbationSpec] | tuple[PerturbationSpec, ...],
    rng: random.Random,
) -> dict:
    """یک نمونه تصادفی از config می‌سازد؛ config پایه دست‌نخورده می‌ماند."""
    sampled = copy.deepcopy(base_config)
    for spec in specs:
        current = _get_path(sampled, spec.path)
        if isinstance(current, bool) or not isinstance(current, (int, float)):
            raise TypeError(f"مقدار پارامتر {spec.path} باید عدد باشد: {current!r}")
        base_value = float(current)
        if not math.isfinite(base_value):
            raise ValueError(f"مقدار پارامتر {spec.path} نامتناهی است: {current!r}")
        if spec.kind == "relative":
            factor = 1.0 + rng.gauss(0.0, spec.scale)
            new_value = base_value * max(factor, _MIN_FACTOR)
        elif spec.kind == "uniform_relative":
            factor = 1.0 + rng.uniform(-spec.scale, spec.scale)
            new_value = base_value * max(factor, _MIN_FACTOR)
        elif spec.kind == "uniform_absolute":
            new_value = base_value + rng.uniform(-spec.scale, spec.scale)
        else:
            new_value = base_value + rng.gauss(0.0, spec.scale)
        if spec.lower is not None:
            new_value = max(new_value, spec.lower)
        if spec.upper is not None:
            new_value = min(new_value, spec.upper)
        _set_path(sampled, spec.path, float(new_value))
    return sampled


def _percentile(sorted_values: list[float], fraction: float) -> float:
    if not sorted_values:
        raise ValueError("برای محاسبه صدک، دست‌کم یک مقدار لازم است.")
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = fraction * (len(sorted_values) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[int(position)]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def summarize_samples(values: list[float | None]) -> dict[str, Any]:
    """خلاصه آماری نمونه‌ها؛ مقدار None به‌معنای UNKNOWN است."""
    valid = sorted(
        float(v) for v in values if v is not None and math.isfinite(float(v))
    )
    unknown_count = len(values) - len(valid)
    if not valid:
        return {
            "count_valid": 0,
            "count_unknown": unknown_count,
            "mean": None,
            "std": None,
            "min": None,
            "max": None,
            "p5": None,
            "median": None,
            "p50": None,
            "p95": None,
            "evidence_level": "UNKNOWN",
        }
    mean = sum(valid) / len(valid)
    variance = sum((v - mean) ** 2 for v in valid) / len(valid)
    median = _percentile(valid, 0.5)
    return {
        "count_valid": len(valid),
        "count_unknown": unknown_count,
        "mean": mean,
        "std": math.sqrt(variance),
        "min": valid[0],
        "max": valid[-1],
        "p5": _percentile(valid, 0.05),
        "median": median,
        "p50": median,
        "p95": _percentile(valid, 0.95),
        "evidence_level": "SIMULATED",
    }


def monte_carlo_energy(
    config: dict,
    *,
    ac_kind: str = "fixed_speed",
    strategy: str = "baseline",
    specs: list[PerturbationSpec] | tuple[PerturbationSpec, ...] | None = None,
    n_samples: int = 20,
    seed: int = 12345,
    weather_records: list | None = None,
    controller_type: str = "legacy",
    use_economizer: bool = False,
) -> dict[str, Any]:
    """اجرای Monte Carlo و خلاصه توزیع انرژی و شاخص‌های حرارتی.

    پهنای پیش‌فرض نمونه‌برداری‌ها ASSUMED هستند؛ برای تحلیل جدی
    باید با داده واقعی کالیبره شوند.
    """
    if isinstance(n_samples, bool) or int(n_samples) != n_samples or n_samples < 2:
        raise ValueError(f"تعداد نمونه‌ها باید صحیح و دست‌کم ۲ باشد: {n_samples!r}")
    active_specs = DEFAULT_SPECS if specs is None else tuple(specs)
    rng = random.Random(seed)  # noqa: S311 — Monte Carlo، نه کاربرد رمزنگاری
    energies: list[float | None] = []
    mean_temps: list[float | None] = []
    comfort_hours: list[float | None] = []
    samples: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for sample_index in range(int(n_samples)):
        try:
            sampled = sample_config(config, active_specs, rng)
            _, summary = run_case(
                sampled,
                ac_kind,
                strategy,
                weather_records=weather_records,
                controller_type=controller_type,
                use_economizer=use_economizer,
            )
        except Exception as exc:  # noqa: BLE001 — شکست یک نمونه نباید کل اجرا را متوقف کند
            failures.append(
                {
                    "sample": sample_index,
                    "error_type": type(exc).__name__,
                    "message": str(exc)[:300],
                }
            )
            continue
        energy = summary.get("energy_kwh")
        energy_value = float(energy) if energy is not None else None
        energies.append(energy_value)
        mean_indoor = summary.get("mean_indoor_c")
        mean_temp_value = (
            float(mean_indoor)
            if isinstance(mean_indoor, (int, float))
            and not isinstance(mean_indoor, bool)
            and math.isfinite(float(mean_indoor))
            else None
        )
        mean_temps.append(mean_temp_value)
        comfort = summary.get("occupied_total_comfort_degree_hours")
        comfort_value = float(comfort) if comfort is not None else None
        comfort_hours.append(comfort_value)
        samples.append(
            {
                "sample": sample_index,
                "energy_kwh": energy_value,
                "mean_indoor_c": mean_temp_value,
                "occupied_comfort_degree_hours": comfort_value,
            }
        )

    if not samples:
        first = failures[0]["message"] if failures else "unknown error"
        raise ValueError(
            f"همه {int(n_samples)} نمونه Monte Carlo شکست خوردند؛ نخستین خطا: {first}"
        )

    energy_summary = summarize_samples(energies)
    return {
        "n_samples": int(n_samples),
        "n_succeeded": len(samples),
        "n_failed": len(failures),
        "failures": failures,
        "seed": seed,
        "assumptions": [spec.to_dict() for spec in active_specs],
        "evidence_level": energy_summary["evidence_level"],
        "energy_kwh": energy_summary,
        "mean_indoor_c": summarize_samples(mean_temps),
        "occupied_comfort_degree_hours": summarize_samples(comfort_hours),
        "samples": samples,
        "samples_energy_kwh": energies,
    }


def monte_carlo_to_csv_text(result: dict[str, Any]) -> str:
    """تبدیل نتیجه Monte Carlo به متن CSV (هر ردیف یک نمونه موفق)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "sample",
            "energy_kwh",
            "mean_indoor_c",
            "occupied_comfort_degree_hours",
            "evidence_level",
        ]
    )
    for sample in result.get("samples", []):
        writer.writerow(
            [
                sample.get("sample"),
                "" if sample.get("energy_kwh") is None else sample.get("energy_kwh"),
                ""
                if sample.get("mean_indoor_c") is None
                else sample.get("mean_indoor_c"),
                ""
                if sample.get("occupied_comfort_degree_hours") is None
                else sample.get("occupied_comfort_degree_hours"),
                result.get("evidence_level", "UNKNOWN"),
            ]
        )
    return buffer.getvalue()


def monte_carlo_to_json_text(result: dict[str, Any]) -> str:
    """تبدیل نتیجه Monte Carlo به متن JSON با برچسب شواهد."""
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


def save_monte_carlo(
    result: dict[str, Any], csv_path: str | Path, json_path: str | Path
) -> tuple[Path, Path]:
    """ذخیره نتیجه Monte Carlo در دو فایل CSV و JSON؛ مسیرها برگردانده می‌شوند."""
    csv_target = Path(csv_path)
    json_target = Path(json_path)
    csv_target.parent.mkdir(parents=True, exist_ok=True)
    json_target.parent.mkdir(parents=True, exist_ok=True)
    csv_target.write_text(monte_carlo_to_csv_text(result), encoding="utf-8-sig")
    json_target.write_text(monte_carlo_to_json_text(result), encoding="utf-8")
    return csv_target, json_target


__all__ = [
    "DEFAULT_SPECS",
    "PerturbationSpec",
    "monte_carlo_energy",
    "monte_carlo_to_csv_text",
    "monte_carlo_to_json_text",
    "sample_config",
    "save_monte_carlo",
    "summarize_samples",
]
