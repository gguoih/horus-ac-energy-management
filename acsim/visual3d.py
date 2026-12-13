"""پیش‌نمایش سه‌بعدی اتاق مدل ۱R1C با Plotly.

این ماژول فقط هندسه اتاق، واحد داخلی کولر، پنجره، میز، ساکنان و
نقطه حسگر را برای نمایش در داشبورد می‌سازد. هیچ ادعای اندازه‌گیری
یا صحت‌سنجی فیزیکی ندارد؛ ابعاد ورودی از تنظیمات کاربر/شبیه‌سازی
می‌آیند و دمای نمایش‌داده‌شده فقط برچسب نمایشی (SIMULATED) است.
مدل‌سازی با مش‌های ساده Plotly انجام می‌شود تا وابستگی خارجی
جدید یا دانلود مدل سه‌بعدی لازم نباشد.
"""

from __future__ import annotations

import math
from typing import Any

import plotly.graph_objects as go

_FLOOR_COLOR = "#94a3b8"
_WALL_COLOR = "#cbd5e1"
_WALL_SIDE_COLOR = "#e2e8f0"
_WINDOW_COLOR = "#38bdf8"
_AC_ON_COLOR = "#22c55e"
_AC_OFF_COLOR = "#64748b"
_TABLE_COLOR = "#b45309"
_PERSON_COLOR = "#818cf8"
_SENSOR_COLOR = "#ef4444"


def _validate_dimension(name: str, value: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"بُعد «{name}» باید عدد باشد: {value!r}") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"بُعد «{name}» باید عددی مثبت و متناهی باشد: {value!r}")
    return number


def _validate_optional_temp(name: str, value: float | None) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"«{name}» باید عدد باشد: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"«{name}» باید متناهی باشد: {value!r}")
    return number


def room_volume_m3(length_m: float, width_m: float, height_m: float) -> float:
    """حجم اتاق را برحسب متر مکعب برمی‌گرداند."""
    length = _validate_dimension("length_m", length_m)
    width = _validate_dimension("width_m", width_m)
    height = _validate_dimension("height_m", height_m)
    return length * width * height


def _cuboid(
    *,
    x_range: tuple[float, float],
    y_range: tuple[float, float],
    z_range: tuple[float, float],
    color: str,
    opacity: float,
    name: str,
) -> go.Mesh3d:
    x0, x1 = x_range
    y0, y1 = y_range
    z0, z1 = z_range
    x = [x0, x1, x1, x0, x0, x1, x1, x0]
    y = [y0, y0, y1, y1, y0, y0, y1, y1]
    z = [z0, z0, z0, z0, z1, z1, z1, z1]
    i = [0, 0, 4, 0, 2, 6, 0, 1, 2, 4, 0, 3]
    j = [1, 3, 6, 4, 3, 7, 1, 5, 6, 5, 3, 7]
    k = [2, 2, 5, 1, 1, 4, 2, 2, 7, 6, 3, 7]
    return go.Mesh3d(
        x=x,
        y=y,
        z=z,
        i=i,
        j=j,
        k=k,
        color=color,
        opacity=opacity,
        flatshading=True,
        name=name,
        showlegend=True,
        hoverinfo="name",
    )


