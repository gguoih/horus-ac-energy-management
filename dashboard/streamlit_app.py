"""
داشبورد 실험گاهی AC Energy Management — Streamlit

نمایش نتایج شبیه‌سازی، مقایسه استراتژی‌ها و سنجش آسایش حرارتی.
حالت اجرا: صرفاً روی localhost (برخلاف دستورالعمل HORUS).
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------- پیکربندی صفحه ----------
st.set_page_config(
    page_title="AC Energy Management Dashboard",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
CSV_PATH = RESULTS_DIR / "simulation_results.csv"
SUMMARY_PATH = RESULTS_DIR / "summary.json"


# ---------- توابع کمکی ----------
@st.cache_data
def load_results():
    """بارگذاری نتایج شبیه‌سازی از فایل‌های CSV و JSON."""
    rows = []
    summaries = []
    if CSV_PATH.exists():
        df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
        rows = df.to_dict("records")
    if SUMMARY_PATH.exists():
        summaries = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    return rows, summaries


def safe_get(summary, key, default=None):
    """دریافت امن مقدار از دیکشنری خلاصه."""
    if isinstance(summary, dict):
        return summary.get(key, default)
    return default


def temp_chart(rows_subset, label):
    """نمودار دما برای یک زیرمجموعه."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[r["time_h"] for r in rows_subset],
            y=[r["indoor_c"] for r in rows_subset],
            mode="lines",
            name="دما داخلی (°C)",
            line={"color": "#2563eb", "width": 2},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[r["time_h"] for r in rows_subset],
            y=[r["outdoor_c"] for r in rows_subset],
            mode="lines",
            name="دما خارجی (°C)",
            line={"color": "#dc2626", "width": 2, "dash": "dash"},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[r["time_h"] for r in rows_subset],
            y=[r["setpoint_c"] for r in rows_subset],
            mode="lines",
            name="نقطه quedado (°C)",
            line={"color": "#059669", "width": 2, "dash": "dot"},
        )
    )
    fig.update_layout(
        title=f"درgleich설 دما — {label}",
        xaxis_title="زمان (ساعت)",
        yaxis_title="دما (°C)",
        height=400,
        margin={"l": 40, "r": 40, "t": 40, "b": 40},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
        },
        template="plotly_white",
    )
    return fig


def power_chart(rows_subset, label):
    """نمودار توان برای یک زیرمجموعه."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[r["time_h"] for r in rows_subset],
            y=[r["power_w"] for r in rows_subset],
            mode="lines",
            name="توان ورودی (وات)",
            line={"color": "#7c3aed", "width": 2},
        )
    )
    fig.update_layout(
        title=f"توان ورودی کولر — {label}",
        xaxis_title="زمان (ساعت)",
        yaxis_title="توان (وات)",
        height=400,
        margin={"l": 40, "r": 40, "t": 40, "b": 40},
        template="plotly_white",
    )
    return fig


def energy_chart(rows_subset, label):
    """نمودار انرژی تجمعی."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[r["time_h"] for r in rows_subset],
            y=[r["energy_kwh_cumulative"] for r in rows_subset],
            mode="lines",
            name="انرژی تجمعی (kWh)",
            line={"color": "#0891b2", "width": 3},
            fill="tozeroy",
        )
    )
    fig.update_layout(
        title=f"انرژی تجمعی مصرفی — {label}",
        xaxis_title="زمان (ساعت)",
        yaxis_title="انرژی (kWh)",
        height=400,
        margin={"l": 40, "r": 40, "t": 40, "b": 40},
        template="plotly_white",
    )
    return fig


# ---------- بارگذاری داده ----------
rows, summaries = load_results()

if not rows:
    st.error("فایل نتایج شبیه‌سازی یافت نشد. ابتدا `python main.py` را اجرا کنید.")
    st.stop()

# ---------- سایدبار ----------
st.sidebar.title("❄️ AC Energy Management")
st.sidebar.caption("نمونه دیجیتال v0.1 — فقط برای شبیه‌سازی")

