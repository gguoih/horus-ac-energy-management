"""گزارش PDF آزمایش‌های آزمایشگاه مهندسی — فقط با matplotlib موجود.

برچسب‌های PDF انگلیسی هستند چون فونت پیش‌فرض matplotlib شکل‌دهی حروف
فارسی را پشتیبانی نمی‌کند؛ اعداد و نتایج عیناً از نتایج شبیه‌سازی
(SIMULATED) می‌آیند و هیچ داده اندازه‌گیری‌شده‌ای ادعا نمی‌شود.
"""

from __future__ import annotations

import io
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

matplotlib.use("Agg")

_ENGLISH_TITLES = {
    "مقایسه کنترلرها": "Controller comparison",
    "آزمایش عایق‌کاری UA": "Insulation UA sweep",
    "آزمایش ست‌پوینت": "Setpoint sweep",
}


def _fmt(value: Any) -> str:
    if value is None:
        return "UNKNOWN"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def build_lab_pdf_bytes(
    *,
    state: dict[str, Any],
    experiments: dict[str, list[dict[str, Any]]],
    last_rows: list[dict[str, Any]] | None = None,
) -> bytes:
    buffer = io.BytesIO()
    with PdfPages(buffer) as pdf:
        lines = [
            "HORUS Engineering Lab - Experiment Report",
            "All results SIMULATED with ASSUMED parameters (not measured).",
            "",
            f"duration_hours={_fmt(state.get('duration_hours'))}",
            f"dt_minutes={_fmt(state.get('dt_minutes'))}",
            f"initial_indoor_c={_fmt(state.get('initial_indoor_c'))}",
            f"ua_w_per_k={_fmt(state.get('ua_w_per_k'))}",
            f"cooling_capacity_w={_fmt(state.get('cooling_capacity_w'))}",
            f"input_power_w={_fmt(state.get('input_power_w'))}",
            f"occupied_setpoint_c={_fmt(state.get('occupied_setpoint_c'))}",
            f"tariff_per_kwh={_fmt(state.get('tariff_per_kwh'))}",
        ]
        for key, rows in experiments.items():
            title = _ENGLISH_TITLES.get(key, "Experiment")
            lines.append("")
            lines.append(f"Experiment: {title}")
            for row in rows:
                lines.append(
                    "  "
                    f"{row.get('label')}: "
                    f"energy_kwh={_fmt(row.get('energy_kwh'))}, "
                    f"mean_indoor_c={_fmt(row.get('mean_indoor_c'))}, "
                    f"overtemp_ch={_fmt(row.get('occupied_overtemp_degree_hours'))}"
                )
        fig, ax = plt.subplots(figsize=(8.27, 11.69))
        ax.axis("off")
        ax.text(
            0.04,
            0.97,
            "\n".join(lines),
            va="top",
            ha="left",
            fontsize=10,
            family="monospace",
        )
        pdf.savefig(fig)
        plt.close(fig)

        for key, rows in experiments.items():
            if not rows:
                continue
            title = _ENGLISH_TITLES.get(key, "Experiment")
            fig, ax = plt.subplots(figsize=(8.27, 4.2))
            labels = [str(row.get("label")) for row in rows]
            values = [
                float(row["energy_kwh"]) if row.get("energy_kwh") is not None else 0.0
                for row in rows
            ]
            ax.bar(labels, values)
            ax.set_ylabel("Energy (kWh)")
            ax.set_title(f"{title} - energy comparison (SIMULATED)")
            fig.tight_layout()
            pdf.savefig(fig)
            plt.close(fig)

        if last_rows:
            times = [float(row["time_h"]) for row in last_rows]
            indoor = [float(row["indoor_c"]) for row in last_rows]
            fig, ax = plt.subplots(figsize=(8.27, 4.2))
            ax.plot(times, indoor, marker="o", markersize=3)
            ax.set_xlabel("Time (h)")
            ax.set_ylabel("Indoor temperature (C)")
            ax.set_title("Last lab run - indoor temperature (SIMULATED)")
            fig.tight_layout()
            pdf.savefig(fig)
            plt.close(fig)
    return buffer.getvalue()
