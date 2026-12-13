"""
برنامه کاربری HORUS AC Energy Management — فاز ۱ (رابط کاربری اولیه)

قابلیت‌ها:
- داشبورد اصلی (نمای کلی پروژه، واحدهای کولر ثبت‌شده، آخرین شبیه‌سازی، کیفیت داده، مصرف انرژی، مقایسه مبنا و بهینه‌سازی شده، هشدارها و وضعیت اعتبارسنجی)
- ثبت دستگاه کولر (Device Registry) با سازنده، مدل، ظرفیت، قدرت rated، ولتاژ، فرکانس، نوع کمپرسور، پروتکل IR، منبع ثبوت، سطح اعتماد
- ورودی داده واقعی (CSV/XLSX/JSON) با پیش‌نمایش، نگاشت ستون‌ها، اعتبارسنجی واحدها، timestamp، گزارش مفقود، تشخیص تکراری، گزارش خطا، حفظ فایل اصلی
- فضای کار شبیه‌سازی (انتخاب دستگاه، آب‌هوایی، تنظیمات اتاق، سناریو مبنا و بهینه‌سازی، دکمه اجرا، نتایج و نمودارها)
- گزارشات (انرژی، قدرت، دما، رطوبت، زمان کار، آسایش، تخمین صرفه‌جویی، عدم قطعیت، کیفیت داده)

زبان: فارسی (عملی)
پلتفرم: Streamlit (محلی، ویندوز)
"""

from __future__ import annotations

import copy
import json
import math
import sys
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ----- ماژول‌های پروژه -----
try:
    from acsim.calibration import evaluate_calibration, pair_by_timestamp
    from acsim.canonical import DeviceRecord, SimulationScenario, validate_device_dict
    from acsim.device_preset import find_record as find_device_preset
    from acsim.device_preset import load_device_records
    from acsim.device_preset import preset_id as device_preset_id
    from acsim.device_preset import preset_label as device_preset_label
    from acsim.device_preset import preset_updates as device_preset_updates
    from acsim.electrical import load_summary as electrical_load_summary
    from acsim.lab_pdf import build_lab_pdf_bytes
    from acsim.lab_state import LabState
    from acsim.live_report import read_status
    from acsim.simulation import compare_summaries, run_all, run_case
    from acsim.solar import clearsky_irradiance, solar_position
    from acsim.tariff import (
        IRAN_1405_SUPPLY_COST_IRR_PER_KWH,
        household_tariff_1405,
    )
    from acsim.thermal_flows import steady_state_indoor_c
    from acsim.uncertainty import (
        DEFAULT_SPECS,
        monte_carlo_energy,
        monte_carlo_to_csv_text,
        monte_carlo_to_json_text,
    )
    from acsim.visual3d import build_room_figure
    from acsim.weather import (
        load_weather_by_profile,
        load_weather_csv,
    )
    from acsim.weather.csv_weather import CsvWeatherRecord
    from dashboard_ui.lab_helpers import EPW_LAB_START_INDEX
    from dashboard_ui.lab_helpers import lab_experiment_row as _lab_experiment_row
    from dashboard_ui.lab_helpers import lab_run_cost as _lab_run_cost
    from dashboard_ui.lab_helpers import lab_weather_records as _lab_weather_records
    from dashboard_ui.lab_helpers import load_profile_records as _load_profile_records

    ACSIM_AVAILABLE = True
    ACSIM_IMPORT_ERROR = ""
except Exception as exc:  # noqa: BLE001 — acsim missing/broken: fail loudly at display layer
    # No None-stubs: guarded pages check ACSIM_AVAILABLE and show
    # ACSIM_IMPORT_ERROR; any unguarded use raises NameError naming the
    # missing acsim symbol instead of a misleading NoneType call.
    ACSIM_AVAILABLE = False
    ACSIM_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

from dashboard_ui.charts import (
    build_energy_comparison_figure,
    build_experiment_energy_figure,
    build_temperature_figure,
)
from dashboard_ui.helpers import (
    HOUSEHOLD_REGION_LABELS_FA,
    WEATHER_PROFILE_LABELS_FA,
)
from dashboard_ui.helpers import metric as _metric
from dashboard_ui.helpers import positive_or_none as _positive_or_none
from dashboard_ui.helpers import safe_float as _safe_float

# ----- مسیرها -----
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DEVICES_PATH = DATA_DIR / "devices.json"
IMPORTED_DIR = DATA_DIR / "imported"
SCENARIOS_DIR = DATA_DIR / "scenarios"
RESULTS_DIR = PROJECT_ROOT / "results"
COMPAT_DB_PATH = PROJECT_ROOT / "compatibility" / "compatibility_database.json"
DEVICE_DB_PATH = PROJECT_ROOT / "compatibility" / "device_database.json"
CONFIG_PATH = PROJECT_ROOT / "config.json"

