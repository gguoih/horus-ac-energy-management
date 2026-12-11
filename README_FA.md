# سامانه مدیریت انرژی کولر گازی HORUS — نسخه توسعه v0.1

نقطه شروع قابل اجرای نرم‌افزاری پروژه؛ **نه محصول آماده نصب روی برق شهر** و نه اثبات صرفه‌جویی واقعی. همه خروجی‌ها برچسب شواهد دارند (`SIMULATED`، `ASSUMED`، `REAL_MEASURED` و…) و هیچ عددی بدون داده اندازه‌گیری‌شده، «واقعی» معرفی نمی‌شود.

## قابلیت‌ها

- مدل حرارتی اتاق 1R1C با رطوبت، نفوذ هوا و بار نهان؛ مدل کولر دورثابت و اینورتر با نقشه کارایی، قفل‌های روشن/خاموش کمپرسور و توان فن
- کنترلرهای Legacy، PID، MPC (با میانگین‌گیری وظیفه‌ای درون گام برای دورثابت)، ست‌پوینت تطبیقی و اکونومایزر
- گام زمانی متغیر: تقسیم دقیق مدت بر گام (مثلاً ۲۴ ساعت با گام ۷ دقیقه = ۲۰۵ گام کامل + گام پایانی ۵ دقیقه) و درون‌یابی زمانی داده آب‌وهوا
- داده واقعی آب‌وهوای کاشان (EPW TMYx، ۸۷۶۰ ساعت) و لودر CSV با بازگشت خودکار کدگذاری UTF-8 ← Latin-1
- کالیبراسیون با NMBE/CVRMSE (با درجه آزادی `n-p`) و ارزیابی ASHRAE Guideline 14؛ کیفیت جفت‌سازی زمانی گزارش می‌شود
- تحلیل عدم‌قطعیت Monte Carlo با توزیع‌های نرمال/یکنواخت، کران‌ها، ثبت خطاهای نمونه و خروجی CSV/JSON
- داشبورد Streamlit فارسی (۷ صفحه: داشبورد، ثبت دستگاه، ورودی داده، شبیه‌سازی با پیش‌نمایش سه‌بعدی، گزارشات با دانلود، تحلیل عدم‌قطعیت، تنظیمات) روی `localhost`؛ نسخه آزمایشگاه مهندسی و راهنما هم در آن هست. نسخه آنلاین تعاملی مرورگری (رایگان، بدون نیاز به روشن‌بودن ماشین محلی): https://gguoih.github.io/horus-ac-energy-management/ — شبیه‌سازی در خود مرورگر با JavaScript اجرا می‌شود (نسخه ساده‌شده موتور پایتون، همه خروجی‌ها `SIMULATED`)
- پل ESP32 (قرارداد JSON سریال + کلیدهای اختیاری انرژی/وضعیت)، سریالایزرهای IR ‏Gree/Carrier/Midea (ارسال فیزیکی هنوز stub)، اسکافولد بات تلگرام با توکن فقط از محیط

## اجرا

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python main.py        # ۵ سناریو در results/
start.bat             # داشبورد Streamlit (localhost)
```

## آزمون و کیفیت

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
pwsh -ExecutionPolicy Bypass -File scripts\run_environment_check.ps1
```

متغیرهای محیطی: `.env.example` را به `.env` کپی کنید و مقادیر واقعی را فقط در `.env` محلی بگذارید (در Git نادیده گرفته می‌شود).

## حدود اعتبار

پارامترهای `config.json` فرضی‌اند (`ASSUMED`) و مدل هنوز با داده واقعی کولر کالیبره نشده است؛ درصد صرفه‌جویی نباید تبلیغ یا تضمین شود. Firmware ‏ESP32 هنوز روی برد کامپایل/تست نشده است. مجوز پروژه Apache License 2.0 است (متن کامل در `LICENSE`).

## مستندات

`docs/USER_GUIDE_FA.md`، `docs/PROJECT_STATUS.md`، `docs/EQUIPMENT_ARCHITECTURE.md`، `docs/VISUAL_3D_ROADMAP.md`، `docs/SAFETY_REQUIREMENTS.md`، `docs/ESP32_PROTOCOL.md`، `docs/CLOUDFLARE_TUNNEL_FA.md`.
