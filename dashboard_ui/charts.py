"""Plotly figure builders for dashboard pages (extracted from app.py in R9)."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go


def _column(df: pd.DataFrame, name: str) -> pd.Series:
    values = df.get(name)
    return pd.Series([], dtype=object) if values is None else values


def build_energy_comparison_figure(df_sum: pd.DataFrame) -> Any:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=_column(df_sum, "ac_kind").astype(str)
            + " / "
            + _column(df_sum, "strategy").astype(str),
            y=_column(df_sum, "energy_kwh"),
            name="مصرف انرژی (kWh)",
            marker_color="#2563eb",
        )
    )
    fig.update_layout(
        title="مقایسه مصرف انرژی بین سناریوها",
        xaxis_title="سناریو",
        yaxis_title="انرژی (kWh)",
        height=400,
        template="plotly_white",
    )
    return fig


def build_experiment_energy_figure(df_exp: pd.DataFrame, title: str) -> Any:
    fig_bar = go.Figure(
        data=[go.Bar(x=df_exp["label"], y=df_exp["energy_kwh"], name="انرژی")]
    )
    fig_bar.update_layout(title=f"{title} — انرژی (SIMULATED)", yaxis_title="kWh")
    return fig_bar


def build_temperature_figure(df_last: pd.DataFrame) -> Any:
    fig_line = go.Figure()
    fig_line.add_trace(
        go.Scatter(
            x=df_last["time_h"],
            y=df_last["indoor_c"],
            mode="lines+markers",
            name="دمای داخل",
        )
    )
    fig_line.add_trace(
        go.Scatter(
            x=df_last["time_h"],
            y=df_last["setpoint_c"],
            mode="lines",
            name="ست‌پوینت",
        )
    )
    fig_line.update_layout(
        title="دمای داخل در آخرین اجرا (SIMULATED)",
        xaxis_title="زمان (ساعت)",
        yaxis_title="°C",
    )
    return fig_line
