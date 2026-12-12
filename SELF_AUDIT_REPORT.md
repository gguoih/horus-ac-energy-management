# SELF_AUDIT_REPORT.md — ممیزی محیط اجرا (Phase 0 دستورالعمل MASTER)

تاریخ ممیزی: 2026-12-12 | مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
روش: هیچ ابزاری فرض نشده است؛ هر ردیف با دستور واقعی (`Get-Command`، اجرای `--version`،
import در `.venv`، اجرای `main.py`/pytest/EnergyPlus) آزموده شده. وضعیت‌ها از واژگان
`COMPLETED / IN PROGRESS / BLOCKED / NOT VERIFIED` هستند.

## ۱. سیستم‌عامل و سخت‌افزار (آزموده‌شده)

| مورد | نتیجه واقعی | وضعیت |
|------|-------------|-------|
| OS | Microsoft Windows 10 Pro 10.0.19045، ‏64-bit (`Win32_OperatingSystem`) | COMPLETED |
| CPU | Intel i7-5500U @2.40GHz، ‏2 هسته / 4 رشته منطقی | COMPLETED |
| RAM | 7.9 GB | COMPLETED |
| دیسک C: | **11.88 GB آزاد** از ~223 GB (محدودکننده نصب‌های بزرگ) | COMPLETED (محدودیت) |
| Shell | PowerShell 5.1.19041 | COMPLETED |
| میزبان | `DESKTOP-QG3SBO8` | COMPLETED |

## ۲. زبان‌ها و ابزارهای توسعه (آزموده‌شده با `Get-Command` + `--version`)

| ابزار | نتیجه | وضعیت |
|-------|-------|-------|
| Python | 3.13.8 (سیستم `Python313` و `.venv` هر دو) | COMPLETED |
| uv | 0.13.8 — مدیر تنها محیط پروژه (`uv.lock` مرجع واحد اجرا) | COMPLETED |
| git | 2.56.1.windows.1؛ ریموت `github.com/gguoih/horus-ac-energy-management` | COMPLETED |
| Node/npm | موجود (`C:\Program Files\nodejs`) — برای وب‌اپ لازم نیست، پایتون کافی است | COMPLETED |
| VS Code / dotnet | موجود؛ نقشی در پایپ‌لاین ندارند | COMPLETED |
| PlatformIO (`pio`) | **یافت نشد** — مسیر جایگزین: نصب با دروازه فضای دیسک در فاز ۱۰، یا تصریح «کامپایل‌نشده» | BLOCKED (دیسک/نصب) |
| OpenModelica (`omc`) | **یافت نشد** — نصب نمی‌شود؛ مسیر جایگزین معتبر: Python + EnergyPlus (تصمیم D-ENV برنامه) | NOT REQUIRED |
| Java | یافت نشد؛ هیچ وابستگی پروژه به آن نیست | NOT REQUIRED |
| تول‌چین ESP32 (`xtensa-esp32-elf-gcc`) | یافت نشد (همراه PlatformIO در فاز ۱۰) | BLOCKED |

## ۳. کتابخانه‌های پایتون (آزموده‌شده با import واقعی در `.venv`)

| کتابخانه | نسخه | نقش در پروژه |
|----------|------|--------------|
| numpy | 2.5.5 | هسته عددی |
| scipy | 1.18.1 | کالیبراسیون/حساسیت (فازهای ۷ و ۱۱) |
| pandas | 3.1.2 | خروجی EnergyPlus/داده |
| PsychroLib | حاضر (بدون `__version__`) | سایکرومتریک؛ fallback بدون آن تست‌شده |
| pvlib | 0.16.1 | لنگر SPA و اعتبارسنجی EPW (فقط پژوهش/تست) |
| pythermalcomfort | 4.8.1 | PMV فانگر ASHRAE 55 با fallback |
| CoolProp | 8.1.0 | خواص مبرد پشت فلگ opt-in (فاز ۴) |
| matplotlib | 3.11.2 | گزارش PDF آزمایشگاه |
| streamlit | 1.68.0 | داشبورد `app.py` (۹ تب) |
| pytest / hypothesis | 9.2.0 / 6.173.0 | سوئیت تست |