def build_room_figure(
    *,
    length_m: float = 4.0,
    width_m: float = 3.5,
    height_m: float = 2.7,
    indoor_temp_c: float | None = None,
    setpoint_c: float | None = None,
    ac_on: bool = False,
    occupants: int = 0,
    window_open_fraction: float = 0.0,
    floor_level: int = 0,
    outdoor_canopy: bool = False,
    sun_azimuth_deg: float = 180.0,
    sun_elevation_deg: float = 45.0,
) -> go.Figure:
    """شکل سه‌بعدی ساده اتاق را با Plotly می‌سازد.

    محور x در راستای طول، محور y در راستای عرض و محور z رو به بالا
    است. دو دیوار (پشت و چپ) توپر و دو دیوار دیگر فقط به‌صورت لبه/دیوار
    کوتاه رسم می‌شوند تا داخل اتاق دیده شود. واحد داخلی کولر روی دیوار
    پشت در ارتفاع بالا قرار می‌گیرد. رنگ سبز یعنی ac_on=True و خاکستری
    یعنی خاموش؛ این فقط وضعیت نمایشی ورودی است، نه اندازه‌گیری.
    """
    length = _validate_dimension("length_m", length_m)
    width = _validate_dimension("width_m", width_m)
    height = _validate_dimension("height_m", height_m)
    indoor_temp = _validate_optional_temp("indoor_temp_c", indoor_temp_c)
    setpoint = _validate_optional_temp("setpoint_c", setpoint_c)
    if isinstance(occupants, bool) or int(occupants) != occupants or occupants < 0:
        raise ValueError(f"تعداد ساکنان باید عدد صحیح نامنفی باشد: {occupants!r}")
    occupant_count = int(occupants)
    open_frac = float(window_open_fraction)
    if not math.isfinite(open_frac) or not 0.0 <= open_frac <= 1.0:
        raise ValueError("window_open_fraction باید بین ۰ و ۱ باشد.")
    if (
        isinstance(floor_level, bool)
        or int(floor_level) != floor_level
        or floor_level < 0
    ):
        raise ValueError(f"floor_level باید عدد صحیح نامنفی باشد: {floor_level!r}")
    ghost_floors = min(5, int(floor_level))
    sun_az = _validate_optional_temp("sun_azimuth_deg", sun_azimuth_deg)
    sun_el = _validate_optional_temp("sun_elevation_deg", sun_elevation_deg)
    if sun_az is None or not 0.0 <= sun_az <= 360.0:
        raise ValueError("sun_azimuth_deg باید بین ۰ و ۳۶۰ باشد.")
    if sun_el is None or not 0.0 <= sun_el <= 90.0:
        raise ValueError("sun_elevation_deg باید بین ۰ و ۹۰ باشد.")

    wall_t = 0.08
    traces: list[Any] = []

    traces.append(
        _cuboid(
            x_range=(-wall_t, length + wall_t),
            y_range=(-wall_t, width + wall_t),
            z_range=(-0.12, 0.0),
            color=_FLOOR_COLOR,
            opacity=0.95,
            name="کف اتاق",
        )
    )
    traces.append(
        _cuboid(
            x_range=(0.0, length),
            y_range=(width, width + wall_t),
            z_range=(0.0, height),
            color=_WALL_COLOR,
            opacity=0.9,
            name="دیوار پشت",
        )
    )
    traces.append(
        _cuboid(
            x_range=(0.0, wall_t),
            y_range=(0.0, width),
            z_range=(0.0, height),
            color=_WALL_SIDE_COLOR,
            opacity=0.9,
            name="دیوار چپ",
        )
    )
    traces.append(
        _cuboid(
            x_range=(length - wall_t, length),
            y_range=(0.0, width),
            z_range=(0.0, min(0.9, height * 0.35)),
            color=_WALL_SIDE_COLOR,
            opacity=0.55,
            name="دیوار راست (نیمه)",
        )
    )
    traces.append(
        _cuboid(
            x_range=(0.0, length),
            y_range=(0.0, wall_t),
            z_range=(0.0, min(0.9, height * 0.35)),
            color=_WALL_SIDE_COLOR,
            opacity=0.55,
            name="دیوار جلو (نیمه)",
        )
    )

    win_x0 = length * 0.55
    win_x1 = length * 0.88
    win_z0 = height * 0.38
    win_z1 = height * 0.78
    traces.append(
        _cuboid(
            x_range=(win_x0, win_x1),
            y_range=(
                width + wall_t + open_frac * 0.3,
                width + wall_t + 0.02 + open_frac * 0.3,
            ),
            z_range=(win_z0, win_z1),
            color=_WINDOW_COLOR,
            opacity=0.65 - 0.4 * open_frac,
            name="پنجره" if open_frac == 0 else f"پنجره (بازشدن {open_frac:.0%})",
        )
    )

    # یونیت خارجی پشت دیوار پنجره + سایبان اختیاری (V5)
    traces.append(
        _cuboid(
            x_range=(length * 0.18, length * 0.18 + 0.85),
            y_range=(width + wall_t + 0.45, width + wall_t + 0.8),
            z_range=(0.1, 0.72),
            color=_AC_ON_COLOR if ac_on else _AC_OFF_COLOR,
            opacity=0.95,
            name="یونیت خارجی (نمایشی)",
        )
    )
    if outdoor_canopy:
        traces.append(
            _cuboid(
                x_range=(length * 0.18 - 0.08, length * 0.18 + 0.93),
                y_range=(width + wall_t + 0.35, width + wall_t + 0.95),
                z_range=(0.82, 0.87),
                color="#475569",
                opacity=0.95,
                name="سایبان یونیت خارجی",
            )
        )
    for ghost_idx in range(1, ghost_floors + 1):
        traces.append(
            _cuboid(
                x_range=(-wall_t, length + wall_t),
                y_range=(-wall_t, width + wall_t),
                z_range=(-ghost_idx * height - 0.12, -ghost_idx * height),
                color=_WALL_SIDE_COLOR,
                opacity=0.25,
                name=f"طبقه زیرین {ghost_idx} (نمایشی)",
            )
        )
    _sun_r = max(length, width) * 1.7
    _sun_az_r = math.radians(sun_az)
    _sun_el_r = math.radians(sun_el)
    _sun_x = length / 2 + _sun_r * math.cos(_sun_el_r) * math.sin(_sun_az_r)
    _sun_y = width / 2 - _sun_r * math.cos(_sun_el_r) * math.cos(_sun_az_r)
    _sun_z = max(0.3, _sun_r * math.sin(_sun_el_r))
    traces.append(
        _cuboid(
            x_range=(_sun_x - 0.18, _sun_x + 0.18),
            y_range=(_sun_y - 0.18, _sun_y + 0.18),
            z_range=(_sun_z - 0.18, _sun_z + 0.18),
            color="#f59e0b",
            opacity=0.95,
            name="خورشید (نمایشی)",
        )
    )

    ac_depth = min(0.28, width * 0.12)
    ac_x0 = length * 0.08
    ac_x1 = min(length * 0.42, ac_x0 + 1.1)
    ac_z1 = height - 0.08
    ac_z0 = max(0.0, ac_z1 - 0.38)
    traces.append(
        _cuboid(
            x_range=(ac_x0, ac_x1),
            y_range=(width - ac_depth, width),
            z_range=(ac_z0, ac_z1),
            color=_AC_ON_COLOR if ac_on else _AC_OFF_COLOR,
            opacity=0.95,
            name="کولر روشن (نمایشی)" if ac_on else "کولر خاموش (نمایشی)",
        )
    )

    table_cx = length * 0.5
    table_cy = width * 0.45
    table_dx = min(1.4, length * 0.35)
    table_dy = min(0.9, width * 0.3)
    traces.append(
        _cuboid(
            x_range=(table_cx - table_dx / 2, table_cx + table_dx / 2),
            y_range=(table_cy - table_dy / 2, table_cy + table_dy / 2),
            z_range=(0.0, 0.75),
            color=_TABLE_COLOR,
            opacity=0.9,
            name="میز",
        )
    )

    for idx in range(occupant_count):
        person_x = table_cx + (0.45 if idx % 2 == 0 else -0.45)
        person_y = table_cy + (table_dy / 2 + 0.3 if idx < 2 else -(table_dy / 2 + 0.3))
        traces.append(
            _cuboid(
                x_range=(person_x - 0.18, person_x + 0.18),
                y_range=(person_y - 0.15, person_y + 0.15),
                z_range=(0.0, 1.15),
                color=_PERSON_COLOR,
                opacity=0.9,
                name=f"ساکن {idx + 1}",
            )
        )

    sensor_text = "حسگر دما"
    if indoor_temp is not None:
        sensor_text += f": {indoor_temp:.1f} °C (SIMULATED)"
    traces.append(
        go.Scatter3d(
            x=[table_cx],
            y=[table_cy],
            z=[min(1.5, height * 0.55)],
            mode="markers+text",
            text=[sensor_text],
            textposition="top center",
            marker={"size": 7, "color": _SENSOR_COLOR},
            name="حسگر دما",
            hoverinfo="text",
        )
    )

    title_parts = [
        f"اتاق {length:g}×{width:g}×{height:g} m",
        f"حجم {length * width * height:.1f} m³",
    ]
    if indoor_temp is not None:
        title_parts.append(f"داخل {indoor_temp:.1f} °C")
    if setpoint is not None:
        title_parts.append(f"نقطه تنظیم {setpoint:.1f} °C")
    title_parts.append("کولر روشن" if ac_on else "کولر خاموش")

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=" — ".join(title_parts),
        template="plotly_white",
        height=520,
        margin={"l": 0, "r": 0, "t": 60, "b": 0},
        scene={
            "xaxis": {
                "title": "طول (m)",
                "range": [-0.3, length + 0.3],
                "zeroline": False,
            },
            "yaxis": {
                "title": "عرض (m)",
                "range": [-0.3, width + 0.3],
                "zeroline": False,
            },
            "zaxis": {
                "title": "ارتفاع (m)",
                "range": [0.0, height + 0.2],
                "zeroline": False,
            },
            "aspectmode": "manual",
            "aspectratio": {"x": length, "y": width, "z": height},
            "camera": {"eye": {"x": 1.6, "y": -1.6, "z": 1.1}},
        },
        legend={"orientation": "h", "y": -0.08},
    )
    return fig


__all__ = ["build_room_figure", "room_volume_m3"]
