# PROJECT_STATUS.md — وضعیت پروژه AC-ECO

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ به‌روزرسانی: ۲۰۲۶-۱۲-۰۹
حالت فعلی: PHASE 0 (پاس شده) → PHASE 1 (پاس شده) → PHASE 2 (در حال اجرا)

## ۱. وضعیت کلی

| بخش | وضعیت | توضیحات |
|-----|-------|----------|
| هسته شبیه‌سازی (`acsim/`) | پیاده‌شده | مدل حرارتی، کولر (پایه + پیشرفته)، کنترلر، آب‌هوایی |
| تست‌ها | ۴۱/۴۱ موفق | unit + property-based + EPW validation |
| لینت/فرمت | ruff ۰ خطا | ۲۴ فایل تمیز |
| اجرای اصلی (`main.py`) | موفق | ۵ سناریو با داده‌های واقعی EPW کاشان |
| داشبورد (`dashboard/`) | قدیمی | به simulating جدید متصل نشده |
| Git | بدون commit | تمام فایل‌ها untracked |
| مخازن ابری | chưa ایجاد نشده | نیاز به تأیید کاربر برای GitHub |

## ۲. آخرین تغییرات انجام‌شده (این جلسه)

1. اتصال مدل‌های پیشرفته کولر (`EnhancedFixedSpeedAC` / `EnhancedInverterAC`) به `simulation.py` (جایگزین مدل‌های پایه)
2. اضافه کردن پارامتر `forced_fraction` به `deliver()` برای کنترل PID/MPC
3. اتصال داده‌های واقعی EPW کاشان به simulating (`use_epw=True`)
4. اضافه کردن راه‌اندازی Economizer (free cooling) در simulating
5. بروزرسانی `main.py` با ۵ سناریو: Legacy، PID، MPC، Legacy+Eco، PID+Eco
6.رفع ۳ هشدار ruff BLE001 با `# noqa` در `room_model.py`
7. رفع مشکل B023 closure binding در `epw_parser.py`
8. حذف متغیر unused `setpoint_function` از simulating
9. ایجاد فایل `PROJECT_AUDIT.md`
10. اندماج UniversalCore با simulation.py (فاز ۲.۱): `RoomConfiguration`, `compute_comfort()`, `update_safety()`, `record_energy()`, `get_summary()` در حلقه simulating
11. بازنویسی `research/IRAN_AC_MARKET.md` با داده‌های مبدا-confirmed از iran-duct.com و IRremoteESP8266 SupportedProtocols.md
12. به‌روزرسانی `compatibility/BRAND_MODEL_MATRIX.csv` با مدل‌های واقعی و نام‌های پروتکل IRremoteESP8266 (حذف نام‌های جعلی GREE-IR-v1 و غیره)
13. به‌روزرسانی `compatibility/REMOTE_PROTOCOL_MATRIX.csv` با نام‌های پروتکل واقعی IRremoteESP8266
14. به‌روزرسانی `compatibility/compatibility_database.json` با ۱۷ برند، ۵۳ پروتکل IR، و منابع ارجاعی با تاریخ دسترسی
15. حذف `research/BRAND_MODEL_MATRIX.csv` (مسار اشتباه، تکراری)

## ۳. مشکلات offen

| مشکل | وضعیت | اقدام مورد نیاز |
|------|-------|---------------|
| MPC وزن نامناسب | offen | تنظیم energy_weight/comfort_weight در MPCController |
| Git commit نشده | offen | initialize Git repo و commit اولیه (نیاز به تأیید کاربر) |
| داشبورد متصل نشده | offen | اتصال `dashboard/streamlit_app.py` به simulate resultado جدید |
| فایل‌های بکاپ تکراری | offen | بررسی و آرشیو یا حذف (بدون overwrite نسخه اصلی) |
| یک تست Hypothesis flaky | offen | `test_economizer_fraction_always_valid` — HealthCheck.too_slow (پیش‌از تغییرات فعلی) |

## ۴. معیار پذیرشフェーズ بعدی (PHASE 1) — تکمیل‌شده

- [x] تحقیق بازار کولرهای ایران
- [x] شناسایی برندها و ریموت‌ها
- [x] بررسی پروتکل‌های IR
- [x] investigate پروژه‌های متن‌باز معتبر
- [x] ایجاد `research/IRAN_AC_MARKET.md`
- [x] ایجاد `compatibility/BRAND_MODEL_MATRIX.csv`
- [x] ایجاد `compatibility/REMOTE_PROTOCOL_MATRIX.csv`
- [x] ایجاد `compatibility/compatibility_database.json`

## ۵. مواردی که نیاز به تأیید کاربر دارند

- اتصال مخزن GitHub خصوصی و آنهایی پروژه
- اتصال حساب Cloudflare (در مراحل بعد)
- فعال‌سازی Billing یا افزودن کارت بانکی (ممنوع بدون تأیید صریح)