## ۴. ابزارهای شبیه‌سازی مهندسی

| ابزار | نتیجه واقعی | وضعیت |
|-------|-------------|-------|
| موتور پایتون پروژه (`acsim`) | اجرا شد: `main.py` پنج سناریو کامل (PID+Eco: ثابت‌دور 23.731 kWh، اینورتر 33.366 kWh — همه `SIMULATED`) | COMPLETED |
| سوئیت تست | **381 passed** در 152s + تست EnergyPlus با `ENERGYPLUS_BIN` سبز؛ پوشش 91.14%؛ ruff/format/pyright تمیز | COMPLETED |
| EnergyPlus | روی PATH نیست؛ باینری 26.2.0 از انتشار رسمی دانلود (254,821,638 بایت)، SHA-256=`15AB698803F459444EC3E97EE52AB9F99DB93A583819C7821B17DFCD7B4461E7`، استخراج و **اجرا شد** با کراس‌چک واقعی (144h): 1R1C ‏MAE=5.605°C، 2R2C ‏MAE=6.018°C | COMPLETED (فقط dev؛ هرگز runtime) |
| OpenModelica | غایب — مسیر جایگزین Python/EnergyPlus (بالا) | NOT VERIFIED (و غیرلازم اعلام‌شده) |
| PlatformIO/ESP32 | غایب — فاز ۱۰ | BLOCKED |

## ۵. داده‌ها و ذخیره‌سازی

| مورد | نتیجه واقعی | وضعیت |
|------|-------------|-------|
| EPW کاشان TMYx | 8760 رکورد پارس‌شده (`load_kashan_weather`) | COMPLETED |
| پایگاه دستگاه | `compatibility/device_database.json`: ‏35 رکورد (30 با پروتکل، 5 با `protocol=null`) | COMPLETED (دانه‌ای؛ تکمیل در Phase 2 دستور) |
| حجم `.venv` | 809.8 MB | COMPLETED |
| فضای آزاد C: | 11.88 GB — قبل از هر نصب بزرگ باید پایش شود | محدودیت فعال |
| خروجی‌های شبیه‌سازی | `results/` (CSV/JSON/PNG gitignored) + `results/energyplus_xcheck/` (gitignored در F4) | COMPLETED |

## ۶. نمودار، داشبورد، گزارش

| قابلیت | نتیجه | وضعیت |
|--------|-------|-------|
| داشبورد Streamlit | `app.py` نه تب؛ AppTest سبز در سوئیت | COMPLETED |
| وب تعاملی | GitHub Pages زنده و HTTP 200 تأییدشده (بازسازی در هر ریلیز در فاز ۹/۱۱) | COMPLETED |
| گزارش PDF/متنی | `acsim/lab_pdf.py` + خروجی‌های Markdown پروژه | COMPLETED |

## ۷. محدودیت‌های محیط (صریح، بدون پنهان‌سازی)

1. **دیسک 11.88 GB آزاد**: نصب PlatformIO/ESP-IDF/هر مدل بزرگ با دروازه فضای خالی؛
   باینری EnergyPlus در Temp (`%TEMP%\kilo`) است و با SHA-256 بالا قابل دانلود مجدد است.
2. **شبکه کند/ناپایدار**: دانلود 254 MB بیش از یک ساعت طول کشید و قطع شد؛ قاعده ثابت:
   `UV_HTTP_TIMEOUT=900`، `UV_CONCURRENT_DOWNLOADS=1`، retry؛ موفقیت فقط با خروجی واقعی.
