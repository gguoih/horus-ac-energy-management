# سامانه مدیریت هوشمند انرژی کولر گازی — نمونه دیجیتال v0.1

این بسته، نقطه شروع قابل اجرا برای شبیه‌سازی نرم‌افزاری پروژه است؛ **نه محصول آماده نصب روی برق شهر** و نه اثبات صرفه‌جویی واقعی.

## قابلیت‌های نسخه 0.1

- مدل حرارتی پیشرفته یک اتاق (1R1C + رطوبت + بار لن + نفوذ هوا)
- دو مدل رفتاری برای کولر ثابت‌دور و اینورتر (با نقشه کارایی و کاهش ظرفیت)
- کنترلرهای پیشرفته: PID، MPC ساده، تنظیم تطبیقی نقطه quedado، آزاد cooled
- استفاده از داده‌های آب‌هوایی واقعی کاشان (EPW TMYx ۲۰۱۱-۲۰۲۵، ۸۷۶۰ ساعت)
- محاسبه انرژی از توان مدل‌شده بر حسب kWh
- خروجی CSV و نمودار دما و توان
- داشبورد Streamlit برای نمایش نتایج
- آزمون‌های نرم‌افزاری پایه (۹ تست)

## پیش‌نیاز

Python 3.10 یا جدیدتر. برای نصب وابستگی‌ها:

```bash
# وابستگی‌های اصلی
python -m pip install -r requirements.txt

# وابستگی‌های توسعه (تست و کنترل کیفیت کد)
python -m pip install -r requirements-dev.txt

# وابستگی‌های اختیاری (داشبورد، سخت‌افزار، ترمودینامیک)
python -m pip install -r requirements-optional.txt
```

## اجرا

از پوشه اصلی پروژه:

```bash
python main.py
```

خروجی‌ها در `results/` ذخیره می‌شوند:
- `simulation_results.csv`
- `summary.json`
- `temperature_*.png`
- `power_*.png`

اجرای آزمون‌ها:

```bash
python -m pytest tests/ -v
```

بررسی محیط توسعه:

```powershell
pwsh -ExecutionPolicy Bypass -File scripts\run_environment_check.ps1
```

اجرای داشبورد (فقط روی localhost):

```bash
streamlit run dashboard/streamlit_app.py
```

## ساختار پروژه

```
ac_energy_management_v0_1/
├── main.py                          # نقطه ورود — اجرای ۴ سناریو
├── config.json                      # پیکربندی — پارامترها 대부분 فرضی
├── config_backup.json               # نسخه قبلی پیکربندی
├── requirements.txt                 # وابستگی‌های اصلی
├── requirements-dev.txt             # وابستگی‌های توسعه
├── requirements-optional.txt        # وابستگی‌های اختیاری
├── README_FA.md                     # این فایل
├── reference_unit_24000.json        # مرجع کولر GPlus GAC-HF24TQ1
├── reference_unit_24000.previous.json
├── source_review.txt
├── .gitignore                       # نادیده گرفتن فایل‌های موقت و خروجی
├── acsim/
│   ├── __init__.py
│   ├── simulation.py                # حلقه اصلی شبیه‌سازی + خروجی CSV/JSON/PNG
│   ├── simulation.py.before_stop_fix
│   ├── thermal/
│   │   ├── __init__.py              # EnhancedRoom، Room (سازگار قبلی)، پارامترها
│   │   └── room_model.py            # مدل حرارتی پیشرفته (رطوبت، بار لن، نفوذ)
│   ├── thermal.py                   # مدل قبلی (برای سازگاری)
│   ├── air_conditioner/
│   │   ├── __init__.py              # FixedSpeedAC، InverterAC (قبلی + پیشرفته)
│   │   ├── base.py                  # مدل‌های قبلی FixedSpeedAC/InverterAC
│   │   └── enhanced_ac.py           # مدل‌های پیشرفته (نقشه کارایی، SHR، circulating loss)
│   ├── air_conditioner.py           # قبلی (برای سازگاری)
│   ├── controllers.py               # کنترل‌های پایه + پیشرفته (PID/MPC/Adaptive/Economizer)
│   ├── weather/
│   │   ├── __init__.py              # EPW Parser — load_kashan_weather()
│   │   └── epw_parser.py            # پارس فایل .epw (۸۷۶۰ رکورد)
│   └── models/                      # (ر.predict برای مدل‌های آینده)
├── controllers/                     # (알گوریتم‌های کنترل برای توسعه آینده)
├── dashboard/
│   ├── streamlit_app.py             # داشبورد Streamlit
│   └── pages/                       # صفحات آینده داشبورد
├── hardware/                        # (لایه انتزاع سخت‌افزار برای توسعه آینده)
├── firmware/                        # (برنامه میکروکنترلر برای توسعه آینده)
├── metering/                        # (اندازه‌گیری و تحلیل مصرف برای توسعه آینده)
├── scripts/
│   └── run_environment_check.ps1    # اسکریپت بررسی محیط توسعه
├── tests/
│   └── test_models.py               # ۹ آزمون واحد
├── tests_backup/
├── acsim_backup/
├── backup_before_comfort_model/
├── backup_before_compressor_upgrade/
├── backup_phase0_20261207_1345/
├── weather/
│   └── kashan_tmyx_2011_2025/       # داده TMYx کاشان (فایل .epw اصلی — تغییر ندهید)
│       └── IRN_ES_Kashan.407850_TMYx.2011-2025.epw
├── results/                         # خروجی‌های شبیه‌سازی (CSV, JSON, PNG)
├── reports/                         # گزارش‌های مهندسی و بررسی محیط
├── docs/
│   ├── architecture/
│   ├── audit/PROJECT_AUDIT.md
│   ├── engineering/
│   ├── safety/
│   └── testing/
├── research/
├── datasets/
├── .venv/                           # محیط مجازی Python (نടrack شود)
└── .pytest_cache/
```

## حدود اعتبار مدل

پارامترهای config فعلاً **فرض نمونه** هستند، نه مشخصات کولر یا ساختمان واقعی کاربر. توان و ظرفیت سرمایش در این نسخه مدل ساده‌شده‌اند. مدل هنوز با داده‌های اندازه‌گیری‌شده از کولر واقعی کالیبره نشده است؛ بنابراین درصد صرفه‌جویی حاصل از آن نباید تبلیغ یا تضمین شود.

## نقشه راه مهندسی

1. تأیید واحدها، پایداری عددی و صحت آزمون‌های پایه
2. جایگزینی پارامترهای فرضی با مشخصات اتاق و کولر مرجع
3. افزودن داده آب‌وهوای کاشان و بارهای داخلی (انجام شده — EPW Parser)
4. افزودن سناریوهای ثابت‌دور و اینورتر بر اساس داده سازنده/اندازه‌گیری
5. افزودن کنترل قاعده‌محور پیشرفته و سپس MPC (انجام شده — کنترلرهای پیشرفته)
6. مدل‌سازی خطاهای سنسور، قطع برق، ری‌استارت و IR
7. کالیبراسیون با کنتور انرژی معتبر و آزمون A/B
8. طراحی سخت‌افزار و بررسی ایمنی توسط مهندس واجد صلاحیت

## ایمنی

این نرم‌افزار هیچ اتصال یا کنترل واقعی به برق شهر ندارد. هرگونه طراحی/آزمون مدار متصل به برق شهر، کنتور مسیر قدرت، حفاظت، عایق‌بندی و EMC باید توسط متخصص واجد صلاحیت انجام شود. کنترلر کارخانه‌ای کولر و حفاظت‌های آن نباید دور زده شوند.
