# CHANGELOG.md — تغییرات پروژه HORUS

قالب: خلاصه‌ای از commitهای مهم بر اساس تاریخ. جزئیات قدیمی‌تر در `docs/CHANGELOG.md` و تاریخچه git موجود است.

## ۲۰۲۶-۱۲-۱۱ — تکمیل سریالایزرهای IR فاز ۷

- افزودن HISENSE_AUD ‏(فریم ۱۴ بایتی AUD، چک‌سام XOR؛ منبع: مشخصات رفتاری ToniA/arduino-heatpumpir، فقط واقعیت پروتکل) و TCL112AC ‏(فریم عادی ۱۴ بایتی، چک‌سام جمعی؛ منبع: IRremoteESP8266 ‏ir_Tcl) به‌صورت serialize-only، همراه با قرارداد ESP32 و تست‌های SYNTHETIC؛ مجموع تست‌ها ۳۴۸ سبز. ارسال فیزیکی IR همچنان نیازمند سخت‌افزار و HIL است و انطباق با مدل‌های خاص دستگاه‌ها ادعا نمی‌شود.

## ۲۰۲۶-۱۲-۱۱ — آزمایشگاه تعاملی وب (GitHub Pages)

- انتشار نسخه کاملاً مرورگری رایگان در https://gguoih.github.io/horus-ac-energy-management/ : شبیه‌سازی 1R1C با کنترلرهای Legacy/PID/MPC، خورشیدی NOAA و تعرفه در JavaScript سمت مشتری با Plotly درون‌خطی (بدون سرور و بدون نیاز به روشن‌بودن ماشین محلی)؛ قالب `webapp/index.html`، بیلد با `scripts/build_pages.py` روی شاخه `gh-pages` (`1a6f8a6`، `dfbdfe1`).
- تست بیلد صفحه و smoke هسته JS با Node (`tests/test_pages_build.py`)؛ مجموع تست‌ها ۲۹۶ سبز. همه خروجی‌ها `SIMULATED` با پارامترهای `ASSUMED`؛ هسته JS نسخه ساده‌شده موتور پایتون است.

## ۲۰۲۶-۱۲-۱۱ — اجرای دستور نهایی (فازهای ۰ تا ۱۶ آزمایشگاه دیجیتال)

### Added
- آزمایشگاه مهندسی داشبورد (تب نهم): کنترل‌های زنده LabState، کارت‌های انرژی/هزینه/جریان، آزمایش‌های مقایسه کنترلرها، sweep عایق UA و ست‌پوینت، کارت خورشیدی NOAA کاشان، کارت جریان‌های حرارتی پایا، دوقلوی دیجیتال Plotly و دانلود گزارش PDF آزمایش‌ها (`d8d084e`).
- ماژول‌های موتور فیزیکی: `acsim/lab_state.py`، `acsim/solar.py` (NOAA آفلاین)، `acsim/tariff.py` (تخت + TOU کاربرساخته)، `acsim/electrical.py`، `acsim/thermal_flows.py` (`ac9e1d0`).
- سیستم گزارش اجرای زنده: `acsim/live_report.py` + `LIVE_EXECUTION_REPORT.md` + `execution_status.json` + `activity_log.jsonl` و کارت وضعیت در داشبورد (`1df0f43`).
- صفحه «راهنمای کار و معماری HORUS» در داشبورد.
- اسناد نهایی: `docs/HIL_PLAN.md`، `MODEL_VALIDATION_REPORT.md`، `TEST_RESULTS.md`، `IMPLEMENTATION_ROADMAP.md` و این CHANGELOG.

### Fixed
- ایمنی MPC: هزینه آسایش مربعی، کف خروجی بالای باند آسایش و اعتبارسنجی وزن‌ها؛ علت تاریخی خاموشی در اتاق گرم در کد فعلی بازتولید نشد اما ناحیه ملایم شکننده و وزن نامعتبر بی‌صدا پذیرفته می‌شد (`ae4c025`).

### Changed
- ادغام `PROJECT_STATUS.md` ریشه در `docs/PROJECT_STATUS.md` (فایل ریشه به pointer تبدیل شد).

### Verification
- ۲۹۴/۲۹۴ تست سبز؛ coverage ‏`acsim` برابر ۹۱٫۰۸٪؛ `ruff check` و `format --check` تمیز؛ `main.py` موفق.

## ۲۰۲۶-۱۲-۱۱ — داشبورد و انتشار

- تم روز/شب و سربرگ نویسنده (علیرضا دستمالبافی) در داشبورد (`efdebec`، `797cf38`، `72d6c06`).
- انتشار مخزن خصوصی GitHub و ثبت تونل موقت Cloudflare (`7162fb8`، `81e88c4`).

## ۲۰۲۶-۱۲-۱۰ — نهایی‌سازی و زیرساخت

- افزودن LICENSE آپاچی ۲٫۰ و وارسی نهایی (`fb93f87`).
- به‌روزرسانی READMEها، وضعیت پروژه و تست پذیرش E2E (`7676c43`).
- داشبورد (تم، صفحات عدم‌قطعیت/تنظیمات، AppTest کامل) و کلیدهای اختیاری ESP32 (`c14cdc2`).
- موتور: کالیبراسیون با `dof=n−p`، Monte Carlo، گام زمانی متغیر و درون‌یابی آب‌وهوا؛ hygiene گیت و CI (مراحل ۱ تا ۹ نهایی‌سازی، جزئیات در `docs/FINALIZATION_REPORT.md`).