3. **RAM ‏7.9 GB و CPU ‏2 هسته**: شبیه‌سازی‌های سنگین (Sobol بزرگ) باید با seed و اندازه کنترل‌شده اجرا شوند.
4. **سخت‌افزار واقعی غایب**: هیچ ESP32/گیرنده IR/حسگر/توان‌سنجی در محیط نیست ← هر ادعای HIL ممنوع.
5. **متن رسمی ASHRAE Guideline 14 در دست نیست**: آستانه‌ها فعلاً `REFERENCE_DATA` ثانویه‌اند.
6. **تعرفه رسمی توانیر در پروژه نیست**: ساخته نمی‌شود؛ تا یافتن منبع رسمی `USER_PROVIDED` می‌ماند.
7. هویت git محلی تاریخی placeholder بوده؛ پیش از ریلیز نهایی باید توسط کاربر اصلاح شود (BLOCKED).

## ۸. معماری اجرایی پیشنهادی (منطبق با واقعیت بالا، تفصیل در Phase 1)

```
داده واقعی (EPW/دیتاشیت با منبع) ──► LabState (منبع واحد پارامتر)
        │
        ├──► موتور پایتون: حرارت (1R1C/2R2C) + کولر (دورثابت/اینورتر، DOE-2)
        │         + کنترلرها (Legacy/PID/MPC/Adaptive/Economizer)
        ├──► مرجع dev فقط: EnergyPlus 26.2 (کراس‌چک، هرگز runtime)
        └──► داشبورد Streamlit + وب GitHub Pages (انتشار)
سخت‌افزار: طراحی IR-only + فریمور (فاز ۱۰) ── BLOCKED تا خرید کاربر
```

اصل حاکم در همه فازها: برچسب شواهد (`SIMULATED`/`ASSUMED`/`REFERENCE_DATA`/
`REAL_MEASURED`) هرگز جعل نمی‌شود؛ ناموجود = `UNKNOWN`؛ مرز ایمنی فقط IR.

## ۹. امکان‌سنجی و وضعیت کلی پروژه در لحظه ممیزی

| بخش دستورالعمل MASTER | وضعیت |
|------------------------|-------|
| Phase 0 ممیزی | COMPLETED (همین گزارش) |
| Phase 1 معماری | IN PROGRESS (نگاشت روی ماژول‌های موجود، بعدی) |
| Phase 2 داده واقعی ۱۰ خانواده | NOT VERIFIED (DB فعلی ۳۵ رکوردی است؛ پژوهش دیتاشیت نشده) |
| Phase 3 مدل فیزیکی | COMPLETED جزئی (F4) + IN PROGRESS (رفع نقص زاویه تابش با دروازه EnergyPlus) |
| Phase 4 الکتریکی | COMPLETED جزئی (`acsim/electrical.py`) — مستندسازی صریح مانده |
| Phase 5 اقلیم/ساختمان | IN PROGRESS (فقط کاشان؛ ۵ شهر دیگر مانده) |
| Phase 6 مبنا | IN PROGRESS (۵ سناریو هست؛ سوئیت بنچمارک KPI مانده) |
| Phase 7 بهینه‌سازی | IN PROGRESS (PID/MPC موجود؛ ارتقاهای F5 مانده) |
| Phase 8 مقایسه/اعتبارسنجی | NOT VERIFIED (کراس‌چک EnergyPlus هست؛ گزارش مقایسه‌ای+کالیبراسیون مانده) |
| Phase 9 داشبورد/وب | COMPLETED جزئی (داشبورد+Pages زنده؛ تجزیه app.py و parity مانده) |
| Phase 10 سخت‌افزار | BLOCKED (خرید کاربر + نصب PlatformIO) |
| Phase 11 تحویل نهایی | NOT VERIFIED (ماتریس نهایی و انتشار ریلیز مانده) |

نتیجه امکان‌سنجی: پروژه روی همین ماشین کاملاً قابل ادامه تا «نسخه نرم‌افزاری نهایی +
انتشار وب» است. تنها مسیر مسدود، اعتبارسنجی فیزیکی/HIL است که نیازمند خرید سخت‌افزار
توسط کاربر است و تا آن زمان هیچ نتیجه‌ای از جنس اندازه‌گیری واقعی صادر نمی‌شود.
