# docs/NEXT_ACTIONS.md — اقدامات پس از تکمیل فاز ۱۸

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ: ۲۰۲۶-۱۲-۱۰
برنامه اجرایی از این پس: `docs/HORUS_DIRECTIVE_FINAL.md` (مراحل ۰ تا ۷ با دروازه‌های D1 تا D6).
این فایل چک‌لیست اجرایی همان دستور است؛ سند شکاف‌ها: `docs/PROJECT_AUDIT_v2.md`.

همه فازهای نرم‌افزاری دستور اجرایی HORUS (۱–۱۸) تکمیل و تأیید شدند.
اقدامات زیر نیازمند تصمیم کاربر یا سخت‌افزار واقعی‌اند و عمداً بدون
داده ساختگی رها شده‌اند.

## ۱. نیازمند تأیید صریح کاربر

| # | اقدام | چرا متوقف است |
|---|-------|---------------|
| N-1 | ~~اتصال مخزن خصوصی و push~~ — DONE (۲۰۲۶-۱۲-۱۱): مخزن خصوصی ‏`gguoih/horus-ac-energy-management` ساخته و `main` push شد؛ ریموت با ‏`git ls-remote` و API تأیید شد. اعتبار از Git Credential Manager ذخیره‌شده ماشین تأمین شد (ورود `gh` لازم نبود). باقیمانده اختیاری: اصلاح هویت placeholder گیت توسط کاربر برای commitهای آینده | — |
| N-2 | اتصال Cloudflare / فعال‌سازی Billing | اسکریپت و سند آماده است (`scripts/cloudflare_tunnel.ps1`، `docs/CLOUDFLARE_TUNNEL_FA.md`)؛ لاگین `cloudflared tunnel login` و انتخاب دامنه نیازمند کاربر است؛ Billing بدون تأیید صریح ممنوع |
| N-3 | خرید قطعات (ESP32، سنسور، ماژول توان‌سنج) | هزینه؛ هیچ خریدی انجام نشده است |

## ۲. اعتبارسنجی سخت‌افزاری (ترتیب پیشنهادی)

| # | اقدام | وابستگی |
|---|-------|----------|
| H-1 | ~~کامپایل `firmware/esp32_ac_node/src/ac_node.ino`~~ انجام شد (R10، PlatformIO هر دو env موفق؛ در CI هم هست) | ارسال فیزیکی روی برد واقعی (HIL) |
| H-2 | تکمیل فراخوانی‌های sendGree/sendCarrierAc64/sendMidea (علامت VERIFY در اسکچ) و حذف stubها | H-1 |
| H-3 | تأیید bench فریم‌های IR در برابر ریموت اصلی (گیرنده دوم یا دوربین) | H-2 |
| H-4 | اتصال توان‌سنج و تولید داده REAL_MEASURED | خرید قطعه |
| H-5 | اجرای A/B حداقل یک هفته (پایه در برابر بهینه) و گزارش صرفه‌جویی اندازه‌گیری‌شده | H-4 |
| H-6 | استفاده از `acsim/calibration.py` روی داده H-5 و ثبت نتایج در DECISION_LOG | H-5 |

## ۳. کار نرم‌افزاری باقی‌مانده (اختیاری، بدون سخت‌افزار هم ممکن)

- ~~مدل‌کردن تایمرهای حداقل روشن/خاموش کمپرسور در هسته پایتون~~ — DONE (ASSUMED، در config)
- ~~مدل توان فن به‌صورت جدا از توان ورودی~~ — DONE (ASSUMED، `fan_energy_kwh` در خلاصه)
- ~~پارسر تله‌متری ESP32 به SensorMeasurement~~ — DONE در `acsim/esp32_link.py` (فقط نمونه SYNTHETIC)
- انتقال زنده تله‌متری نود واقعی به `SensorMeasurement` — وابسته به H-4
- ~~رفع کرش تقسیم بر صفر برای دستگاه با توان ورودی نامعلوم (UNKNOWN)~~ — DONE (`tests/test_power_unknown.py`)
- ~~پیش‌نمایش سه‌بعدی اتاق در داشبورد~~ — DONE (`acsim/visual3d.py`، Plotly، برچسب SIMULATED)
- ~~اسکلت ربات تلگرام~~ — DONE (`acsim/telegram_bot.py`، فقط stdlib؛ توکن از محیط، هنوز به داده واقعی وصل نیست)
- ~~اسکریپت Cloudflare Tunnel~~ — DONE (`scripts/cloudflare_tunnel.ps1`)؛ اجرای واقعی نیازمند لاگین کاربر (N-2)
- ~~پرامپت مادر یکپارچه~~ — DONE (`docs/MASTER_PROMPT_FINAL_FA.md`)
- ~~NMBE/CVRMSE و آستانه‌های ASHRAE Guideline 14~~ — DONE (`acsim/calibration.py` + نمایش در گزارشات)
- ~~تحلیل عدم‌قطعیت Monte Carlo~~ — DONE (`acsim/uncertainty.py`؛ پهنای فرضی ASSUMED)
- ~~تست دائمی AppTest داشبورد~~ — DONE (`tests/test_dashboard_apptest.py`)
- ~~پوشش تست EPW/CSV~~ — DONE (EPW ‎۹۸٪، CSV ‎۹۵٪؛ باگ واقعی `get_design_day` در pandas جدید رفع شد)
- ~~درجه آزادی n-p و کیفیت داده در کالیبراسیون~~ — DONE (`compute_metrics(..., n_predictors=0)` + `pair_by_timestamp_with_quality` + UI)
- ~~گام زمانی متغیر (گام پایانی جزئی) و درون‌یابی زمانی آب‌وهوا~~ — DONE (`build_step_schedule`، `weather_source`)
- ~~Monte Carlo پیشرفته (یکنواخت/کران/ثبت خطا/خروجی)~~ — DONE (`acsim/uncertainty.py`)
- ~~صفحات عدم‌قطعیت/تنظیمات و دانلود گزارش داشبورد~~ — DONE (`app.py` + `.streamlit/config.toml`؛ AppTest هر ۷ صفحه سبز)
- ~~معماری تجهیزات و نقشه راه سه‌بعدی~~ — DONE (`docs/EQUIPMENT_ARCHITECTURE.md`، `docs/VISUAL_3D_ROADMAP.md`؛ بدون دانلود دارایی)
- ~~کلیدهای اختیاری انرژی/وضعیت تله‌متری ESP32~~ — DONE (`acsim/esp32_link.py` + فیلدهای `SensorMeasurement`)
- ~~`.env.example`، پویش راز، untrack زائدها، CI ‏coverage/compile، READMEها، تست پذیرش E2E~~ — DONE (Stage 9)
- ~~LICENSE~~ — DONE: فایل `LICENSE` با Apache-2.0 افزوده شد (قابل تغییر پیش از push)

می‌مانند: اصلاح اختیاری هویت placeholder گیت توسط کاربر، لاگین Cloudflare (بدون Billing)، و کامپایل/بنچ سخت‌افزار (H-1…H-6).

## ۴. دستورهای تأیید سریع (پس از هر تغییر)

```powershell
.venv/Scripts/python.exe -m pytest tests/ -q
.venv/Scripts/ruff check .
.venv/Scripts/ruff format --check .
.venv/Scripts/python.exe main.py
```
