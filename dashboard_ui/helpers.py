"""Small display helpers and Persian selector labels for the dashboard."""

from __future__ import annotations

from typing import Any

import streamlit as st

WEATHER_PROFILE_LABELS_FA: dict[str, str] = {
    "kashan": "کاشان",
    "tehran": "تهران (مهرآباد)",
    "ahvaz": "اهواز",
    "bandar_abbas": "بندرعباس",
    "rasht": "رشت",
    "mashhad": "مشهد",
}

HOUSEHOLD_REGION_LABELS_FA: dict[str, str] = {
    "ordinary": "عادی",
    "hot1": "منطقه گرم ۱",
    "hot2": "منطقه گرم ۲",
    "hot3": "منطقه گرم ۳",
    "hot4": "منطقه گرم ۴",
}


def metric(label: str, value: str, unit: str = "") -> None:
    st.metric(label=label, value=f"{value} {unit}".strip())


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def positive_or_none(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number < float("inf") else None


def format_energy(kwh: float) -> str:
    return f"{kwh:.3f} kWh"
