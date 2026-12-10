# ruff: noqa: S101
"""تست‌های پیش‌نمایش سه‌بعدی اتاق (visual3d)."""

from __future__ import annotations

import pytest

from acsim.visual3d import build_room_figure, room_volume_m3


def test_room_volume() -> None:
    assert room_volume_m3(4.0, 3.5, 2.7) == pytest.approx(37.8)


def test_room_figure_has_expected_traces() -> None:
    fig = build_room_figure(
        length_m=4.0,
        width_m=3.5,
        height_m=2.7,
        indoor_temp_c=26.4,
        setpoint_c=25.0,
        ac_on=True,
        occupants=2,
    )
    names = [trace.name for trace in fig.data]
    assert "کف اتاق" in names
    assert "پنجره" in names
    assert "کولر روشن (نمایشی)" in names
    assert "ساکن 1" in names
    assert "ساکن 2" in names
    assert "حسگر دما" in names
    assert "26.4" in fig.layout.title.text
    assert "SIMULATED" in str(fig.data[-1].text)


def test_room_figure_ac_off_color() -> None:
    fig_on = build_room_figure(ac_on=True)
    fig_off = build_room_figure(ac_on=False)
    on_trace = next(t for t in fig_on.data if t.name and "کولر" in t.name)
    off_trace = next(t for t in fig_off.data if t.name and "کولر" in t.name)
    assert on_trace.color == "#22c55e"
    assert off_trace.color == "#64748b"


@pytest.mark.parametrize(
    ("length", "width", "height"),
    [(0.0, 3.5, 2.7), (4.0, -1.0, 2.7), (4.0, 3.5, 0.0), (float("inf"), 3.5, 2.7)],
)
def test_room_figure_rejects_invalid_dimensions(
    length: float, width: float, height: float
) -> None:
    with pytest.raises(ValueError, match="بُعد"):
        build_room_figure(length_m=length, width_m=width, height_m=height)


def test_room_figure_rejects_fractional_occupants() -> None:
    with pytest.raises(ValueError, match="ساکنان"):
        build_room_figure(occupants=1.5)  # type: ignore[arg-type]