mode = st.sidebar.radio(
    "حالت نمایش",
    ["محور خلاصه", "نمودار مقایسه‌ای", "جزئیات سناریو"],
)

# گروه‌بندی ردیف‌ها بر اساس AC و استراتژی
from collections import defaultdict

grouped = defaultdict(list)
for r in rows:
    key = f"{r['ac_kind']} / {r['strategy']}"
    grouped[key].append(r)

ac_options = list(grouped.keys())

# ----------محور خلاصه ----------
if mode == "محور خلاصه":
    st.title("خلاصه نتایج شبیه‌سازی")

    cols = st.columns(len(summaries) if summaries else 1)
    for i, summary in enumerate(summaries):
        with cols[i]:
            st.metric(
                label=f"{safe_get(summary, 'ac_kind', 'N/A')} / {safe_get(summary, 'strategy', 'N/A')}",
                value=f"{safe_get(summary, 'energy_kwh', 0):.2f} kWh",
                delta=f"{safe_get(summary, 'mean_indoor_c', 0):.1f} °C میانگین",
            )
            st.caption(
                f"استارت کمپرسور: {safe_get(summary, 'compressor_starts', 0)} | "
                f"زمان کارکرد: {safe_get(summary, 'compressor_runtime_hours', 0):.1f} h | "
                f"جرمه آساخ: {safe_get(summary, 'occupied_total_comfort_degree_hours', 0):.2f} °C·h"
            )

    st.divider()
    st.subheader("جزییات عددی")
    if summaries:
        df_summary = pd.DataFrame(summaries)
        st.dataframe(df_summary, use_container_width=True)

# ---------- نمودار مقایسه‌ای ----------
elif mode == "نمودار مقایسه‌ای":
    st.title("نمودار مقایسه‌ای دما و توان")

    col1, col2 = st.columns(2)
    with col1:
        selected_key = st.selectbox("انتخاب سناریو", ac_options)
    with col2:
        chart_type = st.selectbox("نوع نمودار", ["دما", "توان", "انرژی تجمعی"])

    subset = grouped[selected_key]

    if chart_type == "دما":
        st.plotly_chart(temp_chart(subset, selected_key), use_container_width=True)
    elif chart_type == "توان":
        st.plotly_chart(power_chart(subset, selected_key), use_container_width=True)
    else:
        st.plotly_chart(energy_chart(subset, selected_key), use_container_width=True)

    st.divider()
    st.subheader("جدول داده‌ها")
    df_subset = pd.DataFrame(subset)
    st.dataframe(df_subset, use_container_width=True)

# ----------جزئیات سناریو ----------
else:
    st.title("جزئیات هر سناریو")

    for key in ac_options:
        with st.expander(f"{key}", expanded=False):
            subset = grouped[key]
            summary = summaries[ac_options.index(key)] if key < len(summaries) else {}

            col1, col2, col3 = st.columns(3)
            with col1:
                st.plotly_chart(temp_chart(subset, key), use_container_width=True)
            with col2:
                st.plotly_chart(power_chart(subset, key), use_container_width=True)
            with col3:
                st.plotly_chart(energy_chart(subset, key), use_container_width=True)

            st.metric("انرژی کل", f"{safe_get(summary, 'energy_kwh', 0):.2f} kWh")
            st.metric(
                "میانگین دما داخلی", f"{safe_get(summary, 'mean_indoor_c', 0):.2f} °C"
            )
            st.metric(
                "جرمه آساخ کل",
                f"{safe_get(summary, 'occupied_total_comfort_degree_hours', 0):.2f} °C·h",
            )

# ---------- پاورپی ----------
st.divider()
st.caption(
    "⚠️ این داشبورد فقط نتایج شبیه‌سازی نرم‌افزاری را نمایش می‌دهد. "
    "هیچ ادعای صرفه‌جویی واقعی در این نسخه تأیید نشده است."
)
