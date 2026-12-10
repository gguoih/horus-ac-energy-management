# docs/CHANGELOG.md — تغییرات معنی‌دار پروژه HORUS AC Energy Management

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`

## [Unreleased] — PHASE 1 (First Working UI) در حال اجرا

### اضافه‌شده
- `docs/PROJECT_STATUS.md` — وضعیت فعلی پروژه (ماخوذ از ریشه + Fazهای HORUS)
- `docs/NEXT_ACTIONS.md` — لیست وظایف بعدی
- `docs/TOOLING_REGISTER.md` — ثبت ابزارهای کشف شده و استفاده شده
- `docs/CHANGELOG.md` — این فایل

### تغییرات PHASE 0 (قبلی، برای مرجع)
- اتصال مدل‌های پیشرفته کولر (`EnhancedFixedSpeedAC` / `EnhancedInverterAC`) به `simulation.py`
- اضافه کردن پارامتر `forced_fraction` به `deliver()` برای کنترل PID/MPC
- اتصال داده‌های واقعی EPW کاشان (`use_epw=True`)
- فعال‌سازی Economizer (free cooling) در simulating
- ۵ سناریو در `main.py`: Legacy، PID، MPC، Legacy+Eco، PID+Eco
- رفع هشدارهای ruff BLE001 با `# noqa`
- رفع مشکل B023 closure binding در `epw_parser.py`
- حذف متغیر unused `setpoint_function` از simulating
- اندماج `UniversalCore` با `simulation.py` (فاز ۲.۱)
- بازنویسی PHASE 1 با داده‌های مبدا-confirmed (iran-duct.com، IRremoteESP8266)
- حذف فایل تکراری `research/BRAND_MODEL_MATRIX.csv`

## [Released] — PHASE 0 (پاس شده)

- ۴۱/۴۱ تست موفق
- ruff ۰ خطا
- `main.py` اجرا موفق (۵ سناریو)
- داده EPW کاشان ۸۷۶۰ ردیف، ۰ خطای پارس
- فایل‌های `PROJECT_AUDIT.md`، `PROJECT_STATUS.md`، `RISK_REGISTER.md`، `DECISION_LOG.md`، `SOURCE_REGISTRY.md`، `AGENTS.md`
