"""UI helpers extracted gradually from app.py (R9 split, behavior preserved)."""

from __future__ import annotations

from dashboard_ui.charts import (
    build_energy_comparison_figure,
    build_experiment_energy_figure,
    build_temperature_figure,
)
from dashboard_ui.helpers import (
    HOUSEHOLD_REGION_LABELS_FA,
    WEATHER_PROFILE_LABELS_FA,
    format_energy,
    metric,
    positive_or_none,
    safe_float,
)

__all__ = [
    "HOUSEHOLD_REGION_LABELS_FA",
    "WEATHER_PROFILE_LABELS_FA",
    "build_energy_comparison_figure",
    "build_experiment_energy_figure",
    "build_temperature_figure",
    "format_energy",
    "metric",
    "positive_or_none",
    "safe_float",
]
