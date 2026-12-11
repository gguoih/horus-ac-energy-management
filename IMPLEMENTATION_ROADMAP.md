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

## نقشه راه محصول (خارج از این دستور)

مراحل محصول در `AGENTS.md` بخش ۵ ثبت شده‌اند (تحقیق بازار، سخت‌افزار ESP32،
پایگاه داده سازگاری، Digital Twin سه‌بعدی کامل، پایلوت واقعی A/B).
موارد بازِ وابسته به کاربر/سخت‌افزار:

1. تهیه برد ESP32 و ابزار اندازه‌گیری و اجرای HIL مراحل H0 تا H5 (`docs/HIL_PLAN.md`).
2. کالیبراسیون مدل با داده `REAL_MEASURED` و تأیید آستانه‌های ASHRAE Guideline 14.
3. افزودن دامنه کاربر برای تونل دائمی Cloudflare (در حال حاضر فقط Quick Tunnel موقت ممکن است).
4. آزادسازی فضای دیسک C (در حال حاضر ~۰٫۲۴ GB آزاد) پیش از هر نصب جدید.
5. اصلاح هویت git محلی (placeholder) پیش از commitهای آینده.
