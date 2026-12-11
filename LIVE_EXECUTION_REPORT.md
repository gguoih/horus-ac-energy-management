# LIVE_EXECUTION_REPORT.md — گزارش اجرای زنده پروژه HORUS

این فایل وضعیت **توسعه نرم‌افزار** را گزارش می‌کند؛ لاگ توسعه داده اندازه‌گیری فیزیکی نیست.
وضعیت ماشین‌خوان: `execution_status.json` — رویدادها: `activity_log.jsonl` — ماژول: `acsim/live_report.py`

- آخرین به‌روزرسانی: 2026-12-11T02:56:00Z
- فاز فعلی: COMPLETE (دستور اجرایی نهایی به پایان رسید)
- پیشرفت کلی تقریبی: 100%
- وضعیت شبیه‌سازی: idle (غیرفعال؛ پس از اجرای آزمایش در داشبورد به running تغییر می‌کند)
- منبع داده فعال: `HISTORICAL_WEATHER` (EPW کاشان TMYx، ۸۷۶۰ ردیف)
- سطح اعتماد مدل: `ASSUMED` (کالیبره‌نشده با داده واقعی)

## جدول فازها

| فاز | عنوان | وضعیت | نتیجه/یادداشت |
|-----|-------|-------|---------------|
| 0 | Disk preflight + backup | ✅ DONE | بکاپ `backup_directive_20261211_0228/`؛ فضای خالی دیسک C حدود ۰٫۲۴ GB (بحرانی) |
| 1 | Baseline + MPC safety fix | ✅ DONE | baseline: 245 passed؛ فیکس MPC (هزینه آسایش مربعی، کف خروجی بالای باند، اعتبارسنجی وزن‌ها)؛ 57 passed؛ commit `ae4c025` پوش شد |
| 2 | LabState (`acsim/lab_state.py`) | ✅ DONE | validate + to_config/from_config هم‌قرارداد با run_case (شامل deadband_c اجباری)؛ تست اتصال به موتور سبز |
| 3 | Live reporting + guide page + status card | ✅ DONE | `acsim/live_report.py` + تست؛ کارت وضعیت زنده در داشبورد؛ صفحه «راهنمای کار و معماری HORUS» (تب ۸)؛ 13 passed |
| 4 | Solar NOAA (`acsim/solar.py`) | ✅ DONE | موقعیت خورشید NOAA + فرازمینی Spencer + جرم هوای Kasten-Young + آسمان صاف Meinel (ESTIMATED)؛ بدون وابستگی جدید (D3) |
| 5 | Tariff engine (`acsim/tariff.py`) | ✅ DONE | تعرفه تخت + نوار TOU کاربرساخته (USER_PROVIDED)؛ بدون جعل جدول رسمی؛ breakdown و اعتبارسنجی |
| 6 | Engineering Lab page | ✅ DONE | تب «آزمایشگاه مهندسی» (🔬) در app.py با کارت‌ها و کنترل‌های زنده |
| 7 | Electrical model (`acsim/electrical.py`) | ✅ DONE | جریان تک‌فاز/سه‌فاز، توان راکتیو، افت ولتاژ کابل مس، انتگرال انرژی و پیک تقاضا |
| 8 | Experiments | ✅ DONE | مقایسه کنترلرها، sweep عایق UA (×۰٫۵/۱/۲)، sweep ست‌پوینت (۲۴–۲۷) روی LabState یکسان |
| 9 | Charts/PDF export | ✅ DONE | نمودار Plotly نتایج + PDF با matplotlib (`acsim/lab_pdf.py`)، بدون وابستگی جدید؛ برچسب‌های PDF انگلیسی |
| 10 | Thermal flows + cause-effect tests | ✅ DONE | `acsim/thermal_flows.py` (رسانش/نفوذ/حالت پایا) + علت-معلول روی Room واقعی (UA، بار داخلی، خورشیدی، سرمایش) |
| 11 | Lab cards / live controls | ✅ DONE | ۱۵ کنترل زنده LabState با اعتبارسنجی فوری؛ کارت انرژی/دمای میانگین/هزینه/جریان پیک |
| 12 | Digital twin view (Plotly) | ✅ DONE | `build_room_figure` با ابعاد LabState و وضعیت آخرین اجرا؛ تصمیم D4: بدون CDN |
| 13 | HORUS laboratory page | ✅ DONE | کارت خورشیدی NOAA کاشان + کارت جریان‌های حرارتی پایا داخل آزمایشگاه |
| 14 | HORUS controller page | ✅ DONE | آزمایش تکی + مقایسه Legacy/PID/MPC و نمودار دمای داخل/ست‌پوینت |
| 15 | HIL document | ✅ DONE | `docs/HIL_PLAN.md` — برنامه H0 تا H5 بدون هیچ نتیجه سخت‌افزاری؛ بلاکرها: نبود برد/toolchain و فضای دیسک |
| 16 | Final docs + verification + push | ✅ DONE | MODEL_VALIDATION_REPORT، TEST_RESULTS (۲۹۴ سبز، coverage ‏۹۱٫۰۸٪)، IMPLEMENTATION_ROADMAP، CHANGELOG ریشه، ادغام PROJECT_STATUS؛ main.py و ruff سبز |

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

دستور اجرایی نهایی کامل شد. گام‌های باقی‌مانده وابسته به کاربر/سخت‌افزار: تهیه ESP32 و توان‌سنج کالیبره و اجرای HIL (`docs/HIL_PLAN.md`)، کالیبراسیون با داده REAL_MEASURED، دامنه کاربر برای تونل دائمی Cloudflare، آزادسازی فضای دیسک C و اصلاح هویت git محلی.

## استقرار وب (رایگان، بدون نیاز به روشن‌بودن ماشین محلی)

- **آزمایشگاه تعاملی مرورگر (GitHub Pages):** https://gguoih.github.io/horus-ac-energy-management/
  نسخه کاملاً سمت‌مشتری (JavaScript) با Plotly درون‌خطی — شبیه‌سازی 1R1C با کنترلرهای Legacy/PID/MPC، خورشیدی NOAA و تعرفه در خود مرورگر اجرا می‌شود. قالب: `webapp/index.html`؛ بیلد: `scripts/build_pages.py` → شاخه `gh-pages` (کامیت `dfbdfe1`، تأیید HTTP 200). همه مقادیر `SIMULATED` با پارامترهای `ASSUMED`؛ هسته JS نسخه ساده‌شده موتور پایتون است.
- داشبورد کامل Streamlit روی Streamlit Community Cloud اختیاری است و به یک کلیک استقرار کاربر در مرورگر نیاز دارد.
