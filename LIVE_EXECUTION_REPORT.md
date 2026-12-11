# LIVE_EXECUTION_REPORT.md — گزارش اجرای زنده پروژه HORUS

این فایل وضعیت **توسعه نرم‌افزار** را گزارش می‌کند؛ لاگ توسعه داده اندازه‌گیری فیزیکی نیست.
وضعیت ماشین‌خوان: `execution_status.json` — رویدادها: `activity_log.jsonl` — ماژول: `acsim/live_report.py`

- آخرین به‌روزرسانی: 2026-12-11T02:42:00Z
- فاز فعلی: Phase 2/4/5/10/7 (ماژول‌های موتور فیزیکی: LabState، خورشیدی، تعرفه، الکتریکی)
- پیشرفت کلی تقریبی: 20%
- وضعیت شبیه‌سازی: idle (غیرفعال؛ پس از اجرای آزمایش در داشبورد به running تغییر می‌کند)
- منبع داده فعال: `HISTORICAL_WEATHER` (EPW کاشان TMYx، ۸۷۶۰ ردیف)
- سطح اعتماد مدل: `ASSUMED` (کالیبره‌نشده با داده واقعی)

## جدول فازها

| فاز | عنوان | وضعیت | نتیجه/یادداشت |
|-----|-------|-------|---------------|
| 0 | Disk preflight + backup | ✅ DONE | بکاپ `backup_directive_20261211_0228/`؛ فضای خالی دیسک C حدود ۰٫۲۴ GB (بحرانی) |
| 1 | Baseline + MPC safety fix | ✅ DONE | baseline: 245 passed؛ فیکس MPC (هزینه آسایش مربعی، کف خروجی بالای باند، اعتبارسنجی وزن‌ها)؛ 57 passed؛ commit `ae4c025` پوش شد |
| 2 | LabState (`acsim/lab_state.py`) | ⏳ PENDING | — |
| 3 | Live reporting + guide page + status card | ✅ DONE | `acsim/live_report.py` + تست؛ کارت وضعیت زنده در داشبورد؛ صفحه «راهنمای کار و معماری HORUS» (تب ۸)؛ 13 passed |
| 4 | Solar NOAA (`acsim/solar.py`) | ⏳ PENDING | بدون وابستگی جدید (تصمیم D3) |
| 5 | Tariff engine (`acsim/tariff.py`) | ⏳ PENDING | تعرفه تخت موجود است (`tariff_per_kwh`)؛ TOU بدون داده رسمی ساخته نمی‌شود |
| 6 | Engineering Lab page | ⏳ PENDING | — |
| 7 | Electrical model (`acsim/electrical.py`) | ⏳ PENDING | — |
| 8 | Experiments | ⏳ PENDING | — |
| 9 | Charts/PDF export | ⏳ PENDING | — |
| 10 | Thermal flows + cause-effect tests | ⏳ PENDING | — |
| 11 | Lab cards / live controls | ⏳ PENDING | — |
| 12 | Digital twin view (Plotly) | ⏳ PENDING | تصمیم D4: بدون CDN |
| 13 | HORUS laboratory page | ⏳ PENDING | — |
| 14 | HORUS controller page | ⏳ PENDING | — |
| 15 | HIL document | ⏳ PENDING | — |
| 16 | Final docs + verification + push | ⏳ PENDING | — |

## یافته کلیدی Phase 1 (MPC)

- علت تاریخی «خاموش شدن MPC در اتاق گرم» در کد فعلی بازتولید نشد: `MPCController().compute(30.0, 38.0)` پیش از فیکس هم خنک می‌کرد.
- بااین‌حال ناحیه ملایم (کمی بالای ست‌پوینت) شکننده بود و وزن‌های نامعتبر بی‌صدا پذیرفته می‌شدند (`test_invalid_weights_rejected` پیش از فیکس fail بود، پس از فیکس pass).
- فیکس: هزینه آسایش مربعی + کف خروجی (≥۶۰٪ بالای باند، ≥۸۵٪ بالای دو برابر باند) + اعتبارسنجی وزن‌ها در `__post_init__` + بخش صریح `mpc` در `config.json` با برچسب `ASSUMED`.
- پارامترهای PID/MPC همچنان `ASSUMED` هستند تا با داده واقعی کالیبره شوند.

## هشدارها

- دیسک C بحرانی (~۰٫۲۴ GB آزاد): هیچ نصب یا دانلود بزرگی انجام نمی‌شود؛ `pvlib` مجاز نیست مگر ≥۳ GB آزاد و تأیید کاربر.
- ادعای صرفه‌جویی/عملکرد واقعی بدون داده اندازه‌گیری‌شده (`REAL_MEASURED`) منتشر نمی‌شود.

## بلاکرها

- ابزار ESP32 و برد فیزیکی در دسترس نیست؛ فریم‌ور فقط مرجع است و کامپایل نشده.
- تونل دائمی Cloudflare نیازمند دامنه کاربر است؛ تونل موقت (Quick Tunnel) فعال است و پس از ری‌استارت ماشین تغییر می‌کند.

## گام بعدی

تکمیل Phase 3 (تست live_report، کارت وضعیت داشبورد، صفحه «راهنمای کار و معماری HORUS»)، سپس فازهای ۲/۴/۵/۱۰/۷ و آزمایشگاه مهندسی.
