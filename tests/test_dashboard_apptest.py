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


def test_all_pages_load_without_exception() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=90).run()
    for page in (
        "داشبورد",
        "ثبت دستگاه",
        "ورودی داده",
        "شبیه‌سازی",
        "گزارشات",
        "تحلیل عدم‌قطعیت",
        "آزمایشگاه مهندسی",
        "راهنمای کار و معماری HORUS",
        "تنظیمات",
    ):
        at.sidebar.radio[0].set_value(page).run()
        assert len(at.exception) == 0, page


def _set_number_input(at: AppTest, label_part: str, value: float) -> None:
    for widget in at.number_input:
        if label_part in widget.label:
            widget.set_value(value)
            return
    raise AssertionError(f"ورودی «{label_part}» یافت نشد")


def _click_button(at: AppTest, label_part: str) -> None:
    for button in at.button:
        if label_part in button.label:
            button.click().run()
            return
    raise AssertionError(f"دکمه «{label_part}» یافت نشد")


def test_simulation_run_via_ui() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    at.sidebar.radio[0].set_value("شبیه‌سازی").run()
    _set_number_input(at, "مدت شبیه‌سازی", 2)
    _set_number_input(at, "گام زمانی", 60)
    at.run()
    _click_button(at, "مبنا (Baseline)")
    assert len(at.exception) == 0
    assert at.session_state["simulation_results"]


def test_uncertainty_page_runs_monte_carlo() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    at.sidebar.radio[0].set_value("تحلیل عدم‌قطعیت").run()
    assert len(at.exception) == 0
    _click_button(at, "اجرای Monte Carlo")
    assert len(at.exception) == 0
    assert at.session_state["mc_result"]
    assert len(at.get("plotly_chart")) >= 1
    assert len(at.download_button) >= 2


def test_author_header_and_night_theme_toggle() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=90).run()
    assert len(at.exception) == 0
    markdown_values = [m.value for m in at.markdown]
    assert any("علیرضا دستمالبافی" in value for value in markdown_values)
    for widget in at.sidebar.selectbox:
        if "حالت نمایش" in widget.label:
            widget.set_value("🌙 شب")
            break
    at.run()
    assert len(at.exception) == 0
    assert any("#1E1B4B" in m.value for m in at.markdown)


def test_dashboard_shows_live_status_card() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=90).run()
    assert len(at.exception) == 0
    assert any("فاز فعلی" in metric.label for metric in at.metric)


def test_lab_page_runs_controller_comparison() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=180).run()
    at.sidebar.radio[0].set_value("آزمایشگاه مهندسی").run()
    assert len(at.exception) == 0
    _click_button(at, "مقایسه کنترلرها")
    assert len(at.exception) == 0
    assert at.session_state["lab_experiments"]
    assert len(at.download_button) >= 1


def _set_selectbox(at: AppTest, label_part: str, value: str) -> None:
    for widget in at.selectbox:
        if label_part in widget.label:
            widget.set_value(value)
            return
    raise AssertionError(f"سلکت‌باکس «{label_part}» یافت نشد")


def test_lab_weather_profile_and_household_tariff_ui() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=180).run()
    at.sidebar.radio[0].set_value("آزمایشگاه مهندسی").run()
    assert len(at.exception) == 0
    _set_selectbox(at, "پروفایل آب‌وهوا", "ahvaz")
    at.run()
    assert len(at.exception) == 0
    assert at.session_state["lab_state_dict"]["weather_profile"] == "ahvaz"
    _set_selectbox(at, "پریست تعرفه", "household_1405")
    at.run()
    assert len(at.exception) == 0
    assert len(at.dataframe) >= 1
    _click_button(at, "اجرای آزمایش تکی")
    assert len(at.exception) == 0
    assert at.session_state["lab_last_summary"]
