# ruff: noqa: S101
"""تست ساخت PDF گزارش آزمایشگاه (بدون وابستگی جدید)."""

from __future__ import annotations

from acsim.lab_pdf import build_lab_pdf_bytes


def _sample_experiments() -> dict:
    return {
        "مقایسه کنترلرها": [
            {
                "label": "legacy",
                "energy_kwh": 6.33,
                "mean_indoor_c": 29.28,
                "occupied_overtemp_degree_hours": 12.0,
            },
            {
                "label": "mpc",
                "energy_kwh": None,
                "mean_indoor_c": 28.0,
                "occupied_overtemp_degree_hours": 9.0,
            },
        ]
    }


def test_build_pdf_with_experiments_and_rows():
    pdf = build_lab_pdf_bytes(
        state={
            "duration_hours": 6.0,
            "dt_minutes": 15.0,
            "initial_indoor_c": 31.0,
            "ua_w_per_k": 180.0,
            "cooling_capacity_w": 7034.0,
            "input_power_w": 1600.0,
            "occupied_setpoint_c": 25.0,
            "tariff_per_kwh": 0.0,
        },
        experiments=_sample_experiments(),
        last_rows=[
            {"time_h": 0.0, "indoor_c": 31.0},
            {"time_h": 1.0, "indoor_c": 29.0},
        ],
    )
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 2000


def test_build_pdf_without_experiments_still_valid():
    pdf = build_lab_pdf_bytes(state={}, experiments={})
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500
