# ruff: noqa: S101
"""تست دود (smoke) داشبورد Streamlit با AppTest؛ بدون مرورگر واقعی."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


def test_dashboard_loads_without_exception() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=90).run()
    assert len(at.exception) == 0
    assert len(at.sidebar.radio) == 1


def test_simulation_page_shows_3d_preview() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=90).run()
    assert len(at.exception) == 0
    at.sidebar.radio[0].set_value("شبیه‌سازی").run()
    assert len(at.exception) == 0
    assert any("سه‌بعدی" in subheader.value for subheader in at.subheader)
    assert len(at.get("plotly_chart")) >= 1
