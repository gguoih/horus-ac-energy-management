# IMPLEMENTATION_ROADMAP.md — نقشه راه اجرا

این سند وضعیت «دستور اجرایی نهایی» (EXECUTION DIRECTIVE) را ثبت می‌کند.
وضعیت لحظه‌ای توسعه در `LIVE_EXECUTION_REPORT.md` و `execution_status.json` است.

## دستور اجرایی نهایی (۱۶ فاز)

| فاز | عنوان | وضعیت |
|-----|-------|-------|
| 0 | Disk preflight + backup | ✅ DONE |
| 1 | Baseline + MPC safety fix | ✅ DONE |
| 2 | LabState (`acsim/lab_state.py`) | ✅ DONE |
| 3 | Live reporting + guide page + status card | ✅ DONE |
| 4 | Solar NOAA (`acsim/solar.py`) | ✅ DONE |
| 5 | Tariff engine (`acsim/tariff.py`) | ✅ DONE |
| 6 | Engineering Lab page | ✅ DONE |
| 7 | Electrical model (`acsim/electrical.py`) | ✅ DONE |
| 8 | Experiments | ✅ DONE |
| 9 | Charts/PDF export | ✅ DONE |
| 10 | Thermal flows + cause-effect tests | ✅ DONE |
| 11 | Lab cards / live controls | ✅ DONE |
| 12 | Digital twin view (Plotly) | ✅ DONE |
| 13 | HORUS laboratory page | ✅ DONE |
| 14 | HORUS controller page | ✅ DONE |
| 15 | HIL document | ✅ DONE (`docs/HIL_PLAN.md`) |
| 16 | Final docs + verification + push | ✅ DONE |

## راستی‌آزمایی نهایی (۲۰۲۶-۱۲-۱۱)

- ۲۹۴/۲۹۴ تست سبز، coverage ‏۹۱٫۰۸٪، ruff تمیز، `main.py` موفق (`TEST_RESULTS.md`).
- داشبورد Streamlit: ۹ تب شامل «آزمایشگاه مهندسی» و «راهنمای کار و معماری HORUS».
- اعتبارسنجی فیزیکی هنوز انجام نشده است (`MODEL_VALIDATION_REPORT.md`).

## نقشه راه محصول تا نهایی (فازهای ۰ تا ۱۲)

مرحله‌بندی نهایی محصول؛ هر فاز: خروجی، وضعیت، مسئول گام بعدی.
وضعیت‌ها: ✅ DONE · ◐ PARTIAL · ⛔ BLOCKED (نیازمند سخت‌افزار/تصمیم کاربر).

| فاز | عنوان | خروجی کلیدی | وضعیت |
|-----|-------|-------------|-------|
| ۰ | ممیزی و تثبیت | baseline سبز، بکاپ، اسناد وضعیت | ✅ DONE |
| ۱ | تحقیق بازار ایران | `docs/MARKET_RESEARCH_IRAN.md` (برندها، ظرفیت‌های پرفروش، روندها) | ✅ DONE (۲۰۲۶-۱۲-۱۱) |
| ۲ | معماری محصول | `docs/PRODUCT_ARCHITECTURE.md` — Universal Core + Adapters + نقشه شکاف | ✅ DONE (۲۰۲۶-۱۲-۱۱) |
| ۳ | موتور فیزیکی | حرارت/رطوبت/بار/کولر + خورشیدی/تعرفه/الکتریکال | ◐ هسته کامل؛ کالیبراسیون `REAL_MEASURED` ⛔ مسدود (فاز ۹) |
| ۴ | کنترلرها | Legacy/PID/MPC/Adaptive/Economizer + ایمنی MPC | ✅ DONE نرم‌افزاری (پارامترها `ASSUMED`) |
| ۵ | Digital Twin سه‌بعدی | پیش‌نمایش سه‌بعدی اتاق + نمای دوقلو در داشبورد و وب | ◐ ایستا/آفلاین موجود؛ دوقلوی زنده ⛔ مسدود (سخت‌افزار) |
| ۶ | سخت‌افزار ESP32 + IR | طراحی (`docs/HARDWARE_ARCHITECTURE.md`) + فریم‌ور مرجع | ◐ طراحی آماده؛ خرید برد و کامپایل ⛔ مسدود |
| ۷ | پایگاه داده سازگاری | `compatibility/device_database.json` — ۳۵ رکورد منبع‌دار | ✅ seed کامل؛ سریالایزرهای IR ‏(Gree/Carrier/Midea/LG/Samsung/HISENSE_AUD/TCL112AC) به‌صورت serialize-only انجام شدند (۲۰۲۶-۱۲-۱۱)؛ ارسال فیزیکی و انطباق مدلی نیازمند HIL است |
| ۸ | داشبورد و حافظه | داشبورد Streamlit + آزمایشگاه وب + رجیستری دستگاه‌ها | ◐ محلی کامل؛ حافظه ابری ⛔ مسدود (حساب کاربر) |
| ۹ | اعتبارسنجی | پروتکل HIL ‏H0–H5 (`docs/HIL_PLAN.md`) + گزارش مدل | ◐ پروتکل آماده؛ اجرا ⛔ مسدود (سخت‌افزار + داده واقعی) |
| ۱۰ | نمونه اولیه سخت‌افزار | ESP32 + سنسور + توان‌سنج روی کولر واقعی | ⛔ BLOCKED — خرید سخت‌افزار توسط کاربر |
| ۱۱ | آزمایش واقعی A/B | مقایسه Legacy در برابر HORUS با اندازه‌گیری واقعی | ⛔ BLOCKED — نیازمند فاز ۱۰ |
| ۱۲ | محصول نهایی | انتشار عمومی با ادعاهای اندازه‌گیری‌شده و پشتیبانی | ⛔ BLOCKED — نیازمند فاز ۱۱ |

### دروازه‌های نهایی (شرط عبور به فاز بعد)

- **۱۰ → ۱۱:** برد و ابزار کالیبره در دسترس + HIL ‏H0–H3 سبز.
- **۱۱ → ۱۲:** داده A/B واقعی با برچسب `REAL_MEASURED` + ارزیابی G14 ‏(n−p) قبول + ایمنی بازبینی‌شده.

موارد بازِ وابسته به کاربر/سخت‌افزار:

1. تهیه برد ESP32 و ابزار اندازه‌گیری و اجرای HIL مراحل H0 تا H5 (`docs/HIL_PLAN.md`) — مسدودکننده فازهای ۶، ۹، ۱۰.
2. کالیبراسیون مدل با داده `REAL_MEASURED` و تأیید آستانه‌های ASHRAE Guideline 14.
3. افزودن دامنه کاربر برای تونل دائمی Cloudflare (در حال حاضر فقط Quick Tunnel موقت ممکن است).
4. ~~آزادسازی فضای دیسک C~~ ✅ انجام شد (۲۰۲۶-۱۲-۱۱): فضای آزاد از ~۰٫۲۴ GB به ۱۲٫۴۵ GB رسید (~۷٫۴ GB کش و فایل زائد پاک شد).
5. اصلاح هویت git محلی (placeholder) پیش از commitهای آینده توسط کاربر.
6. استقرار اختیاری Streamlit Cloud با یک کلیک کاربر در share.streamlit.io (نسخه تعاملی روی GitHub Pages هم‌اکنون زنده است).
