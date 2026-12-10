# PROJECT_AUDIT.md — گزارش ممیزی پروژه AC-ECO

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ممیزی: ۱۴۰۵/۰۹/۱۷ (۲۰۲۶-۱۲-۰۸)
محیط اجرا: Windows 11 ، Python 3.13.8 ، venv فعال

## ۱. ساختار واقعی پروژه

### فایل‌های ریشه
| فایل | توضیحات |
|------|----------|
| `main.py` | نقطه ورودی اجرای شبیه‌سازی (۵ سناریو کنترلر) |
| `config.json` | پیکربندی شبیه‌سازی ۲۴ ساعته کاشان |
| `config_backup.json` | نسخه پشتیبان پیکربندی |
| `requirements.txt` | وابستگی‌های essential |
| `requirements-dev.txt` | وابستگی‌های توسعه |
| `requirements-optional.txt` | وابستگی‌های اختیاری |
| `README_FA.md` | مستندات فارسی پروژه |
| `SYSTEM_ARCHITECTURE_FA.md` | معماری سیستم فارسی |
| `AUDIT_REPORT_FA.md` | گزارش ممیزی قبلی |
| `FINAL_AUDIT_REPORT_FA.md` | گزارش ممیزی نهایی قبلی |
| `HARDWARE_REQUIREMENTS_FA.md` | yêu cats سخت‌افزار |
| `SAFETY_GUIDE_FA.md` | راهنمای ایمنی |
| `REAL_TEST_GUIDE_FA.md` | راهنمای تست واقعی |
| `source_review.txt` | بررسی کد منبع |
| `reference_unit_24000.json` | مشخصات واحد مرجع ۲۴۰۰۰ BTU |
| `reference_unit_24000.previous.json` | نسخه قبلی مشخصات واحد |

### دایرکتوری‌ها
| دایرکتوری | محتوای کلیدی |
|-----------|--------------|
| `acsim/` | هسته شبیه‌سازی (حرارت، رطوبت، کولر، کنترلر، آب‌وهوایی) |
| `acsim/thermal/` | مدل حرارتی اتاق (EnhancedRoom + RoomWrapper) |
| `acsim/air_conditioner/` | مدل کولر (FixedSpeedAC/InverterAC پایه + Enhanced) |
| `acsim/controllers/` | PID، MPC، AdaptiveSetpoint، Economizer + legacy |
| `acsim/weather/` | پارسر EPW کاشان |
| `tests/` | ۴۱ تست unit + property-based |
| `dashboard/` | داشبورد Streamlit |
| `weather/kashan_tmyx_2011_2025/` | داده TMYx کاشان (۸۷۶۰ ردیف EPW) |
| `results/` | خروجی شبیه‌سازی (CSV/JSON/PNG) |
| `scripts/` | اسکریپت‌های محیطی |
| `docs/` | مستندات auditing و معماری |

### فایل‌های بکاپ (عدم استانداردسازی)
- `acsim_backup/`
- `backup_before_comfort_model/`
- `backup_before_compressor_upgrade/`
- `backup_phase0_20261207_1345/`
- `tests_backup/`

## ۲. وضعیت کد و تست

### تست‌ها
- کل تست‌ها: ۴۱ مورد
- موفق: ۴۱
- شکست: ۰
- פריטי test: `tests/test_models.py` و `tests/test_enhanced.py`

### Ruff
- `ruff check`: All checks passed (۰ خطا)
- `ruff format --check`: ۲۴ فایل تمیز

### main.py
- اجرا موفق با ۵ سناریو: Legacy، PID، MPC، Legacy+Eco، PID+Eco
- داده‌های واقعی EPW کاشان (اندیس شروع ۴۷۰۴ — آغازСеми fils تابستان)

## ۳. مدل‌های شناسایی‌شده

### مدل حرارتی
- `Room` (base.py): مدل ۱R1C ساده، واسط backward-compatible
- `EnhancedRoom` (room_model.py): مدل ۱R1C پیشرفته با رطوبت، نفوذ، بار نهان، psicrolib fallback

### مدل کولر
- `FixedSpeedAC` / `InverterAC` (base.py): مدل پایه با واسط `(indoor_c, setpoint_c, deadband_c)`
- `EnhancedFixedSpeedAC` / `EnhancedInverterAC` (enhanced_ac.py): performance map، derating، SHR، cycling loss، با پارامتر `forced_fraction` جدید

### کنترلرها
- `baseline_setpoint`: نقطهועד ثابت
- `scheduled_setpoint`: برنامه‌ریزی‌شده (اشغال / غیرفعال)
- `AdaptiveSetpointController`: تنظیم تطبیقی بر اساس دما خارج
- `PIDController`: کنترلر تناسب-متکامل-تفاضلی
- `MPCController`: کنترلر پیش‌بینی مدل (Grid search)
- `EconomizerController`: آزاد cooled / free cooling

### آب‌وهوایی
- `EPWParser`: پارس ۸۷۶۰ ردیف فایل TMYx کاشان (۰ خطای پارس)
- WMO: ۴۰۷۸۵۰ ، شهر: کاشان ، ایران

## ۴. مشکلات کشف‌شده (PHASE 0)

| # | مشکل | شدت | توضیحات |
|---|------|-----|----------|
| ۱ | MPC با وزن فعلی合理性 ندارد | بالاست | در سناریو MPC، AC خاموش می‌ماند (۰ kWh) و شاخص آسایش ۹۳.۱۴ — نیاز به تنظیم energy_weight/comfort_weight |
| ۲ | Git بدون commit | متوسط | تمام فایل‌ها untracked ، مخزن اصلی ایجاد نشده |
| ۳ | فایل‌های بکاپ تکراری | پایین | دایرکتوری‌های بکاپ متعدد داخل workspace |
| ۴ | داشبورد Streamlit به simulating جدید متصل نشده | متوسط | `dashboard/streamlit_app.py` وجود دارد اما با simulate 결과 جدید هماهنگ نشده |
| ۵ | پارامترهایcomfort假atif در config.json | پایین | Comfort tolerance/deadband تخمینی هستند (برچسب ASSUMED) |

## ۵. معیار پذیرش PHASE 0

- [x] مسیر پروژه تأیید شد: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
- [x] Python 3.13.8 + venv تأیید شد
- [x] ۴۱/۴۱ تست موفق
- [x] ruff ۰ خطا
- [x] main.py اجرا موفق
- [x] داده EPW کاشان ۸۷۶۰ ردیف ، ۰ خطای پارس
- [x] مدل حرارتی، کولر، کنترلر و آب‌هوایی شناسایی شده
- [x] فایل‌های PHASE 0 ایجاد می‌شوند

---

## ۶. победи PHASE 0

**PASSED** — تمامی معیارهای پذیرش Phase 0 برآورده شده است. آماده ورود به PHASE 1.
