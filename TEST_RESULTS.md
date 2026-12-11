# TEST_RESULTS.md — نتایج آزمون‌ها

تاریخ اجرا: ۲۰۲۶-۱۲-۱۱
محیط: Windows، Python 3.13.8 (`.venv/`)
دستور: `.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider`

## نتیجه کلی

- **۲۹۶ passed، ۰ failed** (با و بدون coverage تکرار شد)
- پوشش کد `acsim`: **۹۱٫۰۸٪** (آستانه CI برابر ۸۰٪)
- `ruff check .`: ۰ خطا
- `ruff format --check .`: ۹۶ فایل تمیز
- `main.py`: موفق — ۵ سناریو در `results/` ذخیره شد

## شمارش تست به‌تفکیک فایل

| فایل تست | تعداد |
|----------|-------|
| tests/test_acceptance_e2e.py | 1 |
| tests/test_calibration.py | 23 |
| tests/test_canonical.py | 21 |
| tests/test_dashboard_apptest.py | 8 |
| tests/test_device_db.py | 9 |
| tests/test_electrical.py | 7 |
| tests/test_enhanced.py | 52 |
| tests/test_epw_parser.py | 8 |
| tests/test_esp32_link.py | 20 |
| tests/test_firmware_contract.py | 3 |
| tests/test_ir_protocols.py | 16 |
| tests/test_lab_pdf.py | 2 |
| tests/test_lab_state.py | 6 |
| tests/test_live_report.py | 6 |
| tests/test_models.py | 9 |
| tests/test_mpc_safety.py | 5 |
| tests/test_pages_build.py | 2 |
| tests/test_power_unknown.py | 9 |
| tests/test_solar.py | 9 |
| tests/test_step_schedule.py | 10 |
| tests/test_tariff.py | 6 |
| tests/test_telegram_bot.py | 11 |
| tests/test_thermal_flows.py | 6 |
| tests/test_uncertainty.py | 19 |
| tests/test_visual3d.py | 8 |
| tests/test_weather_csv.py | 20 |
| **مجموع** | **296** |

## پوشش ماژول‌های جدید (این دستور اجرایی)

| ماژول | پوشش |
|-------|-------|
| acsim/lab_state.py | 93% |
| acsim/solar.py | 92% |
| acsim/tariff.py | 87% |
| acsim/electrical.py | 87% |
| acsim/thermal_flows.py | 83% |
| acsim/lab_pdf.py | 94% |
| acsim/live_report.py | 94% |
| **TOTAL (acsim)** | **91.08%** |

## نکات پوشش داشبورد

- `tests/test_dashboard_apptest.py` هر ۹ تب از جمله «آزمایشگاه مهندسی» را بدون exception بار می‌کند.
- مقایسه کنترلرها از UI آزمایشگاه واقعاً اجرا می‌شود و دکمه دانلود PDF در AppTest ظاهر می‌شود.
- اجرای کامل تست‌ها حدود ۴۰–۶۰ ثانیه طول می‌کشد؛ تست‌ها از شبکه و مرورگر واقعی استفاده نمی‌کنند.
