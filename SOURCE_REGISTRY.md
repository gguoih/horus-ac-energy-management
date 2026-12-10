# SOURCE_REGISTRY.md — ثبت منابع کد و داده‌های پروژه AC-ECO

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ایجاد: ۲۰۲۶-۱۲-۰۸

## ۱. کد منبع اصلی پروژه

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `main.py` | نقطه ورودی | اجرای شبیه‌سازی با ۵ سناریو کنترلر | فعال |
| `config.json` | پیکربندی | شبیه‌سازی ۲۴ ساعته کاشان | فعال |
| `acsim/simulation.py` | موتور simulating | Enhanced AC + EPW + Controllers | فعال |
| `acsim/air_conditioner/base.py` | مدل کولر پایه | FixedSpeedAC / InverterAC | فعال (backward-compat) |
| `acsim/air_conditioner/enhanced_ac.py` | مدل کولر پیشرفته | EnhancedFixedSpeedAC / EnhancedInverterAC | فعال |
| `acsim/thermal.py` | مدل حرارتی پایه | Room ۱R1C | فعال (backward-compat) |
| `acsim/thermal/room_model.py` | مدل حرارتی پیشرفته | EnhancedRoom + humidity + infiltration | فعال |
| `acsim/controllers.py` | کنترلرها | PID / MPC / AdaptiveSetpoint / Economizer | فعال |
| `acsim/weather/epw_parser.py` | پارسر آب‌هوایی | EPWParser + load_kashan_weather | فعال |
| `tests/test_models.py` | تست unit | Thermal/AC/Simulation tests | فعال |
| `tests/test_enhanced.py` | تست پیشرفته | EPW/Room/AC/Controllers/Property-based | فعال |

## ۲. داده‌های آب‌هوایی

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw` | داده EPW | ۸۷۶۰ ردیف ، ۰ خطای پارس | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.wea` | داده WEA | نسخه جایگزین EPW | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.stat` | آمار آب‌هوایی | آمار اقلیمی کاشان | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.ddy` | داده DDY | طراحی روز | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.clm` | داده CLM |ีمناخی | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.pvsyst` | داده PVSyst | برای پ�یوست | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.rain` | داده بارش | بارش کاشان |فعال |

## ۳. منابع مرجع

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `reference_unit_24000.json` | مشخصات کولر | واحد مرجع ۲۴۰۰۰ BTU | فعال |
| `reference_unit_24000.previous.json` | نسخه قبلی | مشخصات قبلی واحد | بکاپ |

## ۴. مستندات

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `README_FA.md` | مستندات فارسی | راهنمای پروژه | فعال |
| `SYSTEM_ARCHITECTURE_FA.md` | معماری فارسی | طراحی سیستم | فعال |
| `AUDIT_REPORT_FA.md` | ممیزی قبلی | گزارش ممیزی | فعال |
| `FINAL_AUDIT_REPORT_FA.md` | ممیزی نهایی | گزارش ممیزی نهایی | فعال |
| `HARDWARE_REQUIREMENTS_FA.md` | سخت‌افزار | yêu cats سخت‌افزار | فعال |
| `SAFETY_GUIDE_FA.md` | ایمنی | راهنمای ایمنی | فعال |
| `REAL_TEST_GUIDE_FA.md` | تست واقعی | راهنمای تست میدانی | فعال |
| `source_review.txt` | بررسی کد | مروری بر کد منبع | فعال |
| `PROJECT_AUDIT.md` | ممیزی این جلسه | گزارش ممیزی PHASE 0 | جدید |
| `PROJECT_STATUS.md` | وضعیت فعلی | وضعیت پروژه | جدید |
| `RISK_REGISTER.md` | ثبت ریسک | ریشه ریسک‌ها | جدید |
| `DECISION_LOG.md` | ثبت تصمیمات | تاریخچه تصمیمات | جدید |
| `SOURCE_REGISTRY.md` | ثبت منابع | این فایل | جدید |

## ۵. دایرکتوری‌های بکاپ (عدم استانداردسازی)

| مسیر | توضیحات | توصیه |
|------|----------|-------|
| `acsim_backup/` | بکاپ ماژول acsim | بررسی و آرشیو |
| `backup_before_comfort_model/` | قبل از مدل راحت | بررسی و آرشیو |
| `backup_before_compressor_upgrade/` | قبل از ارتقای کمپرسور | بررسی و آرشیو |
| `backup_phase0_20261207_1345/` | بکاپ فاز ۰ قبلی | بررسی و آرشیو |
| `tests_backup/` | بکاپ تست‌ها | بررسی و آرشیو |

## ۶. وابستگی‌های Python (requirements.txt)

numpy>=2.0, scipy>=1.18, pandas>=1.5, matplotlib>=3.8, plotly>=5.0, pydantic>=2.0, PyYAML>=6.0, openpyxl>=3.0

## ۷. پکیج‌های نصب‌شده در venv (مهم‌ترین‌ها)

numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, matplotlib 3.11.2, plotly 7.2.0, pydantic 2.14.4, PsychroLib 2.5.0, CoolProp 8.1.0, streamlit 1.68.0, pytest 9.2.0, ruff 0.17.6, hypothesis 6.170.32

## ۸.메таدیتا فایل EPW

| فیلد | مقدار |
|------|-------|
| شهر | کاشان (Kashan) |
| کشور | ایران (IRN) |
| شماره WMO | ۴۰۷۸۵۰ |
| عرض جغرافیایی | ۳۳.۹۶۶۷ |
| طول جغرافیایی | ۵۱.۴۸۰۱ |
| تعداد ردیف‌ها | ۸۷۶۰ |
| خطای پارس | ۰ |
| بازه زمانی | ۲۰۱۱-۰۲-۰۱ تا ۲۰۲۵-۰۳-۳۱ |
| رنج دمای خشک | -۳.۰ تا ۴۶.۰ °C |
