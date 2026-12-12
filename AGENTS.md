# AGENTS.md — راهنمای 궤道 برای Agentها

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ایجاد: ۲۰۲۶-۱۲-۰۸

## ۱. معرفی پروژه

پروژه AC-ECO UNIVERSAL یک سامانه برای بهینه‌سازی مصرف برق کولرهای گازی اسپटल است. شامل موتور شبیه‌سازی حرارتی، مدل کولر دورثابت/اینورتر، کنترلرهای پیشرفته (PID/MPC/Adaptive/Economizer)، پارسر داده‌های آب‌هوایی EPW کاشان، و داشبورد Streamlit.

## ۲. محیط اجرا

- مسیر اصلی: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
- Python: 3.13.8 (venv در `.venv/`)
- اجرای تست‌ها: `.venv/Scripts/python.exe -m pytest tests/`
- اجرای simulating: `.venv/Scripts/python.exe main.py`
- ruff: `.venv/Scripts/ruff check .` و `.venv/Scripts/ruff format .`
- فایل‌های simulate خروجی: `results/`

## ۳. ساختار کلیدی

```
acsim/
  simulation.py        # موتور simulating (run_case / run_all)
  air_conditioner/
    base.py            # FixedSpeedAC / InverterAC (پایه)
    enhanced_ac.py     # EnhancedFixedSpeedAC / EnhancedInverterAC (پیشرفته)
  thermal.py           # Room ۱R1C (پایه)
  thermal/
    room_model.py      # EnhancedRoom (پیشرفته با رطوبت/نفوذ/بار نهان)
  controllers.py       # PID / MPC / AdaptiveSetpoint / Economizer + legacy
  weather/
    epw_parser.py      # EPWParser + WEATHER_PROFILES (6 شهر) + load_kashan_weather
tests/
  test_models.py       # تست‌های پایه (۴۱ مورد کل)
  test_enhanced.py     # تست‌های پیشرفته
main.py                # نقطه ورودی (۵ سناریو: Legacy/PID/MPC/Eco)
config.json            # پیکربندی شبیه‌سازی
weather/kashan_tmyx_2011_2025/  # داده TMYx کاشان (۸۷۶۰ ردیف EPW)
weather/{tehran,ahvaz,bandarabbas,rasht,mashhad}_tmyx_2011_2025/  # TMYx پنج شهر دیگر (فاز ۵)
```

## ۴. قاعده‌های کدنویسی

- ruff format و ruff check باید ۰ خطا داشته باشند
- کام dance (COMMENT) اضافه نکن (طبق دستور principal)
- پارامترهای فرضی را با برچسب ASSUMED علامت‌گذاری کن
- هر تغییر مهم را در DECISION_LOG.md ثبت کن
- فایل‌های اصلی را بدون بکاپ overwrite نکن
- هیچ secret یا API key را در کد ذخیره نکن

## ۵. فازهای اجرا (Roadmap)

| فاز | توضیحات | وضعیت |
|-----|----------|-------|
| PHASE 0 | ممیزی و تثبیت پروژه | PASSED |
| PHASE 1 | تحقیق بازار کولرهای ایران | DONE (`docs/MARKET_RESEARCH_IRAN.md`, 2026-12-11) |
| PHASE 2 | معماری محصول (Universal Core + Adapters) | DONE (`docs/PRODUCT_ARCHITECTURE.md`, 2026-12-11) |
| PHASE 3 | موتور فیزیکی (حرارت/رطوبت/بار/کولر) | IN PROGRESS (هسته کامل؛ کالیبراسیون REAL_MEASURED مسدود) |
| PHASE 4 | کنترلرها (PID/MPC/Adaptive/Economizer) | IN PROGRESS (بخش پایه انجام شده) |
| PHASE 5 | Digital Twin سه‌بعدی | PARTIAL (پیش‌نمایش ایستا + نمای وب؛ دوقلوی زنده نیاز سخت‌افزار) |
| PHASE 6 | طراحی سخت‌افزار ESP32 + IR | PARTIAL (طراحی آماده؛ خرید برد مسدود) |
| PHASE 7 | پایگاه داده سازگاری کولرها | DONE seed (۳۵ رکورد؛ سریالایزرهای LG/Samsung/Hisense/TCL انجام شدند) |
| PHASE 8 | داشبورد و حافظه | PARTIAL (داشبورد + وب تعاملی؛ حافظه ابری مسدود) |
| PHASE 9 | اعتبارسنجی | PARTIAL (پروتکل HIL آماده؛ اجرا نیاز سخت‌افزار) |
| PHASE 10 | نمونه اولیه سخت‌افزار | NOT STARTED |
| PHASE 11 | آزمایش واقعی (A/B) | NOT STARTED |
| PHASE 12 | محصول نهایی | NOT STARTED |

## ۶. победи PHASE 0

- ۴۱/۴۱ تست موفق
- ruff ۰ خطا
- main.py اجرا موفق (۵ سناریو)
- داده EPW کاشان ۸۷۶۰ ردیف ، ۰ خطای پارس
- فایل‌های PROJECT_AUDIT.md، PROJECT_STATUS.md، RISK_REGISTER.md، DECISION_LOG.md، SOURCE_REGISTRY.md، AGENTS.md ایجاد شده

## ۷. مواردی که نیاز به تأیید کاربر دارند

- اتصال مخزن GitHub خصوصی و آنهایی پروژه
- اتصال حساب Cloudflare (در مراحل زیرساخت ابری)
- فعال‌سازی Billing (ممنوع بدون تأیید صریح)

## ۸. campagne‌های खöffnung (در صورت نیاز)

اگر Session جدید شروع می‌شود، ابتدا این فایل‌ها را بخوان:
1. `PROJECT_STATUS.md` — وضعیت فعلی
2. `DECISION_LOG.md` — تاریخچه تصمیمات
3. `RISK_REGISTER.md` — ریسک‌های offen
4. `SOURCE_REGISTRY.md` — ثبت منابع
5. `AGENTS.md` — این فایل