for _d in (DATA_DIR, IMPORTED_DIR, SCENARIOS_DIR, RESULTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ----- تنظیمات صفحه -----
st.set_page_config(
    page_title="ماژول شبیه‌سازی‌شده علیرضا دستمالبافی | HORUS AC Energy Management",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

_THEME_DAY = {
    "bg": "#F2DFBA",
    "secondary": "#E7CF9F",
    "card": "#FAEECB",
    "text": "#17233B",
    "muted": "#43506B",
    "accent": "#0F766E",
    "accent2": "#9A3412",
    "border": "#C8A96A",
    "input_bg": "#FBF3DC",
}

_THEME_NIGHT = {
    "bg": "#1E1B4B",
    "secondary": "#27235E",
    "card": "#2D2A66",
    "text": "#F7EDD8",
    "muted": "#C7CBF5",
    "accent": "#7DD3C0",
    "accent2": "#FBBF24",
    "border": "#4C46A3",
    "input_bg": "#25215A",
}

st.session_state.setdefault("theme_mode", "☀️ روز")
_palette = _THEME_NIGHT if st.session_state["theme_mode"] == "🌙 شب" else _THEME_DAY

st.markdown(
    f"""
    <style>
    html, body, [class*="css"] {{
        font-family: Tahoma, "Segoe UI", "Vazirmatn", sans-serif;
    }}
    .stApp {{
        background: {_palette["bg"]};
        color: {_palette["text"]};
        font-size: 1.06rem;
    }}
    [data-testid="stSidebar"] {{
        background: {_palette["secondary"]};
        color: {_palette["text"]};
    }}
    h1, h2, h3 {{ color: {_palette["accent"]}; font-weight: 700; }}
    p, li, label {{ color: {_palette["text"]}; }}
    .stCaption, [data-testid="stCaptionContainer"] p {{ color: {_palette["muted"]}; }}
    .stMetric {{
        background: {_palette["card"]};
        border: 1px solid {_palette["border"]};
        border-radius: 12px;
        padding: 10px 14px;
    }}
    [data-testid="stMetricValue"] {{ color: {_palette["accent2"]}; font-weight: 700; }}
    [data-testid="stMetricLabel"] p {{ color: {_palette["muted"]}; }}
    input, textarea, select {{
        background: {_palette["input_bg"]} !important;
        color: {_palette["text"]} !important;
        border: 1px solid {_palette["border"]} !important;
    }}
    .stButton > button {{
        background: {_palette["card"]};
        color: {_palette["text"]};
        border: 1px solid {_palette["border"]};
        border-radius: 10px;
        font-weight: 600;
    }}
    .stButton > button[kind="primary"] {{
        background: {_palette["accent2"]};
        color: {_palette["bg"]};
        border: 1px solid {_palette["accent2"]};
    }}
    .stDownloadButton > button {{
        background: {_palette["secondary"]};
        color: {_palette["text"]};
        border: 1px solid {_palette["border"]};
        border-radius: 10px;
        font-weight: 600;
    }}
    a {{ color: {_palette["accent2"]}; }}
    hr {{ border-color: {_palette["border"]}; }}
    .horus-banner {{
        background: linear-gradient(90deg, {_palette["accent"]}, {_palette["accent2"]});
        color: {_palette["bg"]};
        border-radius: 14px;
        padding: 14px 20px;
        margin-bottom: 14px;
        text-align: center;
    }}
    .horus-banner-title {{ font-size: 1.55rem; font-weight: 800; }}
    .horus-banner-sub {{ font-size: 0.92rem; opacity: 0.92; }}
    .stApp {{ font-size: 1.28rem; line-height: 1.65; }}
    [data-testid="stSidebar"] {{ font-size: 1.22rem; }}
    h1 {{ font-size: 2.15rem; }}
    h2 {{ font-size: 1.75rem; }}
    h3 {{ font-size: 1.4rem; }}
    p, li, label {{ font-size: 1.18rem; }}
    input, textarea, select {{ font-size: 1.15rem !important; }}
    .stButton > button, .stDownloadButton > button {{
        font-size: 1.15rem;
        padding: 0.55rem 1.1rem;
    }}
    [data-testid="stMetricValue"] {{ font-size: 2.1rem; }}
    [data-testid="stMetricLabel"] p {{ font-size: 1.1rem; }}
    .horus-banner-title {{ font-size: 1.95rem; }}
    .horus-banner-sub {{ font-size: 1.08rem; }}
    [data-testid="stCaptionContainer"] p {{ font-size: 1.02rem; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def _load_devices() -> list[dict[str, Any]]:
    """بارگذاری فهرست دستگاه‌ها از device_database.json، compatibility_database.json و فایل کاربری."""
    devices: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    if DEVICE_DB_PATH.exists():
        try:
            device_db = json.loads(DEVICE_DB_PATH.read_text(encoding="utf-8"))
            for record in device_db.get("device_records", []):
                if DeviceRecord is not None:
                    try:
                        canonical = DeviceRecord.from_dict(record)
                        record = canonical.to_dict()
                        key = canonical.dedup_key
                    except (ValueError, TypeError):
                        continue
                else:
                    key = (
                        str(record.get("manufacturer", "")).strip().lower(),
                        str(record.get("model", "")).strip().lower(),
                    )
                record = dict(record)
                record.setdefault(
                    "evidence_source",
                    record.get("source_identity") or record.get("source_url") or "",
                )
                record.setdefault("origin", "device_database.json")
                devices.append(record)
                seen_keys.add(key)
        except Exception:  # noqa: BLE001, S110
            pass

    if COMPAT_DB_PATH.exists():
        try:
            db = json.loads(COMPAT_DB_PATH.read_text(encoding="utf-8"))
            for brand, info in db.get("brands", {}).items():
                for model in info.get("models", []):
                    key = (str(brand).strip().lower(), str(model).strip().lower())
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    devices.append(
                        {
                            "manufacturer": brand,
                            "model": model,
                            "capacity_btu": None,
                            "rated_cooling_capacity_w": None,
                            "rated_input_power_w": None,
                            "voltage_v": 220.0,
                            "frequency_hz": 50.0,
                            "ac_type": "inverter"
                            if info.get("types") and "inverter" in info.get("types", [])
                            else "fixed_speed",
                            "compressor_type": "ASSUMED",
                            "pcb_id": None,
                            "protocol": (info.get("remote_protocols") or [None])[0],
                            "evidence_source": (info.get("source") or ""),
                            "confidence": info.get("confidence_level", "ASSUMED"),
                            "origin": "compatibility_database.json",
                            "created_at": datetime.now(UTC).isoformat(),
                        }
                    )
        except Exception:  # noqa: BLE001, S110
            pass
    if DEVICES_PATH.exists():
        try:
            user_devices = json.loads(DEVICES_PATH.read_text(encoding="utf-8"))
            devices.extend(user_devices)
        except Exception:  # noqa: BLE001, S110
            pass
    return devices


# ----- حالت پیش‌فرض session -----
if "devices" not in st.session_state:
    st.session_state.devices = _load_devices()
if "imported_datasets" not in st.session_state:
    st.session_state.imported_datasets = {}
if "simulation_results" not in st.session_state:
    st.session_state.simulation_results = None
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "داشبورد"


# =====================================================================
# ابزار کمکی
# =====================================================================


def _save_devices(devices: list[dict[str, Any]]) -> None:
    DEVICES_PATH.write_text(
        json.dumps(devices, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    st.session_state.devices = devices


# =====================================================================
# صفحه: داشبورد اصلی
# =====================================================================
def page_dashboard() -> None:
    st.title("❄️ داشبورد اصلی — HORUS AC Energy Management")
    st.caption(
        "نمایش کلی پروژه، واحدهای کولر ثبت‌شده، آخرین شبیه‌سازی، کیفیت داده، "
        "مصرف انرژی، مقایسه مبنا و بهینه‌سازی شده، هشدارها و وضعیت اعتبارسنجی."
    )

    _status = read_status(PROJECT_ROOT) if read_status is not None else None
    if _status:
        st.subheader("🏗️ وضعیت اجرای زنده پروژه")
        sc1, sc2, sc3, sc4 = st.columns(4)
        with sc1:
            _metric("فاز فعلی", str(_status.get("current_phase", "—")))
        with sc2:
            _metric("پیشرفت کلی", f"{_status.get('overall_percent', '—')}%")
        with sc3:
            _metric("وضعیت شبیه‌سازی", str(_status.get("simulation_state", "—")))
        with sc4:
            _metric("آخرین به‌روزرسانی", str(_status.get("last_update", "—")))
        st.caption(
            f"منبع داده فعال: {_status.get('active_data_source', 'UNKNOWN')} • "
            f"اعتماد مدل: {_status.get('model_confidence', 'UNKNOWN')}"
        )
        for _warn in _status.get("warnings") or []:
            st.warning(str(_warn))
        for _block in _status.get("blockers") or []:
            st.error(f"بلاکر: {_block}")
    else:
        st.info("هنوز داده‌ای برای وضعیت اجرای زنده ثبت نشده است (INSUFFICIENT DATA).")

    devices = st.session_state.devices
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        _metric("واحد کولر ثبت‌شده", len(devices), "واحد")
    with col2:
        imported_count = len(st.session_state.imported_datasets)
        _metric("داست داده‌های واردشده", imported_count, "فایل")
    with col3:
        has_sim = st.session_state.simulation_results is not None
        _metric("شبیه‌سازی انجام‌شده", "بله" if has_sim else "خیر", "")
    with col4:
        results_count = len(list(RESULTS_DIR.glob("*.csv"))) + len(
            list(RESULTS_DIR.glob("*.json"))
        )
        _metric("فایل نتایج", results_count, "فایل")

    st.divider()

    # ---- ultimi simulated results ----
    st.subheader("آخرین نتایج شبیه‌سازی")
    if st.session_state.simulation_results is not None:
        summaries = st.session_state.simulation_results
        if summaries:
            df_sum = pd.DataFrame(summaries)
            show_cols = [
                c
                for c in [
                    "ac_kind",
                    "strategy",
                    "energy_kwh",
                    "eco_energy_kwh",
                    "mean_indoor_c",
                    "compressor_runtime_hours",
                ]
                if c in df_sum.columns
            ]
            st.dataframe(df_sum[show_cols], use_container_width=True)

            # مقایسه مبنا و بهینه‌سازی شده
            st.subheader("مقایسه مبنا و بهینه‌سازی شده (انرژی kWh)")
            if len(df_sum) >= 2:
                fig = go.Figure()
                fig.add_trace(
                    go.Bar(
                        x=df_sum.get("ac_kind", pd.Series([])).astype(str)
                        + " / "
                        + df_sum.get("strategy", pd.Series([])).astype(str),
                        y=df_sum.get("energy_kwh", pd.Series([])),
                        name="مصرف انرژی (kWh)",
                        marker_color="#2563eb",
                    )
                )
                fig.update_layout(
                    xaxis_title="سناریو",
                    yaxis_title="انرژی (kWh)",
                    height=400,
                    template="plotly_white",
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("هیچ نتیجه شبیه‌سازی ثبت نشده است.")
    else:
        st.info(
            "هنوز شبیه‌سازی اجرا نشده است. به صفحهٔ «شبیه‌سازی» بروید و یک اجرا انجام دهید."
        )

    st.divider()

    # ---- هشدارها و وضعیت اعتبارسنجی ----
    st.subheader("هشدارها و وضعیت اعتبارسنجی")
    warnings: list[str] = []
    if not devices:
        warnings.append(
            "هیچ واحد کولری ثبت نشده است. ابتدا یک دستگاه را در صفحهٔ «ثبت دستگاه» اضافه کنید."
        )
    if not st.session_state.imported_datasets:
        warnings.append(
            "هیچ داده واقعی وارد نشده است. داده‌ها را در صفحهٔ «ورودی داده» بارگذاری کنید."
        )
    if not ACSIM_AVAILABLE:
        warnings.append(f"ماژول acsim در دسترس نیست: {ACSIM_IMPORT_ERROR}")
    if not st.session_state.simulation_results:
        warnings.append("هیچ شبیه‌سازی اجرا نشده است — نتایج زیر تخمین/نمایشی هستند.")

    if warnings:
        for w in warnings:
            st.warning("⚠️ " + w)
    else:
        st.success("✅ هیچ هشدار فعال وجود نیست. سیستم آماده است.")

    st.divider()
    st.subheader("واحدهای کولر ثبت‌شده")
    if devices:
        df_dev = pd.DataFrame(devices)
        show_cols = [
            c
            for c in [
                "manufacturer",
                "model",
                "ac_type",
                "protocol",
                "confidence",
                "evidence_source",
            ]
            if c in df_dev.columns
        ]
        st.dataframe(df_dev[show_cols], use_container_width=True)
    else:
        st.info("هیچ دستگاهی ثبت نشده است.")


# =====================================================================
# صفحه: ثبت دستگاه کولر (Device Registry)
# =====================================================================
def page_device_registry() -> None:
    st.title("📋 ثبت دستگاه کولر — Device Registry")
    st.caption(
        "ثبت مشخصات فنی واحد کولر: fabricante، مدل، ظرفیت، قدرت rated، ولتاژ، فرکانس، "
        "نوع کامپRESOR، پروتکل IR، منبع ثبوت، سطح اعتماد."
    )

    devices = st.session_state.devices

    # ---- فرم افزودن دستگاه جدید ----
    st.subheader("افزودن دستگاه جدید")
    with st.form("add_device_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            manufacturer = st.text_input("Fabricant / برند", placeholder="مثال: Gree")
            model = st.text_input("مدل / SKU", placeholder="مثال: GWH12QC-K3NNB8B")
            capacity_btu = st.number_input(
                "ظرفیت (BTU/h)", min_value=0, value=12000, step=1000
            )
        with c2:
            rated_cooling_w = st.number_input(
                "قدرت خنک‌سازی rated (W)", min_value=0.0, value=3517.0, step=100.0
            )
            rated_input_w = st.number_input(
                "قدرت ورودی rated (W)", min_value=0.0, value=1100.0, step=50.0
            )
            voltage_v = st.number_input(
                "ولتاژ (V)", min_value=0.0, value=220.0, step=10.0
            )
        with c3:
            frequency_hz = st.number_input(
                "فرکانس (Hz)", min_value=0.0, value=50.0, step=1.0
            )
            ac_type = st.selectbox(
                "نوع کولر",
                ["inverter", "fixed_speed"],
                format_func=lambda x: "اینورتر" if x == "inverter" else "دورثابت",
            )
            compressor_type = st.text_input(
                "نوع کمپرسور (اختیاری)", placeholder="مثال: rotary"
            )
        pcb_id = st.text_input(
            "شناسه PCB (اختیاری)", placeholder="مثال: indoor PCB rev. A"
        )
        protocol = st.text_input("پروتکل IR (اختیاری)", placeholder="مثال: GREE")
        evidence_source = st.text_input(
            "منبع ثبوت", placeholder="مثال: compatibility_database.json"
        )
        confidence = st.selectbox(
            "سطح اعتماد",
            ["CONFIRMED", "PROTOCOL_VERIFIED", "ASSUMED", "UNKNOWN", "REJECTED"],
            index=2,
        )

        submitted = st.form_submit_button("ذخیره دستگاه")
        if submitted:
            new_device = {
                "manufacturer": manufacturer,
                "model": model,
                "capacity_btu": int(capacity_btu) if capacity_btu else None,
                "rated_cooling_capacity_w": _safe_float(rated_cooling_w),
                "rated_input_power_w": _safe_float(rated_input_w),
                "voltage_v": _safe_float(voltage_v),
                "frequency_hz": _safe_float(frequency_hz),
                "ac_type": ac_type,
                "compressor_type": compressor_type or None,
                "pcb_id": pcb_id or None,
                "protocol": protocol or None,
                "evidence_source": evidence_source or None,
                "evidence_level": "USER_PROVIDED",
                "confidence": confidence,
                "origin": "user_entry",
                "created_at": datetime.now(UTC).isoformat(),
            }
            validation_errors: list[str] = []
            if validate_device_dict is not None:
                validation_errors = validate_device_dict(new_device)
            else:
                if not manufacturer or not model:
                    validation_errors = ["برند و مدل الزامی هستند."]

            duplicate_found = False
            if not validation_errors and DeviceRecord is not None:
                try:
                    new_key = DeviceRecord.from_dict(new_device).dedup_key
                    for existing in devices:
                        try:
                            if DeviceRecord.from_dict(existing).dedup_key == new_key:
                                duplicate_found = True
                                break
                        except (ValueError, TypeError):
                            continue
                except (ValueError, TypeError):
                    validation_errors = ["مشخصات دستگاه نامعتبر است."]

            if validation_errors:
                for err in validation_errors:
                    st.error(err)
            elif duplicate_found:
                st.error(
                    f"دستگاه {manufacturer} — {model} قبلاً ثبت شده است. "
                    "از ثبت رکورد تکراری جلوگیری شد."
                )
            else:
                devices.append(new_device)
                _save_devices(devices)
                st.success(f"دستگاه {manufacturer} {model} ذخیره شد.")
                st.rerun()

    st.divider()

    # ---- فهرست دستگاه‌ها ----
    st.subheader("فهرست دستگاه‌های ثبت‌شده")
    if devices:
        df_dev = pd.DataFrame(devices)
        # حذف ستون‌های خالی برای نمایش راحت‌تر
        display_cols = [
            "manufacturer",
            "model",
            "capacity_btu",
            "rated_cooling_capacity_w",
            "rated_input_power_w",
            "voltage_v",
            "frequency_hz",
            "ac_type",
            "compressor_type",
            "protocol",
            "confidence",
            "evidence_source",
        ]
        display_cols = [c for c in display_cols if c in df_dev.columns]
        st.dataframe(df_dev[display_cols], use_container_width=True)

        # ---- حذف دستگاه ----
        st.subheader("حذف دستگاه")
        model_options = [f"{d['manufacturer']} — {d['model']}" for d in devices]
        selected = st.selectbox("انتخاب دستگاه برای حذف", [""] + model_options)
        if selected and st.button("🗑️ حذف دستگاه انتخاب‌شده"):
            idx = model_options.index(selected)
            devices.pop(idx)
            _save_devices(devices)
            st.success("دستگاه حذف شد.")
            st.rerun()
    else:
        st.info("هیچ دستگاهی ثبت نشده است.")


# =====================================================================
# صفحه: ورودی داده (Data Import)
# =====================================================================
def page_data_import() -> None:
    st.title("📥 ورودی داده واقعی — Data Import")
    st.caption(
        "بارگذاری فایل CSV / XLSX / JSON، پیش‌نمایش، نگاشت ستون‌ها، اعتبارسنجی واحدها، "
        "timestamp، گزارش مفقود، تشخیص تکراری، گزارش خطا، و حفظ فایل اصلی."
    )

    uploaded = st.file_uploader(
        "انتخاب فایل (CSV / XLSX / JSON)", type=["csv", "xlsx", "json"]
    )

    if uploaded is not None:
        # ذخیره فایل اصلی
        original_path = IMPORTED_DIR / uploaded.name
        if not original_path.exists() or st.checkbox("بازنوشتن فایل موجود با همین نام"):
            original_path.write_bytes(uploaded.getbuffer())
            st.info(f"فایل اصلی ذخیره شد: {original_path.name}")

        # خواندن داده
        df: pd.DataFrame | None = None
        load_error = ""
        try:
            if uploaded.name.lower().endswith(".csv"):
                df = pd.read_csv(uploaded, encoding="utf-8-sig")
            elif uploaded.name.lower().endswith(".xlsx"):
                df = pd.read_excel(uploaded)
            elif uploaded.name.lower().endswith(".json"):
                raw = json.loads(uploaded.getvalue().decode("utf-8-sig"))
                if isinstance(raw, list):
                    df = pd.DataFrame(raw)
                elif isinstance(raw, dict) and "data" in raw:
                    df = pd.DataFrame(raw["data"])
                else:
                    df = pd.DataFrame([raw])
        except Exception as exc:  # noqa: BLE001
            load_error = str(exc)

        if load_error:
            st.error(f"خطا در خواندن فایل: {load_error}")
        elif df is not None and not df.empty:
            st.success(f"داده بارگذاری شد: {len(df)} سطر × {len(df.columns)} ستون")

            # ---- پیش‌نمایش ----
            st.subheader("پیش‌نمایش داده‌ها (۵ سطر اول)")
            st.dataframe(df.head(), use_container_width=True)

            # ---- نگاشت ستون‌ها ----
            st.subheader("نگاشت ستون‌ها")
            st.caption("ستون‌های شناخته‌شده را به متغیرهای مدل مرتبط کنید.")
            col_candidates = list(df.columns)

            default_map = {
                "timestamp": None,
                "outdoor_temperature_C": None,
                "outdoor_relative_humidity_pct": None,
                "solar_irradiance_W_m2": None,
                "wind_speed_m_s": None,
                "indoor_temperature_C": None,
                "indoor_relative_humidity_pct": None,
                "active_power_W": None,
                "interval_energy_Wh": None,
                "cumulative_energy_kWh": None,
            }

            mapping: dict[str, str | None] = {}
            cols = st.columns(2)
            for i, (target, _) in enumerate(default_map.items()):
                with cols[i % 2]:
                    options = ["(بدون نگاشت)"] + col_candidates
                    current = default_map[target] or "(بدون نگاشت)"
                    mapping[target] = st.selectbox(
                        target,
                        options,
                        index=options.index(current) if current in options else 0,
                    )
                    if mapping[target] == "(بدون نگاشت)":
                        mapping[target] = None

            # ---- اعتبارسنجی ----
            st.subheader("گزارش اعتبارسنجی و کیفیت داده")
            validation_issues: list[str] = []

            # Timestamp validation
            ts_col = mapping.get("timestamp")
            if ts_col:
                try:
                    parsed = pd.to_datetime(df[ts_col], errors="coerce")
                    nat_count = parsed.isna().sum()
                    if nat_count > 0:
                        validation_issues.append(
                            f"{nat_count} مقدار timestamp غیرقابل‌تجزیه است."
                        )
                    else:
                        st.success(f"timestamp معتبر است ({len(df)} مقدار).")
                except Exception as exc:  # noqa: BLE001
                    validation_issues.append(f"خطا در تجزیه timestamp: {exc}")
            else:
                validation_issues.append("ستون timestamp نگاشت شده‌ای نیست.")

            # Missing data report
            missing = df.isna().sum()
            missing_cols = {c: int(v) for c, v in missing.items() if v > 0}
            if missing_cols:
                st.warning("ستون‌های با داده مفقود:")
                st.json(missing_cols)
            else:
                st.success("هیچ داده مفقودی شناسایی نشد.")

            # Duplicate detection
            dupes = int(df.duplicated().sum())
            if dupes > 0:
                st.warning(f"{dupes} سطر تکراری شناسایی شد.")
            else:
                st.success("هیچ سطر تکراری شناسایی نشد.")

            # Outlier flags (simple: numeric columns beyond 3 std)
            numeric_cols = df.select_dtypes(include="number").columns.tolist()
            outlier_info: dict[str, int] = {}
            for c in numeric_cols:
                s = df[c].dropna()
                if len(s) > 0:
                    mean = s.mean()
                    std = s.std()
                    if std > 0:
                        n_out = int(((s - mean).abs() > 3 * std).sum())
                        if n_out > 0:
                            outlier_info[c] = n_out
            if outlier_info:
                st.info("شاخص‌های buiten (ــoutlier) شناسایی‌شده:")
                st.json(outlier_info)
            else:
                st.success("شاخص buiten شناسایی نشد.")

            if validation_issues:
                st.error("مشکلات اعتبارسنجی:")
                for iss in validation_issues:
                    st.write("• " + iss)

            # ---- ذخیره Dataset ----
            st.divider()
            st.subheader("ذخیره Dataset")
            dataset_name = st.text_input(
                "نام Dataset", value=uploaded.name.rsplit(".", 1)[0]
            )
            if st.button("💾 ذخیره Dataset معتبر"):
                store = {
                    "name": dataset_name,
                    "source_file": uploaded.name,
                    "original_path": str(original_path),
                    "rows": len(df),
                    "columns": len(df.columns),
                    "mapping": mapping,
                    "imported_at": datetime.now(UTC).isoformat(),
                    "validation_issues": validation_issues,
                    "missing_cols": missing_cols,
                    "duplicates": dupes,
                    "outliers": outlier_info,
                    "evidence_category": "USER_MEASURED",
                }
                st.session_state.imported_datasets[dataset_name] = store
                (IMPORTED_DIR / f"{dataset_name}.json").write_text(
                    json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                df.to_parquet(IMPORTED_DIR / f"{dataset_name}.parquet", index=False)
                st.success(f"Dataset '{dataset_name}' ذخیره شد.")
                st.rerun()

    st.divider()
    st.subheader("Datasets ذخیره‌شده")
    if st.session_state.imported_datasets:
        for name, info in st.session_state.imported_datasets.items():
            with st.expander(name, expanded=False):
                st.write(f"فایل منبع: {info.get('source_file')}")
                st.write(f"سطر × ستون: {info.get('rows')} × {info.get('columns')}")
                st.write(f"تاریخ واردسازی: {info.get('imported_at')}")
                st.write(f"دسته شهادت: {info.get('evidence_category')}")
                if info.get("validation_issues"):
                    st.write("مشکلات:", info["validation_issues"])
    else:
        st.info("هیچ دیتاستی ذخیره نشده است.")


# =====================================================================
# صفحه: فضای کار شبیه‌سازی (Simulation Workspace)
# =====================================================================
def page_simulation() -> None:
    st.title("🧪 فضای کار شبیه‌سازی — Simulation Workspace")
    st.caption(
        "انتخاب دستگاه کولر، آب‌هوایی، تنظیمات اتاق، سناریو مبنا و بهینه‌سازی شده، "
        "اجرای شبیه‌سازی و نمایش نتایج و نمودارها."
    )

    if not ACSIM_AVAILABLE:
        st.error(f"ماژول acsim در دسترس نیست: {ACSIM_IMPORT_ERROR}")
        return

    devices = st.session_state.devices
    if not devices:
        st.warning(
            "هیچ دستگاهی ثبت نشده است. ابتدا یک دستگاه را در صفحهٔ «ثبت دستگاه» اضافه کنید."
        )
        return

    # ---- ورودی‌ها ----
    st.subheader("تنظیمات شبیه‌سازی")
    c1, c2, c3 = st.columns(3)
    with c1:
        device_choice = st.selectbox(
            "انتخاب دستگاه کولر",
            options=[f"{d['manufacturer']} — {d['model']}" for d in devices],
        )
        duration_h = st.number_input(
            "مدت شبیه‌سازی (ساعت)",
            min_value=1.0,
            max_value=168.0,
            value=24.0,
            step=1.0,
        )
        dt_min = st.number_input(
            "گام زمانی (دقیقه)", min_value=1, max_value=60, value=5, step=1
        )
    with c2:
        initial_indoor_c = st.number_input(
            "دما داخلی ابتدایی (°C)",
            min_value=-10.0,
            max_value=50.0,
            value=29.0,
            step=0.5,
        )
        occupied_setpoint_c = st.number_input(
            "نقطه تنظیم اشغال (°C)",
            min_value=15.0,
            max_value=35.0,
            value=25.0,
            step=0.5,
        )
        unoccupied_setpoint_c = st.number_input(
            "نقطه تنظیم عدم حضور (°C)",
            min_value=15.0,
            max_value=35.0,
            value=27.0,
            step=0.5,
        )
    with c3:
        deadband_c = st.number_input(
            "پهنای مرده (deadband) (°C)",
            min_value=0.1,
            max_value=5.0,
            value=0.6,
            step=0.1,
        )
        comfort_tolerance_c = st.number_input(
            "تحمل آسایش (°C)", min_value=0.1, max_value=5.0, value=1.0, step=0.1
        )
        weather_source = st.selectbox(
            "منبع داده آب‌وهوایی",
            options=["epw", "csv", "synthetic"],
            format_func=lambda s: {
                "epw": "EPW (شش شهر TMYx)",
                "csv": "فایل CSV کاربر",
                "synthetic": "پروفایل دستی (سنتتیک)",
            }[s],
        )
        epw_profile = st.selectbox(
            "پروفایل آب‌وهوا (EPW)",
            options=list(WEATHER_PROFILE_LABELS_FA),
            index=list(WEATHER_PROFILE_LABELS_FA).index("kashan"),
            format_func=lambda p: WEATHER_PROFILE_LABELS_FA[p],
            key="sim_epw_profile",
        )
        st.caption(
            "پروفایل EPW فقط وقتی «منبع داده» روی EPW باشد استفاده می‌شود "
            "(شش شهر TMYx؛ برچسب HISTORICAL_WEATHER)."
        )

    # ---- تنظیمات اتاق، برنامه حضور و آب‌وهوای دستی ----
    st.subheader("تنظیمات اتاق و برنامه حضور")
    rc1, rc2, rc3 = st.columns(3)
    with rc1:
        room_length_m = st.number_input(
            "طول اتاق (m)", min_value=1.0, max_value=30.0, value=4.0, step=0.5
        )
        room_width_m = st.number_input(
            "عرض اتاق (m)", min_value=1.0, max_value=30.0, value=3.5, step=0.5
        )
        room_height_m = st.number_input(
            "ارتفاع اتاق (m)", min_value=2.0, max_value=6.0, value=2.7, step=0.1
        )
    with rc2:
        occupants = st.number_input(
            "تعداد ساکنان هنگام حضور", min_value=0, max_value=20, value=2, step=1
        )
        occupied_start_hour = st.number_input(
            "ساعت شروع حضور", min_value=0, max_value=24, value=8, step=1
        )
        occupied_end_hour = st.number_input(
            "ساعت پایان حضور", min_value=0, max_value=24, value=23, step=1
        )
    with rc3:
        mean_outdoor_c = st.number_input(
            "میانگین دمای خارجی (در صورت عدم استفاده از EPW) (°C)",
            min_value=-10.0,
            max_value=55.0,
            value=36.0,
            step=0.5,
        )
        daily_amplitude_c = st.number_input(
            "دامنه روزانه دما (°C)",
            min_value=0.0,
            max_value=15.0,
            value=5.0,
            step=0.5,
        )
    if occupied_start_hour == occupied_end_hour:
        st.warning("ساعت شروع و پایان حضور برابر است؛ بازه حضور خالی خواهد بود.")

    if build_room_figure is not None:
        st.subheader("پیش‌نمایش سه‌بعدی اتاق")
        preview_ac_on = st.checkbox(
            "کولر روشن در پیش‌نمایش (فقط نمایشی)",
            value=False,
            key="preview_ac_on",
        )
        try:
            room_fig = build_room_figure(
                length_m=float(room_length_m),
                width_m=float(room_width_m),
                height_m=float(room_height_m),
                indoor_temp_c=float(initial_indoor_c),
                setpoint_c=float(occupied_setpoint_c),
                ac_on=bool(preview_ac_on),
                occupants=int(occupants),
            )
            st.plotly_chart(room_fig, use_container_width=True)
            st.caption(
                "پیش‌نمایش هندسی اتاق مدل ۱R1C است؛ دما و وضعیت کولر نمایشی و "
                "SIMULATED هستند، نه اندازه‌گیری دنیای واقعی."
            )
        except Exception as exc:  # noqa: BLE001
            st.warning(f"پیش‌نمایش سه‌بعدی ساخته نشد: {exc}")

    csv_weather_records = None
    if weather_source == "csv":
        uploaded_weather = st.file_uploader(
            "فایل CSV آب‌وهوا (ستون دمای خشک الزامی است)",
            type=["csv"],
            key="weather_csv",
        )
        if uploaded_weather is not None and load_weather_csv is not None:
            try:
                csv_weather_records = load_weather_csv(uploaded_weather.getvalue())
                st.success(f"{len(csv_weather_records)} ردیف معتبر از CSV خوانده شد.")
            except Exception as exc:  # noqa: BLE001
                st.error(f"خواندن CSV آب‌وهوا شکست خورد: {exc}")
                csv_weather_records = None

    st.divider()

    # ---- سناریوها ----
    st.subheader("سناریوها")
    st.caption("سناریو A = مبنا (Legacy)، سناریو B = بهینه‌سازی‌شده (Adaptive setpoint)")

    run_col1, run_col2 = st.columns(2)
    with run_col1:
        run_baseline = st.button("▶️ اجرا: مبنا (Baseline)", type="primary")
    with run_col2:
        run_optimized = st.button("🚀 اجرا: بهینه‌سازی شده (Optimized/Adaptive)")

    # ---- انتخاب دستگاه ----
    selected_device = None
    for d in devices:
        if f"{d['manufacturer']} — {d['model']}" == device_choice:
            selected_device = d
            break

    if selected_device:
        capacity_value = _positive_or_none(
            selected_device.get("rated_cooling_capacity_w")
        )
        input_value = _positive_or_none(selected_device.get("rated_input_power_w"))
        capacity_text = (
            f"{capacity_value:,.0f}"
            if capacity_value is not None
            else "نامشخص (UNKNOWN)"
        )
        input_text = (
            f"{input_value:,.0f}" if input_value is not None else "نامشخص (UNKNOWN)"
        )
        st.info(
            f"دستگاه انتخاب‌شده: {selected_device['manufacturer']} {selected_device['model']} | "
            f"نوع: {selected_device['ac_type']} | ظرفیت: {capacity_text} W | "
            f"قدرت ورودی: {input_text} W | "
            f"سطح اعتماد: {selected_device.get('confidence') or 'نامشخص'}"
        )
        if input_value is None:
            st.warning(
                "توان ورودی این دستگاه در بانک داده موجود نیست؛ انرژی و COP "
                "با برچسب UNKNOWN گزارش می‌شوند و شبیه‌سازی حرارتی ادامه دارد."
            )

    # ---- اجرای شبیه‌سازی ----
    def _build_config() -> dict[str, Any]:
        return {
            "simulation": {
                "duration_hours": float(duration_h),
                "dt_minutes": int(dt_min),
                "initial_indoor_c": float(initial_indoor_c),
                "occupied_start_hour": float(occupied_start_hour),
                "occupied_end_hour": float(occupied_end_hour),
                "weather_profile": epw_profile,
            },
            "room": {
                "ua_w_per_k": 180.0,
                "thermal_capacity_wh_per_k": 4500.0,
                "internal_gain_w_occupied": 350.0,
                "internal_gain_w_unoccupied": 80.0,
                "solar_gain_w_peak": 650.0,
                "length_m": float(room_length_m),
                "width_m": float(room_width_m),
                "height_m": float(room_height_m),
                "occupants": int(occupants),
            },
            "weather": {
                "mean_outdoor_c": float(mean_outdoor_c),
                "daily_amplitude_c": float(daily_amplitude_c),
            },
            "ac": {
                "power_unknown": (
                    _positive_or_none(selected_device.get("rated_input_power_w"))
                    is None
                    if selected_device
                    else False
                ),
                "fixed_speed": {
                    "cooling_capacity_w": _positive_or_none(
                        selected_device.get("rated_cooling_capacity_w")
                    )
                    if selected_device
                    else 7034.0,
                    "input_power_w": _positive_or_none(
                        selected_device.get("rated_input_power_w")
                    )
                    if selected_device
                    else 2100.0,
                },
                "inverter": {
                    "max_cooling_capacity_w": _positive_or_none(
                        selected_device.get("rated_cooling_capacity_w")
                    )
                    if selected_device
                    else 5200.0,
                    "max_input_power_w": _positive_or_none(
                        selected_device.get("rated_input_power_w")
                    )
                    if selected_device
                    else 1700.0,
                    "min_fraction": 0.22,
                },
            },
            "comfort": {
                "occupied_setpoint_c": float(occupied_setpoint_c),
                "unoccupied_setpoint_c": float(unoccupied_setpoint_c),
                "deadband_c": float(deadband_c),
                "comfort_tolerance_c": float(comfort_tolerance_c),
            },
        }

    def _run(controller_type: str, use_economizer: bool, label: str) -> None:
        config = _build_config()
        use_epw_flag = weather_source == "epw"
        records = csv_weather_records if weather_source == "csv" else None

        if use_epw_flag:
            try:
                load_weather_by_profile(epw_profile)
            except Exception as exc:  # noqa: BLE001
                st.warning(
                    f"بارگذاری EPW شکست خورد: {exc}. از پروفایل سنتیک استفاده می‌شود."
                )
                use_epw_flag = False

        if weather_source == "csv" and records is None:
            st.warning(
                "داده CSV معتبری بارگذاری نشده است؛ از پروفایل سنتیک استفاده می‌شود."
            )

        try:
            summaries = run_all(
                config_data=config,
                use_epw=use_epw_flag,
                epw_start_index=0,
                weather_profile=epw_profile,
                controller_type=controller_type,
                use_economizer=use_economizer,
                weather_records=records,
            )
            st.session_state.simulation_results = summaries
            st.success(f"شبیه‌سازی «{label}» با موفقیت اجرا شد.")
            st.rerun()
        except Exception as exc:  # noqa: BLE001
            st.error(f"خطا در اجرای شبیه‌سازی: {exc}")

    if run_baseline and selected_device:
        _run("legacy", False, "مبنا")
    if run_optimized and selected_device:
        _run("adaptive", True, "بهینه‌سازی شده (Adaptive + Economizer)")

    # ---- ذخیره سناریو برای بازتولید (canonical) ----
    if selected_device and SimulationScenario is not None:
        st.divider()
        st.subheader("ذخیره سناریو (قابل بازتولید)")
        scenario_name = st.text_input(
            "نام سناریو",
            value=f"scenario_{selected_device.get('manufacturer', '')}_{selected_device.get('model', '')}".strip(
                "_ "
            ),
        )
        if st.button("💾 ذخیره سناریو"):
            device_key = (
                str(selected_device.get("manufacturer", "")),
                str(selected_device.get("model", "")),
            )
            scenario = SimulationScenario(
                name=scenario_name or "scenario",
                config=_build_config(),
                device_key=device_key,
                description="ذخیره‌شده از فضای کار شبیه‌سازی",
                created_at=datetime.now(UTC).isoformat(),
            )
            safe_name = "".join(
                ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in scenario.name
            )
            scenario_path = SCENARIOS_DIR / f"{safe_name}.json"
            scenario_path.write_text(
                json.dumps(scenario.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            st.success(f"سناریو ذخیره شد: {scenario_path.name}")

    st.divider()

    # ---- نمایش نتایج ----
    st.subheader("نتایج شبیه‌سازی")
    summaries = st.session_state.simulation_results
    if summaries:
        df_sum = pd.DataFrame(summaries)
        show_cols = [
            c
            for c in [
                "ac_kind",
                "strategy",
                "energy_kwh",
                "eco_energy_kwh",
                "mean_indoor_c",
                "min_indoor_c",
                "max_indoor_c",
                "compressor_runtime_hours",
                "compressor_starts",
            ]
            if c in df_sum.columns
        ]
        st.dataframe(df_sum[show_cols], use_container_width=True)

        # نمودار مقایسه انرژی
        if len(df_sum) >= 1:
            st.plotly_chart(
                build_energy_comparison_figure(df_sum), use_container_width=True
            )

        # محاسبه صرفه‌جویی (اگر هر دو سناریو وجود داشته باشند)
        baseline_row = df_sum[df_sum.get("strategy", "") == "baseline"]
        optimized_row = df_sum[
            df_sum.get("strategy", "") == "scheduled"
        ]  # adaptive maps to scheduled in run_all
        if not baseline_row.empty and not optimized_row.empty:
            base_raw = baseline_row.iloc[0]["energy_kwh"]
            opt_raw = optimized_row.iloc[0]["energy_kwh"]
            if pd.isna(base_raw) or pd.isna(opt_raw):
                st.info(
                    "صرفه‌جویی قابل‌محاسبه نیست (UNKNOWN): توان ورودی دستگاه در "
                    "بانک داده موجود نیست. شاخص‌های حرارتی همچنان معتبرند."
                )
            else:
                base_kwh = float(base_raw)
                opt_kwh = float(opt_raw)
                savings = base_kwh - opt_kwh
                savings_pct = (savings / base_kwh * 100) if base_kwh > 0 else 0.0
                c1, c2, c3 = st.columns(3)
                with c1:
                    _metric("مصرف مبنا", f"{base_kwh:.3f}", "kWh")
                with c2:
                    _metric("مصرف بهینه‌سازی شده", f"{opt_kwh:.3f}", "kWh")
                with c3:
                    _metric(
                        "تخمین صرفه‌جویی", f"{savings:.3f} ({savings_pct:.1f}%)", "kWh"
                    )
                st.caption("⚠️ اعداد شبیه‌سازی هستند، نه اندازه‌گیری دنیای واقعی.")
    else:
        st.info("هنوز نتیجه شبیه‌سازی وجود ندارد. دکمه اجرا را بفشارید.")

    # ---- نتایج ذخیره‌شده در results/ ----
    st.divider()
    st.subheader("فایل‌های خروجی در results/")
    csv_files = sorted(RESULTS_DIR.glob("simulation_results.csv"))
    json_files = sorted(RESULTS_DIR.glob("summary.json"))
    if csv_files or json_files:
        st.write(f"نتایج آخرین اجرا در: `{RESULTS_DIR}`")
        for f in csv_files + json_files:
            st.write(f"• {f.name}")
    else:
        st.info("فایلی در results/ وجود ندارد.")


# =====================================================================
# صفحه: گزارشات (Reports)
# =====================================================================
def page_reports() -> None:
    st.title("📊 گزارشات — Reports")
    st.caption(
        "انرژی، قدرت، دما، رطوبت، زمان کار، آسایش، تخمین صرفه‌جویی، عدم قطعیت، و کیفیت داده. "
        "نتایج را می‌توان به CSV / JSON صادر کرد."
    )

    summaries = st.session_state.simulation_results
    if not summaries:
        st.info(
            "هنوز شبیه‌سازی اجرا نشده است. ابتدا در صفحهٔ «شبیه‌سازی» اجرا انجام دهید."
        )
        return

    df_sum = pd.DataFrame(summaries)

    # ---- گزارش انرژی ----
    st.subheader("گزارش انرژی")
    if "energy_kwh" in df_sum.columns:
        energy_series = df_sum["energy_kwh"].dropna()
        if energy_series.empty:
            st.info("انرژی قابل‌محاسبه نیست (UNKNOWN): توان ورودی دستگاه نامشخص است.")
        else:
            _metric("مصرف کل", f"{float(energy_series.sum()):.3f}", "kWh")
            _metric("میانگین در هر سناریو", f"{energy_series.mean():.3f}", "kWh")
            _metric("بیشترین مصرف", f"{energy_series.max():.3f}", "kWh")
            _metric("کمترین مصرف", f"{energy_series.min():.3f}", "kWh")

    # ---- گزارش قدرت ----
    st.subheader("گزارش قدرت و زمان کار")
    if "compressor_runtime_hours" in df_sum.columns:
        _metric(
            "کل زمان کار کمپرسور",
            f"{df_sum['compressor_runtime_hours'].sum():.2f}",
            "ساعت",
        )
        _metric(
            "تعداد استارت‌ها",
            int(df_sum.get("compressor_starts", pd.Series([0])).sum()),
            "بار",
        )

    # ---- گزارش دما و آسایش ----
    st.subheader("گزارش دما و آسایش")
    if "mean_indoor_c" in df_sum.columns:
        _metric("میانگین دما داخلی", f"{df_sum['mean_indoor_c'].mean():.2f}", "°C")
    if "occupied_total_comfort_degree_hours" in df_sum.columns:
        _metric(
            "مجموع عدم آسایش کل",
            f"{df_sum['occupied_total_comfort_degree_hours'].sum():.2f}",
            "°C·h",
        )

    # ---- تخمین صرفه‌جویی ----
    st.subheader("مقایسه انرژی: پایه در برابر بهینه‌سازی‌شده")
    tariff_per_kwh = st.number_input(
        "تعرفه برق (واحد پولی به‌ازای هر kWh) — ۰ یعنی بدون محاسبه هزینه",
        min_value=0.0,
        max_value=1000000.0,
        value=0.0,
        step=0.1,
    )
    baseline_row = df_sum[df_sum.get("strategy", "") == "baseline"]
    optimized_row = df_sum[df_sum.get("strategy", "") == "scheduled"]
    if not baseline_row.empty and not optimized_row.empty:
        baseline_summary = baseline_row.iloc[0].to_dict()
        optimized_summary = optimized_row.iloc[0].to_dict()
        if compare_summaries is not None:
            comparison = compare_summaries(
                baseline_summary,
                optimized_summary,
                tariff_per_kwh=tariff_per_kwh if tariff_per_kwh > 0 else None,
            )
        else:
            base_kwh = float(baseline_summary.get("energy_kwh", 0.0))
            opt_kwh = float(optimized_summary.get("energy_kwh", 0.0))
            comparison = {
                "savings_kwh": base_kwh - opt_kwh,
                "savings_pct": ((base_kwh - opt_kwh) / base_kwh * 100.0)
                if base_kwh > 0
                else 0.0,
                "baseline_energy_kwh": base_kwh,
                "optimized_energy_kwh": opt_kwh,
                "baseline_peak_power_w": float(
                    baseline_summary.get("max_power_w", 0.0)
                ),
                "optimized_peak_power_w": float(
                    optimized_summary.get("max_power_w", 0.0)
                ),
            }
        if comparison.get("savings_kwh") is None:
            st.info(
                "صرفه‌جویی قابل‌محاسبه نیست (UNKNOWN): توان ورودی دستگاه در "
                "بانک داده موجود نیست. شاخص‌های حرارتی همچنان معتبرند."
            )
        else:
            _metric(
                "صرفه‌جویی تخمینی",
                f"{comparison['savings_kwh']:.3f} ({comparison['savings_pct']:.1f}%)",
                "kWh",
            )
            peak_text = (
                f"{comparison['baseline_peak_power_w']:.0f} / "
                f"{comparison['optimized_peak_power_w']:.0f}"
                if comparison.get("baseline_peak_power_w") is not None
                and comparison.get("optimized_peak_power_w") is not None
                else "UNKNOWN"
            )
            _metric(
                "توان پیک پایه / بهینه",
                peak_text,
                "W",
            )
        if "cost_savings" in comparison:
            _metric(
                "صرفه‌جویی هزینه تخمینی",
                f"{comparison['cost_savings']:.2f}",
                "واحد پولی",
            )
        st.caption(
            "⚠️ اعداد شبیه‌سازی (SIMULATED) هستند، نه اندازه‌گیری دنیای واقعی. "
            "شرایط دو سناریو یکسان است."
        )

    # ---- کالیبراسیون با داده اندازه‌گیری‌شده ----
    st.subheader("کالیبراسیون مدل در برابر داده اندازه‌گیری‌شده")
    st.caption(
        "دو فایل CSV با ستون زمان مشترک بارگذاری کنید: اندازه‌گیری واقعی شما "
        "(USER_PROVIDED) و خروجی شبیه‌سازی با همان زمان‌ها (SIMULATED). "
        "هم‌ترازسازی بر اساس اشتراک زمانی انجام می‌شود."
    )
    if evaluate_calibration is not None and pair_by_timestamp is not None:
        cal_col1, cal_col2 = st.columns(2)
        with cal_col1:
            measured_upload = st.file_uploader(
                "CSV اندازه‌گیری‌شده (واقعی)", type=["csv"], key="cal_measured"
            )
        with cal_col2:
            simulated_upload = st.file_uploader(
                "CSV شبیه‌سازی‌شده", type=["csv"], key="cal_simulated"
            )
        time_col_name = st.text_input("نام ستون زمان مشترک", value="timestamp")
        measured_value_name = st.text_input(
            "نام ستون مقدار اندازه‌گیری", value="indoor_temp_c"
        )
        simulated_value_name = st.text_input(
            "نام ستون مقدار شبیه‌سازی", value="indoor_c"
        )
        validation_fraction = st.slider(
            "کسر بخش اعتبارسنجی پایانی", min_value=0.05, max_value=0.5, value=0.2
        )
        n_predictors = st.number_input(
            "تعداد پارامترهای کالیبره‌شده (p) برای NMBE/CVRMSE",
            min_value=0,
            max_value=20,
            value=0,
            step=1,
        )
        if measured_upload is not None and simulated_upload is not None:
            try:
                measured_rows = pd.read_csv(measured_upload).to_dict("records")
                simulated_rows = pd.read_csv(simulated_upload).to_dict("records")
                _times, measured_values, simulated_values = pair_by_timestamp(
                    measured_rows,
                    simulated_rows,
                    measured_value_name,
                    simulated_value_name,
                    time_key=time_col_name,
                )
                calibration_result = evaluate_calibration(
                    measured_values,
                    simulated_values,
                    validation_fraction=validation_fraction,
                    n_predictors=int(n_predictors),
                )
                for subset_label, subset_key in (
                    ("کل", "overall"),
                    ("کالیبراسیون", "calibration"),
                    ("اعتبارسنجی", "validation"),
                ):
                    subset = calibration_result[subset_key]
                    nmbe_text = (
                        f"{subset['nmbe_pct']:.2f}%"
                        if subset.get("nmbe_pct") is not None
                        else "UNKNOWN"
                    )
                    cvrmse_text = (
                        f"{subset['cvrmse_pct']:.2f}%"
                        if subset.get("cvrmse_pct") is not None
                        else "UNKNOWN"
                    )
                    st.write(
                        f"**{subset_label}** (n={subset['n']}): "
                        f"MAE={subset['mae']:.3f}، RMSE={subset['rmse']:.3f}، "
                        f"bias={subset['bias']:.3f}، حداکثر خطا={subset['max_abs_error']:.3f} °C، "
                        f"NMBE={nmbe_text}، CVRMSE={cvrmse_text}"
                    )
                g14 = calibration_result.get("ashrae_g14", {})
                if g14:

                    def _g14_text(period_key: str) -> str:
                        compliant = g14.get(period_key, {}).get("compliant")
                        if compliant is True:
                            return "قبول (داخل آستانه)"
                        if compliant is False:
                            return "رد (خارج از آستانه)"
                        return "نامشخص (UNKNOWN)"

                    st.write(
                        "ارزیابی ASHRAE Guideline 14 روی کل سری: "
                        f"ساعتی: {_g14_text('hourly')}؛ ماهانه: {_g14_text('monthly')}"
                    )
                st.caption(
                    "خطا = شبیه‌سازی − اندازه‌گیری. این شاخص‌ها کیفیت مدل را روی "
                    "داده ورودی شما نشان می‌دهند و نتیجه اندازه‌گیری واقعی محسوب نمی‌شوند."
                )
            except Exception as exc:  # noqa: BLE001
                st.error(f"کالیبراسیون انجام نشد: {exc}")

    # ---- عدم قطعیت ----
    st.subheader("عدم قطعیت و کیفیت داده")
    st.info(
        "مدل حرارتی ۱R1C و پارامترهای کولر با برچسب ASSUMED هستند. عدم قطعیت در خروجی شبیه‌سازی به فرضیه‌های ورودی برمی‌گردد و با ماژول acsim.uncertainty (Monte Carlo) قابل‌بررسی است."
    )
    uncertainty_items = [
        ("مدل حرارتی", "۱R1C ساده‌شده — عدم قطعیت متوسط"),
        ("پارامترهای کولر", "ASSUMED — نیاز به کالیبراسیون با داده واقعی"),
        ("آب‌هوایی", "EPW TMYx (سال تیپیک) — نه اندازه‌گیری لحظه‌ای"),
        ("نقطه calidad", "معمولاً ±۱ °C"),
    ]
    for item, desc in uncertainty_items:
        st.write(f"• {item}: {desc}")

    # ---- صدور گزارش ----
    st.divider()
    st.subheader("صدور گزارش")
    report_col1, report_col2 = st.columns(2)
    with report_col1:
        if st.button("💾 صدور summaries.json"):
            path = RESULTS_DIR / "report_summary.json"
            path.write_text(
                json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            st.success(f"ذخیره شد: {path}")
    with report_col2:
        if st.button("💾 صدور summary.csv"):
            path = RESULTS_DIR / "report_summary.csv"
            df_sum.to_csv(path, index=False, encoding="utf-8-sig")
            st.success(f"ذخیره شد: {path}")

    download_col1, download_col2 = st.columns(2)
    with download_col1:
        st.download_button(
            "⬇️ دانلود خلاصه‌ها (CSV)",
            data=df_sum.to_csv(index=False, encoding="utf-8-sig"),
            file_name="horus_summaries.csv",
            mime="text/csv",
        )
    with download_col2:
        st.download_button(
            "⬇️ دانلود خلاصه‌ها (JSON)",
            data=json.dumps(summaries, ensure_ascii=False, indent=2, default=str),
            file_name="horus_summaries.json",
            mime="application/json",
        )
    st.caption("خروجی‌ها با برچسب SIMULATED/UNKNOWN هستند.")

    # ---- جدول کامل ----
    st.subheader("جدول کامل خلاصه‌ها")
    st.dataframe(df_sum, use_container_width=True)


# صفحه: تحلیل عدم‌قطعیت (Monte Carlo)
# =====================================================================
def page_uncertainty() -> None:
    st.title("🎲 تحلیل عدم‌قطعیت — Monte Carlo")
    st.caption(
        "پارامترهای ASSUMED مدل با پهنای فرضی نمونه‌برداری می‌شوند و "
        "گستره خروجی SIMULATED گزارش می‌شود؛ این تحلیل اندازه‌گیری واقعی نیست."
    )
    if monte_carlo_energy is None:
        st.error("ماژول عدم‌قطعیت در دسترس نیست.")
        return
    if not CONFIG_PATH.exists():
        st.error("فایل config.json یافت نشد.")
        return

    base_config = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    col1, col2, col3 = st.columns(3)
    with col1:
        ac_kind = st.selectbox(
            "نوع کولر",
            options=["fixed_speed", "inverter"],
            format_func=lambda s: "دورثابت" if s == "fixed_speed" else "اینورتر",
        )
        duration_h = st.selectbox("مدت هر نمونه (ساعت)", options=[2, 6, 24], index=1)
    with col2:
        dt_minutes = st.selectbox(
            "گام زمانی هر نمونه (دقیقه)", options=[5, 15, 60], index=1
        )
        n_samples = st.slider("تعداد نمونه‌ها", min_value=2, max_value=30, value=10)
    with col3:
        seed = st.number_input("بذر تصادفی (seed)", value=12345, step=1)

    st.subheader("فرضیه‌های نمونه‌برداری (ASSUMED)")
    st.dataframe(
        pd.DataFrame([spec.to_dict() for spec in DEFAULT_SPECS]),
        use_container_width=True,
    )

    if st.button("🎲 اجرای Monte Carlo", type="primary"):
        config = copy.deepcopy(base_config)
        config["simulation"]["duration_hours"] = int(duration_h)
        config["simulation"]["dt_minutes"] = int(dt_minutes)
        try:
            result = monte_carlo_energy(
                config,
                ac_kind=ac_kind,
                n_samples=int(n_samples),
                seed=int(seed),
            )
            st.session_state["mc_result"] = result
            st.success("Monte Carlo اجرا شد.")
        except Exception as exc:  # noqa: BLE001
            st.error(f"اجرای Monte Carlo ناموفق بود: {exc}")

    result = st.session_state.get("mc_result")
    if result:
        energy = result["energy_kwh"]

        def _fmt(value: object) -> str:
            return "UNKNOWN" if value is None else f"{float(value):.3f}"

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            _metric("میانگین انرژی", _fmt(energy.get("mean")), "kWh")
        with m2:
            _metric("میانه انرژی", _fmt(energy.get("median")), "kWh")
        with m3:
            _metric(
                "بازه ۵ تا ۹۵ درصد",
                f"{_fmt(energy.get('p5'))} تا {_fmt(energy.get('p95'))}",
                "kWh",
            )
        with m4:
            _metric("نمونه ناموفق", str(result.get("n_failed", 0)), "نمونه")

        valid_energies = [
            v for v in result.get("samples_energy_kwh", []) if v is not None
        ]
        if valid_energies:
            fig = go.Figure(
                data=[
                    go.Histogram(
                        x=valid_energies, name="انرژی (kWh)", marker_color="#5B7553"
                    )
                ]
            )
            fig.update_layout(
                title="توزیع انرژی نمونه‌ها (SIMULATED)",
                xaxis_title="انرژی (kWh)",
                yaxis_title="تعداد نمونه",
                height=380,
                template="plotly_white",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("انرژی نمونه‌ها UNKNOWN است (توان ورودی دستگاه نامشخص).")

        dl1, dl2 = st.columns(2)
        with dl1:
            if monte_carlo_to_csv_text is not None:
                st.download_button(
                    "⬇️ دانلود نتایج Monte Carlo (CSV)",
                    data=monte_carlo_to_csv_text(result),
                    file_name="monte_carlo.csv",
                    mime="text/csv",
                )
        with dl2:
            if monte_carlo_to_json_text is not None:
                st.download_button(
                    "⬇️ دانلود نتایج Monte Carlo (JSON)",
                    data=monte_carlo_to_json_text(result),
                    file_name="monte_carlo.json",
                    mime="application/json",
                )


# صفحه: تنظیمات سیستم
# =====================================================================
def page_settings() -> None:
    st.title("⚙️ تنظیمات سیستم — System Settings")
    st.caption(
        "نمایش فقط‌خواندنی تنظیمات و برچسب‌های شواهد؛ ویرایش پیکربندی از داشبورد انجام نمی‌شود."
    )

    s1, s2, s3 = st.columns(3)
    with s1:
        _metric("نسخه پایتون", sys.version.split()[0])
    with s2:
        _metric("ماژول acsim", "در دسترس" if ACSIM_AVAILABLE else "ناموجود")
    with s3:
        _metric("فایل پیکربندی", "config.json" if CONFIG_PATH.exists() else "یافت نشد")

    st.subheader("مسیرهای پروژه")
    st.dataframe(
        pd.DataFrame(
            [
                ("ریشه پروژه", str(PROJECT_ROOT)),
                ("داده‌ها", str(DATA_DIR)),
                ("خروجی‌ها", str(RESULTS_DIR)),
                ("بانک دستگاه", str(DEVICE_DB_PATH)),
            ],
            columns=["مورد", "مسیر"],
        ),
        use_container_width=True,
    )

    st.subheader("راهنمای برچسب‌های شواهد")
    st.dataframe(
        pd.DataFrame(
            [
                ("REAL_MEASURED", "اندازه‌گیری واقعی سخت‌افزار/توان‌سنج"),
                ("SIMULATED", "خروجی موتور شبیه‌سازی"),
                ("ASSUMED", "فرض ورودی کالیبره‌نشده"),
                ("REFERENCE_DATA", "داده مرجع منتشرشده (مثل EPW)"),
                ("USER_PROVIDED", "داده واردشده توسط کاربر"),
                ("SYNTHETIC", "داده مصنوعی آزمایشی"),
                ("UNKNOWN", "قابل‌محاسبه نیست (مثل توان ورودی نامشخص)"),
            ],
            columns=["برچسب", "معنا"],
        ),
        use_container_width=True,
    )

    st.subheader("مقادیر config.json")
    if CONFIG_PATH.exists():
        st.json(json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig")))
    else:
        st.warning("config.json خوانده نشد.")


# =====================================================================
# صفحه: آزمایشگاه مهندسی
# =====================================================================
def _run_lab_case(
    state: LabState, use_epw_profile: bool = False, **overrides: Any
) -> tuple[list, dict]:
    merged = LabState.from_dict({**state.to_dict(), **overrides})
    if use_epw_profile:
        rows, summary = run_case(
            merged.to_config(),
            merged.ac_kind,
            merged.strategy,
            weather_records=list(_load_profile_records(merged.weather_profile)),
            epw_start_index=EPW_LAB_START_INDEX,
            controller_type=merged.controller_type,
            use_economizer=merged.use_economizer,
        )
    else:
        rows, summary = run_case(
            merged.to_config(),
            merged.ac_kind,
            merged.strategy,
            weather_records=_lab_weather_records(merged.duration_hours),
            controller_type=merged.controller_type,
            use_economizer=merged.use_economizer,
        )
    return rows, summary


def page_lab() -> None:
    st.title("🧪 آزمایشگاه مهندسی — HORUS")
    st.caption(
        "کنترل‌های زندهٔ LabState، کارت‌های مهندسی، دوقلوی دیجیتال و آزمایش‌های کنترلر. "
        "همهٔ خروجی‌ها SIMULATED با پارامترهای ASSUMED هستند."
    )
    if LabState is None or run_case is None or CsvWeatherRecord is None:
        st.warning("ماژول‌های آزمایشگاه (acsim) در دسترس نیستند.")
        return
    if "lab_state_dict" not in st.session_state:
        st.session_state["lab_state_dict"] = LabState(
            duration_hours=6.0, dt_minutes=15.0, initial_indoor_c=31.0
        ).to_dict()
    current = LabState.from_dict(st.session_state["lab_state_dict"])

    st.subheader("کنترل‌های زندهٔ LabState")
    lc1, lc2, lc3 = st.columns(3)
    with lc1:
        duration = st.number_input(
            "مدت آزمایش (ساعت)",
            min_value=0.5,
            max_value=24.0,
            step=0.5,
            value=float(current.duration_hours),
        )
        dt_minutes = st.number_input(
            "گام زمانی (دقیقه)",
            min_value=1.0,
            max_value=120.0,
            step=1.0,
            value=float(current.dt_minutes),
        )
        initial_indoor = st.number_input(
            "دمای اولیه داخل (°C)", value=float(current.initial_indoor_c)
        )
        ua_value = st.number_input(
            "UA اتاق (W/K)", min_value=1.0, value=float(current.ua_w_per_k)
        )
    with lc2:
        capacity = st.number_input(
            "ظرفیت سرمایش (W)",
            min_value=100.0,
            value=float(current.cooling_capacity_w),
        )
        input_power = st.number_input(
            "توان ورودی (W)", min_value=10.0, value=float(current.input_power_w)
        )
        setpoint_value = st.number_input(
            "ست‌پوینت (°C)", value=float(current.occupied_setpoint_c)
        )
        ach_value = st.number_input(
            "نفوذ هوا ACH",
            min_value=0.0,
            max_value=20.0,
            step=0.1,
            value=float(current.infiltration_ach),
        )
    with lc3:
        ac_kind = st.selectbox(
            "نوع کولر",
            ["fixed_speed", "inverter"],
            index=1 if current.ac_kind == "inverter" else 0,
            format_func=lambda x: "دورثابت" if x == "fixed_speed" else "اینورتر",
        )
        controller_value = st.selectbox(
            "کنترلر آزمایش تکی",
            ["legacy", "pid", "mpc"],
            index=["legacy", "pid", "mpc"].index(current.controller_type)
            if current.controller_type in ("legacy", "pid", "mpc")
            else 0,
            format_func=lambda x: {
                "legacy": "ترموستات (Legacy)",
                "pid": "PID",
                "mpc": "MPC",
            }[x],
        )
        tariff_flat = st.number_input(
            "تعرفه تخت (واحد پول/kWh)",
            min_value=0.0,
            value=float(current.tariff_per_kwh),
        )
        tariff_peak = st.number_input(
            "تعرفه اوج نمونه ۱۲ تا ۱۸ (واحد پول/kWh؛ ۰ یعنی بدون نوار اوج)",
            min_value=0.0,
            value=0.0,
        )
        tariff_preset = st.selectbox(
            "پریست تعرفه",
            options=["user_flat", "supply_1405", "household_1405"],
            format_func=lambda x: {
                "user_flat": "تخت کاربر (ورودی بالا)",
                "supply_1405": "هزینه تأمین توانیر ۱۴۰۵ (تخت، REFERENCE_DATA)",
                "household_1405": "خانگی پلکانی ۱۴۰۵ (ماشین‌حساب ماهانه)",
            }[x],
            key="lab_tariff_preset",
        )
        weather_options = ["synthetic", *WEATHER_PROFILE_LABELS_FA]
        if "lab_weather_mode" not in st.session_state:
            st.session_state["lab_weather_mode"] = "synthetic"
        if st.session_state["lab_weather_mode"] not in weather_options:
            st.session_state["lab_weather_mode"] = "synthetic"
        weather_mode = st.selectbox(
            "پروفایل آب‌وهوا",
            options=weather_options,
            format_func=lambda x: (
                "سنتیک (پروفایل دستی آزمایشگاه)"
                if x == "synthetic"
                else f"EPW — {WEATHER_PROFILE_LABELS_FA[x]}"
            ),
            key="lab_weather_mode",
        )
        if weather_mode != "synthetic":
            st.caption(
                f"حالت EPW: رکوردها از رکورد {EPW_LAB_START_INDEX} پروفایل "
                f"«{WEATHER_PROFILE_LABELS_FA[weather_mode]}» شروع می‌شوند "
                "(شروع میانه ژوئیه، ASSUMED)."
            )
    dc1, dc2, dc3 = st.columns(3)
    with dc1:
        length_value = st.number_input(
            "طول اتاق (m)", min_value=0.5, value=float(current.length_m)
        )
    with dc2:
        width_value = st.number_input(
            "عرض اتاق (m)", min_value=0.5, value=float(current.width_m)
        )
    with dc3:
        height_value = st.number_input(
            "ارتفاع اتاق (m)", min_value=0.5, value=float(current.height_m)
        )

    st.subheader("محیط مجازی و یونیت خارجی")
    st.caption(
        "صحنه سه‌بعدی تعاملی (Three.js) در نسخه وب صفحات گیت‌هاب است؛ "
        "کنترل‌های زیر همان پارامترهای موتور را تنظیم می‌کنند."
    )
    _preset_records = load_device_records()
    _preset_ids = [device_preset_id(r) for r in _preset_records]
    _preset_choice = st.selectbox(
        "پریست دستگاه از دیتابیس سازگاری",
        options=["", *_preset_ids],
        index=0,
        format_func=lambda x: (
            "بدون پریست (مقادیر دستی بالا)"
            if x == ""
            else device_preset_label(find_device_preset(_preset_records, x) or {})
        ),
        key="lab_device_preset",
    )
    _preset_upd: dict[str, Any] = {}
    if _preset_choice:
        _rec = find_device_preset(_preset_records, _preset_choice)
        if _rec is not None:
            _preset_upd = device_preset_updates(_rec)
            if _preset_upd.get("unknowns"):
                st.caption(
                    "فیلدهای UNKNOWN در دیتابیس (حدس زده نمی‌شوند): "
                    + "، ".join(str(u) for u in _preset_upd["unknowns"])
                )
    vc1, vc2, vc3 = st.columns(3)
    with vc1:
        ac_mode_value = st.selectbox(
            "مود دستگاه",
            ["cool", "dry", "fan"],
            index=["cool", "dry", "fan"].index(current.ac_mode)
            if current.ac_mode in ("cool", "dry", "fan")
            else 0,
            format_func=lambda x: {
                "cool": "سرمایش",
                "dry": "رطوبت‌گیری",
                "fan": "فقط فن",
            }[x],
        )
        exposure_value = st.selectbox(
            "یونیت خارجی در",
            ["neutral", "sun", "partial", "shade"],
            index=["neutral", "sun", "partial", "shade"].index(
                current.outdoor_unit_exposure
            )
            if current.outdoor_unit_exposure in ("neutral", "sun", "partial", "shade")
            else 0,
            format_func=lambda x: {
                "neutral": "خنثی (بدون اصلاح ریزاقلیم)",
                "sun": "آفتاب کامل",
                "partial": "آفتاب جزئی",
                "shade": "سایه",
            }[x],
        )
        canopy_value = st.checkbox(
            "سایبان باز روی یونیت خارجی", value=bool(current.outdoor_canopy)
        )
        clearance_value = st.slider(
            "فاصله آزاد گردش هوا (۰ تا ۱)",
            0.0,
            1.0,
            float(current.outdoor_clearance_factor),
            step=0.1,
        )
    with vc2:
        win_open_value = st.slider(
            "بازشدن پنجره (۰ تا ۱)",
            0.0,
            1.0,
            float(current.window_open_fraction),
            step=0.1,
        )
        curtain_value = st.slider(
            "بسته‌بودن پرده (۰ تا ۱)",
            0.0,
            1.0,
            float(current.curtain_fraction),
            step=0.1,
        )
        floor_value = st.number_input(
            "طبقه ساختمان",
            min_value=0,
            max_value=50,
            step=1,
            value=int(current.floor_level),
        )
        pipe_value = st.number_input(
            "طول لوله رفت‌وبرگشت (m)",
            min_value=0.5,
            value=float(current.pipe_length_m),
        )
    with vc3:
        voltage_value = st.number_input(
            "ولتاژ ورودی (V)",
            min_value=100.0,
            max_value=300.0,
            value=float(current.supply_voltage_v),
        )
        pf_value = st.number_input(
            "ضریب توان", min_value=0.1, max_value=1.0, value=float(current.power_factor)
        )
        cable_len_value = st.number_input(
            "طول کابل (m)", min_value=0.0, value=float(current.cable_length_m)
        )
        adjacent_below_value = st.selectbox(
            "فضای زیر اتاق",
            ["exterior", "conditioned", "ground"],
            index=["exterior", "conditioned", "ground"].index(current.adjacent_below)
            if current.adjacent_below in ("exterior", "conditioned", "ground")
            else 0,
            format_func=lambda x: {
                "exterior": "بیرون",
                "conditioned": "فضای مشروط (24°C)",
                "ground": "زمین (18°C)",
            }[x],
        )

    state = LabState.from_dict(
        {
            **st.session_state["lab_state_dict"],
            "duration_hours": float(duration),
            "dt_minutes": float(dt_minutes),
            "initial_indoor_c": float(initial_indoor),
            "ua_w_per_k": float(ua_value),
            "cooling_capacity_w": float(
                _preset_upd.get("cooling_capacity_w", capacity)
            ),
            "input_power_w": float(_preset_upd.get("input_power_w", input_power)),
            "power_unknown": bool(_preset_upd.get("power_unknown", False)),
            "occupied_setpoint_c": float(setpoint_value),
            "infiltration_ach": float(ach_value),
            "length_m": float(length_value),
            "width_m": float(width_value),
            "height_m": float(height_value),
            "ac_kind": str(_preset_upd.get("ac_kind", ac_kind)),
            "ac_mode": ac_mode_value,
            "outdoor_unit_exposure": exposure_value,
            "outdoor_canopy": bool(canopy_value),
            "outdoor_clearance_factor": float(clearance_value),
            "window_open_fraction": float(win_open_value),
            "curtain_fraction": float(curtain_value),
            "floor_level": int(floor_value),
            "adjacent_below": adjacent_below_value,
            "pipe_length_m": float(pipe_value),
            "supply_voltage_v": float(
                _preset_upd.get("supply_voltage_v", voltage_value)
            ),
            "power_factor": float(pf_value),
            "cable_length_m": float(cable_len_value),
            "device_preset_id": _preset_choice,
            "controller_type": controller_value,
            "tariff_per_kwh": float(tariff_flat),
            "weather_profile": (
                weather_mode if weather_mode != "synthetic" else current.weather_profile
            ),
        }
    )
    use_epw_profile = weather_mode != "synthetic"
    effective_flat: float | None = None
    if tariff_preset == "supply_1405":
        effective_flat = float(IRAN_1405_SUPPLY_COST_IRR_PER_KWH)
        st.caption(
            "پریست تأمین ۱۴۰۵: نرخ تخت "
            f"{IRAN_1405_SUPPLY_COST_IRR_PER_KWH:,.0f} ریال/kWh "
            "(ابلاغیه ۱۴۰۴/۱۱۰۴۰۶/۱۰۰، لازم‌الاجرا از ۱۴۰۵-۰۲-۰۱، "
            "REFERENCE_DATA)؛ هزینه تأمین است، نه قبض نهایی خانوار."
        )
    validation_errors = state.validate()
    if validation_errors:
        for _err in validation_errors:
            st.error(_err)
    else:
        st.session_state["lab_state_dict"] = state.to_dict()

    if st.button("▶️ اجرای آزمایش تکی", use_container_width=True):
        try:
            lab_rows, lab_summary = _run_lab_case(
                state, use_epw_profile=use_epw_profile
            )
            st.session_state["lab_last_rows"] = lab_rows
            st.session_state["lab_last_summary"] = lab_summary
        except Exception as exc:  # noqa: BLE001
            st.error(f"خطا در اجرای آزمایش: {exc}")

    last_rows: list = st.session_state.get("lab_last_rows") or []
    last_summary: dict = st.session_state.get("lab_last_summary") or {}
    _card_cols = st.columns(4)
    with _card_cols[0]:
        _metric(
            "انرژی آخرین اجرا (kWh)",
            f"{last_summary['energy_kwh']:.3f}"
            if last_summary.get("energy_kwh") is not None
            else "UNKNOWN",
        )
    with _card_cols[1]:
        _metric(
            "میانگین دمای داخل (°C)",
            f"{last_summary['mean_indoor_c']:.2f}"
            if last_summary.get("mean_indoor_c") is not None
            else "—",
        )
    cost_value = (
        _lab_run_cost(
            state,
            last_rows,
            float(tariff_peak),
            flat_override=effective_flat,
        )
        if last_rows
        else None
    )
    with _card_cols[2]:
        _metric(
            "هزینه برآوردی اجرا",
            f"{cost_value:.2f}" if cost_value is not None else "UNKNOWN",
        )
    peak_current_text = "—"
    _summary_elec = last_summary.get("electrical") or {}
    if _summary_elec.get("evidence_level") == "SIMULATED":
        peak_current_text = f"{float(_summary_elec['peak_current_a']):.2f} A"
        _drop = _summary_elec.get("peak_voltage_drop_v")
        if _drop is not None:
            peak_current_text += f" · افت ولتاژ {float(_drop):.1f}V"
    elif last_rows and electrical_load_summary is not None:
        _powers = [r["power_w"] for r in last_rows if r.get("power_w") is not None]
        _dts = [float(r["dt_h"]) for r in last_rows if r.get("power_w") is not None]
        if _powers:
            _elec = electrical_load_summary(_powers, _dts)
            peak_current_text = f"{_elec['peak_current_a']:.2f} A"
    with _card_cols[3]:
        _metric("جریان پیک تقریبی", peak_current_text)

    if tariff_preset == "household_1405":
        st.subheader("ماشین‌حساب تعرفه خانگی پلکانی ۱۴۰۵ (تا الگوی مصرف)")
        hc1, hc2, hc3 = st.columns(3)
        with hc1:
            household_region = st.selectbox(
                "منطقه خانگی (۱۴۰۵)",
                options=list(HOUSEHOLD_REGION_LABELS_FA),
                format_func=lambda r: HOUSEHOLD_REGION_LABELS_FA[r],
                key="lab_household_region",
            )
        with hc2:
            household_hot = st.checkbox(
                "ماه گرم منطقه", value=True, key="lab_household_hot"
            )
        with hc3:
            household_monthly_kwh = st.number_input(
                "مصرف ماهانه متوسط (kWh/month)",
                min_value=0.0,
                value=300.0,
                step=10.0,
                key="lab_household_monthly_kwh",
            )
        try:
            household_result = household_tariff_1405(
                household_region,
                bool(household_hot),
                float(household_monthly_kwh),
            )
            st.dataframe(
                pd.DataFrame(household_result["bands"]), use_container_width=True
            )
            _metric(
                "هزینه ماهانه برآوردی خانوار",
                f"{float(household_result['total_cost_irr']):,.0f}",
                "ریال",
            )
            st.caption(
                "برچسب REFERENCE_DATA؛ ابلاغیه "
                "۱۴۰۴/۱۱۰۴۰۶/۱۰۰، لازم‌الاجرا از ۱۴۰۵-۰۲-۰۱. فقط جداول "
                "«تا الگوی مصرف»؛ مصرف بالاتر از حد جدول خطا می‌دهد "
                "(جداول پرمصرف بند ۱-۲ هنوز پیاده نشده‌اند، فاز 5c)."
            )
        except ValueError as exc:
            st.warning(f"محاسبه خانگی ممکن نیست: {exc}")

    st.subheader("آزمایش‌های کنترلر و پارامتر")
    exp_cols = st.columns(3)
    experiments: dict = st.session_state.get("lab_experiments") or {}
    with exp_cols[0]:
        if st.button("⚖️ مقایسه کنترلرها", use_container_width=True):
            try:
                controller_rows = []
                for ctl in ("legacy", "pid", "mpc"):
                    c_rows, c_summary = _run_lab_case(
                        state,
                        use_epw_profile=use_epw_profile,
                        controller_type=ctl,
                    )
                    controller_rows.append(_lab_experiment_row(ctl, c_summary))
                    if ctl == state.controller_type:
                        st.session_state["lab_last_rows"] = c_rows
                        st.session_state["lab_last_summary"] = c_summary
                experiments = {
                    **experiments,
                    "مقایسه کنترلرها": controller_rows,
                }
                st.session_state["lab_experiments"] = experiments
            except Exception as exc:  # noqa: BLE001
                st.error(f"خطا در مقایسه کنترلرها: {exc}")
    with exp_cols[1]:
        if st.button("🧱 آزمایش عایق‌کاری UA", use_container_width=True):
            try:
                ua_rows = []
                for factor in (0.5, 1.0, 2.0):
                    u_rows, u_summary = _run_lab_case(
                        state,
                        use_epw_profile=use_epw_profile,
                        ua_w_per_k=float(state.ua_w_per_k) * factor,
                    )
                    ua_rows.append(_lab_experiment_row(f"UA x{factor}", u_summary))
                    if factor == 1.0:
                        st.session_state["lab_last_rows"] = u_rows
                        st.session_state["lab_last_summary"] = u_summary
                experiments = {
                    **experiments,
                    "آزمایش عایق‌کاری UA": ua_rows,
                }
                st.session_state["lab_experiments"] = experiments
            except Exception as exc:  # noqa: BLE001
                st.error(f"خطا در آزمایش عایق‌کاری: {exc}")
    with exp_cols[2]:
        if st.button("🌡️ آزمایش ست‌پوینت", use_container_width=True):
            try:
                sp_rows = []
                for sp in (24.0, 25.0, 26.0, 27.0):
                    s_rows, s_summary = _run_lab_case(
                        state,
                        use_epw_profile=use_epw_profile,
                        occupied_setpoint_c=sp,
                    )
                    sp_rows.append(_lab_experiment_row(f"{sp:g} C", s_summary))
                    if sp == float(state.occupied_setpoint_c):
                        st.session_state["lab_last_rows"] = s_rows
                        st.session_state["lab_last_summary"] = s_summary
                experiments = {
                    **experiments,
                    "آزمایش ست‌پوینت": sp_rows,
                }
                st.session_state["lab_experiments"] = experiments
            except Exception as exc:  # noqa: BLE001
                st.error(f"خطا در آزمایش ست‌پوینت: {exc}")

    experiments = st.session_state.get("lab_experiments") or {}
    for exp_title, exp_rows in experiments.items():
        st.markdown(f"**آزمایش: {exp_title}**")
        df_exp = pd.DataFrame(exp_rows)
        st.dataframe(df_exp, use_container_width=True)
        st.plotly_chart(
            build_experiment_energy_figure(df_exp, exp_title),
            use_container_width=True,
        )

    if last_rows:
        df_last = pd.DataFrame(last_rows)
        st.plotly_chart(build_temperature_figure(df_last), use_container_width=True)

    st.subheader("کارت خورشیدی NOAA — کاشان (ESTIMATED برای آسمان صاف)")
    if solar_position is not None and clearsky_irradiance is not None:
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            solar_lat = st.number_input(
                "عرض جغرافیایی (درجه)",
                min_value=-90.0,
                max_value=90.0,
                value=33.98,
            )
        with sc2:
            solar_lon = st.number_input(
                "طول جغرافیایی (درجه)",
                min_value=-180.0,
                max_value=180.0,
                value=51.44,
            )
        with sc3:
            solar_date = st.date_input("تاریخ خورشید", value=date(2026, 7, 1))
            solar_time_value = st.time_input("زمان UTC خورشید", value=time(12, 0))
        try:
            solar_dt = datetime.combine(solar_date, solar_time_value, tzinfo=UTC)
            position = solar_position(solar_dt, float(solar_lat), float(solar_lon))
            sky = clearsky_irradiance(solar_dt, float(solar_lat), float(solar_lon))
            _am = sky.air_mass
            _am_text = "∞" if math.isinf(_am) else f"{_am:.2f}"
            _solar_cols = st.columns(4)
            with _solar_cols[0]:
                _metric("ارتفاع خورشید (°)", f"{position.elevation_deg:.1f}")
            with _solar_cols[1]:
                _metric("سمت خورشید (°)", f"{position.azimuth_deg:.1f}")
            with _solar_cols[2]:
                _metric("GHI آسمان صاف (W/m²)", f"{sky.ghi_w_m2:.0f}")
            with _solar_cols[3]:
                _metric("DNI آسمان صاف (W/m²)", f"{sky.dni_w_m2:.0f}")
            st.caption(
                f"میل خورشیدی: {position.declination_deg:.2f}° • "
                f"جرم هوا: {_am_text} • تابش فرازمینی: "
                f"{sky.extraterrestrial_w_m2:.0f} W/m² (NOAA/Spencer، آفلاین)"
            )
        except Exception as exc:  # noqa: BLE001
            st.error(f"محاسبه خورشیدی ناموفق: {exc}")

    st.subheader("جریان‌های حرارتی در حالت پایا (هوای بیرون ۳۸°C)")
    if steady_state_indoor_c is not None:
        volume = float(state.length_m) * float(state.width_m) * float(state.height_m)
        t_steady = steady_state_indoor_c(
            38.0,
            float(state.ua_w_per_k),
            volume,
            float(state.infiltration_ach),
            float(state.internal_gain_w_occupied),
            float(state.solar_gain_w_peak),
        )
        _thermal_cols = st.columns(4)
        with _thermal_cols[0]:
            _metric("دمای تعادل پایا (°C)", f"{t_steady:.2f}")
        with _thermal_cols[1]:
            _metric("حجم اتاق (m³)", f"{volume:.1f}")
        with _thermal_cols[2]:
            _metric("بار داخلی (W)", f"{state.internal_gain_w_occupied:.0f}")
        with _thermal_cols[3]:
            _metric("بار خورشیدی اوج (W)", f"{state.solar_gain_w_peak:.0f}")

    st.subheader("دوقلوی دیجیتال اتاق (SIMULATED)")
    if build_room_figure is not None:
        last_rows_now: list = st.session_state.get("lab_last_rows") or []
        ac_last_on = bool(last_rows_now and last_rows_now[-1].get("compressor_on"))
        fig_3d = build_room_figure(
            length_m=float(state.length_m),
            width_m=float(state.width_m),
            height_m=float(state.height_m),
            indoor_temp_c=(
                float(last_summary["final_indoor_c"])
                if last_summary.get("final_indoor_c") is not None
                else None
            ),
            setpoint_c=float(state.occupied_setpoint_c),
            ac_on=ac_last_on,
            occupants=int(state.occupants),
            window_open_fraction=float(state.window_open_fraction),
            floor_level=int(state.floor_level),
            outdoor_canopy=bool(state.outdoor_canopy),
        )
        st.plotly_chart(fig_3d, use_container_width=True)
        st.caption(
            "پیش‌نمایش Plotly؛ صحنه تعاملی کامل (چرخش، خورشید واقعی، کلیک روی اجزا) "
            "در نسخه وب سه‌بعدی (GitHub Pages) است."
        )

    if experiments and build_lab_pdf_bytes is not None:
        try:
            pdf_bytes = build_lab_pdf_bytes(
                state=state.to_dict(),
                experiments=experiments,
                last_rows=last_rows or None,
            )
            st.download_button(
                "⬇️ دانلود گزارش PDF آزمایش‌ها",
                data=pdf_bytes,
                file_name="horus_lab_report.pdf",
                mime="application/pdf",
            )
        except Exception as exc:  # noqa: BLE001
            st.warning(f"ساخت PDF انجام نشد: {exc}")


# =====================================================================
# صفحه: راهنمای کار و معماری HORUS
# =====================================================================
def page_guide() -> None:
    st.title("📖 راهنمای کار و معماری HORUS")
    st.caption(
        "گردش کار کامل سامانه، معماری ماژول‌ها، برچسب‌های شواهد و محدودیت‌های صادقانهٔ خروجی‌ها. "
        "همهٔ خروجی‌ها SIMULATED هستند مگر با دادهٔ REAL_MEASURED."
    )

    st.subheader("۱) گردش کار کاربر")
    st.markdown(
        "۱. در صفحهٔ «ثبت دستگاه»، کولر را با سازنده، مدل، ظرفیت و نوع کمپرسور ثبت کنید.\n"
        "۲. در «ورودی داده»، دادهٔ واقعی (CSV/XLSX/JSON) را وارد و نگاشت ستون‌ها را بررسی کنید؛ "
        "یا از آب‌وهوای EPW کاشان استفاده کنید.\n"
        "۳. در «شبیه‌سازی»، مدت، گام زمانی، تنظیمات اتاق و کنترلر (Legacy/PID/MPC/Adaptive/Economizer) را انتخاب و اجرا کنید.\n"
        "۴. نتایج انرژی، دما و آسایش را در «گزارشات» ببینید و با مبنا مقایسه کنید.\n"
        "۵. با دادهٔ اندازه‌گیری‌شدهٔ واقعی، مدل را در بخش کالیبراسیون ارزیابی کنید (ASHRAE Guideline 14).\n"
        "۶. در «تحلیل عدم‌قطعیت»، حساسیت انرژی به پارامترهای فرضی را با Monte Carlo بسنجید."
    )

    st.subheader("۲) معماری موتور شبیه‌سازی")
    st.markdown(
        "- **مدل حرارتی اتاق:** `Room` پایهٔ 1R1C و `EnhancedRoom` پیشرفته (رطوبت، نفوذ هوا، بار نهان).\n"
        "- **مدل کولر:** `FixedSpeedAC`/`InverterAC` پایه و نسخه‌های `Enhanced`؛ حالت‌ها: OFF/COOL/HEAT/FAN/DRY.\n"
        "- **کنترلرها:** Legacy (ترموستات)، PID، MPC، ست‌پوینت تطبیقی و Economizer.\n"
        "- **آب‌وهوا:** پارسر EPW (شش شهر TMYx کاشان/تهران/اهواز/بندرعباس/رشت/مشهد، هرکدام ۸۷۶۰ ردیف) و CSV کاربر با درون‌یابی زمانی بر اساس timestamp.\n"
        "- **نمای سه‌بعدی:** پیش‌نمایش Plotly از `acsim/visual3d.py` (داخل صفحهٔ شبیه‌سازی؛ دادهٔ SIMULATED)."
    )

    st.subheader("۳) محدودیت مهم MPC")
    st.markdown(
        "خروجی کسری MPC روی کولر دورثابت، **میانگین‌گیری duty-cycle درون هر گام زمانی** است، "
        "نه مدولاسیون واقعی کمپرسور. پارامترهای PID/MPC تا زمان کالیبراسیون با دادهٔ واقعی "
        "برچسب **ASSUMED** دارند و نباید مبنای ادعای صرفه‌جویی واقعی باشند."
    )

    st.subheader("۴) کالیبراسیون و ASHRAE Guideline 14")
    st.markdown(
        "معیارهای NMBE و CVRMSE با `dof = n − p` محاسبه می‌شوند (p = تعداد پارامترهای کالیبراسیون). "
        "آستانه‌های ساعتی (|NMBE| ≤ ۱۰٪، CVRMSE ≤ ۳۰٪) و ماهانه (|NMBE| ≤ ۵٪، CVRMSE ≤ ۱۵٪) "
        "از مرجع ثانویه گرفته شده‌اند و تا تأیید نهایی متن استاندارد، **REFERENCE_DATA** محسوب می‌شوند."
    )

    st.subheader("۵) برچسب‌های شواهد (provenance)")
    st.dataframe(
        pd.DataFrame(
            [
                ("REAL_MEASURED", "اندازه‌گیری واقعی سخت‌افزار/توان‌سنج"),
                ("SIMULATED", "خروجی موتور شبیه‌سازی"),
                ("ASSUMED", "فرض ورودی کالیبره‌نشده"),
                ("REFERENCE_DATA", "دادهٔ مرجع منتشرشده (مثل EPW)"),
                ("USER_PROVIDED", "دادهٔ واردشده توسط کاربر"),
                ("SYNTHETIC", "دادهٔ مصنوعی آزمایشی"),
                ("ESTIMATED", "برآورد محاسباتی از روی دادهٔ دیگر"),
                ("INFERRED", "استنتاج‌شده از چند منبع"),
                ("UNKNOWN", "قابل‌محاسبه نیست (مثل توان ورودی نامشخص)"),
            ],
            columns=["برچسب", "معنا"],
        ),
        use_container_width=True,
    )
    st.caption(
        "منشأ داده (provenance) از سطح اعتماد جدا نگه داشته می‌شود: "
        "CONFIRMED / PROTOCOL_VERIFIED / ASSUMED / UNKNOWN / REJECTED."
    )

    st.subheader("۶) وضعیت ESP32 و IR")
    st.markdown(
        "آداپتورهای IR فقط پِیلود را سریال‌سازی می‌کنند و ارسال فیزیکی stub است؛ "
        "فریم‌ور ESP32 (`firmware/esp32_ac_node`) مرجع و کامپایل‌نشده است. "
        "بنابراین هیچ سازگاری سخت‌افزاری یا دادهٔ REAL_MEASURED ادعا نمی‌شود."
    )

    st.subheader("۷) گزارش اجرای زندهٔ توسعه")
    st.markdown(
        "وضعیت توسعهٔ نرم‌افزار (نه اندازه‌گیری فیزیکی) در `LIVE_EXECUTION_REPORT.md`، "
        "`execution_status.json` و `activity_log.jsonl` ثبت می‌شود و کارت «وضعیت اجرای زندهٔ پروژه» "
        "در داشبورد اصلی همان داده را نمایش می‌دهد."
    )


# =====================================================================
# ناوبری اصلی
# =====================================================================
def main() -> None:
    st.sidebar.title("❄️ HORUS AC Energy Management")
    st.sidebar.caption("داشبورد فارسی — اجرای محلی (ویندوز)")
    st.sidebar.selectbox(
        "🎨 حالت نمایش",
        ["☀️ روز", "🌙 شب"],
        key="theme_mode",
    )

    tabs = [
        "داشبورد",
        "ثبت دستگاه",
        "ورودی داده",
        "شبیه‌سازی",
        "گزارشات",
        "تحلیل عدم‌قطعیت",
        "آزمایشگاه مهندسی",
        "راهنمای کار و معماری HORUS",
        "تنظیمات",
    ]
    icons = {
        "داشبورد": "📊",
        "ثبت دستگاه": "📋",
        "ورودی داده": "📥",
        "شبیه‌سازی": "🧪",
        "گزارشات": "📊",
        "تحلیل عدم‌قطعیت": "🎲",
        "آزمایشگاه مهندسی": "🔬",
        "راهنمای کار و معماری HORUS": "📖",
        "تنظیمات": "⚙️",
    }

    choice = st.sidebar.radio(
        "فهرست", tabs, format_func=lambda x: f"{icons.get(x, '')} {x}"
    )
    st.session_state.active_tab = choice

    st.sidebar.divider()
    st.sidebar.caption("نسخه: v0.1 — توسعه فعال")
    st.sidebar.caption(
        "⚠️ تمام خروجی‌ها شبیه‌سازی هستند مگر اینکه از داده‌های اندازه‌گذاری شده استفاده شود."
    )

    st.markdown(
        '<div class="horus-banner">'
        '<div class="horus-banner-title">'
        "❄️🏠 ماژول شبیه‌سازی‌شده — علیرضا دستمالبافی ⚡📊"
        "</div>"
        '<div class="horus-banner-sub">'
        "مدیریت انرژی کولر گازی HORUS • همه خروجی‌ها SIMULATED"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    if choice == "داشبورد":
        page_dashboard()
    elif choice == "ثبت دستگاه":
        page_device_registry()
    elif choice == "ورودی داده":
        page_data_import()
    elif choice == "شبیه‌سازی":
        page_simulation()
    elif choice == "گزارشات":
        page_reports()
    elif choice == "تحلیل عدم‌قطعیت":
        page_uncertainty()
    elif choice == "آزمایشگاه مهندسی":
        page_lab()
    elif choice == "راهنمای کار و معماری HORUS":
        page_guide()
    elif choice == "تنظیمات":
        page_settings()


if __name__ == "__main__":
    main()
