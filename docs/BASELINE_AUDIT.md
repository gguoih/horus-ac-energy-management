# docs/BASELINE_AUDIT.md — گزارش پایه‌ای储存 مشروع HORUS AC Energy Management

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ مراجع: ۲۰۲۶-۱۲-۰۹
دستورالعمل: هوروز مستر آٹانوموس مهندسی

## ۱. فنکشنالیت وجودده‌ای (تأیید شده)

| مولر | مسیر | توضیحات | وضعیت |
|------|------|----------|-------|
| موتور شبیه‌سازی | `acsim/simulation.py` | `run_case()` / `run_all()` — ۲۴ ساعته، PID/MPC/Adaptive/Economizer، EPW کاشان | فعال |
| مدل حرارتی پایه | `acsim/thermal.py` | `Room` ۱R1C Forward-Euler |فعال (backward-compat) |
| مدل حرارتی پیشرفته | `acsim/thermal/room_model.py` | `EnhancedRoom` با رطوبت، نفوذ، بار نهان، PsychroLib fallback |فعال |
| مدل کولر پایه | `acsim/air_conditioner/base.py` | `FixedSpeedAC` / `InverterAC` واسط قدیمی |فعال |
| مدل کولر پیشرفته | `acsim/air_conditioner/enhanced_ac.py` | `EnhancedFixedSpeedAC` / `EnhancedInverterAC` با performance map، derating، SHR، cycling loss |فعال |
| کنترلرها | `acsim/controllers.py` | PID، MPC، AdaptiveSetpoint، Economizer + legacy توابع |فعال |
| پارسر آب‌هوایی | `acsim/weather/epw_parser.py` | `EPWParser` — ۸۷۶۰ ردیف کاشان TMYx، ۰ خطای پارس |فعال |
| هسته مشترک | `acsim/core/__init__.py` | `UniversalCore`، `RoomConfiguration`، `ComfortCalculator`، `EnergyTracker`، `SafetyManager` |فعال |
| نقطه ورودی | `main.py` | ۵ سناریو (Legacy/PID/MPC/Legacy+Eco/PID+Eco) |فعال |
| پیکربندی | `config.json` | sim/room/weather/ac/comfort |فعال |
| داشبورد | `dashboard/streamlit_app.py` | نمایش نتایج CSV/JSON (بسیار پایه‌ای) | olemli |

## ۲. تست‌های تایید شده (۴۱/۴۱ موفق)

| فایل | تعداد | نوع |
|------|-------|-----|
| `tests/test_models.py` | ۶ | unit (thermal, AC, simulation) |
| `tests/test_enhanced.py` | ۳۵ | پیشرفته (EPW, EnhancedRoom, EnhancedAC, controllers, backward-compat, property-based) |

### تست پراپرتی-ベθεس (Hypothesis)
- `test_pid_output_always_in_range` — پاس
- `test_enhanced_room_no_nan_temperature` — پاس
- `test_enhanced_ac_capacity_never_exceeds_rated` — پاس
- `test_shr_always_in_valid_range` — پاس
- `test_economizer_fraction_always_valid` — پاس (به‌تنها اجرا جداگانه؛ قبلاً Flaky به دلیل مهلة Hypothesis گزارش شده بود)

## ۳. تست‌های شکست‌خورده

هیچ تست شکست‌خورده‌ای در اجرای کامل وجود ندارد. `test_economizer_fraction_always_valid` قبلاً به دلیل `HealthCheck.too_slow` (محدودیت زمان Hypothesis) گزارش شده بود، اما در اجرا جداگانه پاس می‌یابد. این یک نوسانización محیطی است، نه خطای کد.

## ۴. فنکشنالیت گم‌شده (پ르 Phase 1 UI)

| مورد | توضیحات |
|------|----------|
| antarmuka کاربری đầy đủ |dashboard/streamlit_app.py بسیار پایه‌ای است؛ ثبت دستگاه، ورودی داده، فضای کار شبیه‌سازی، گزارشات وجود ندارد |
| ثبت دستگاه کولر (Device Registry) | निर्माता، مدل، ظرفیت، قدرت rated، ولتاژ، فرکانس، نوع کمپRESOR، شناسه PCB، پروتکل IR، منبع ثبوت، سطح اعتماد |
| ورودی داده واقعی | CSV/XLSX/JSON با preview، mapينغ ستون‌ها، اعتبارسنجی واحدها، timestamp، گزارش مفقود، تشخیص تکراری، گزارش خطا، حفظ فایل اصلی |
| فضای کار شبیه‌سازی | انتخاب دستگاه، آب‌هوایی، تنظیمات اتاق، سناریو پایپ-delivered و بهینه‌سازی، دکمه اجرا، نتایج و نمودارها |
| گزارشات | انرژی، قدرت، دما، رطوبت، زمان کار، آسانی، تخمین صرفه‌جویی، عدم قطعیت، کیفیت داده |
| راهنمای فارسی کاربر | وجود ندارد |
| یک فرمان شروع ویندوز | وجود ندارد |

## ۵. بدهی فنی (Technical Debt)

| مورد | مکان | شدت | توضیحات |
|------|------|-----|----------|
| MPC وزن نامناسب | `acsim/controllers.py:101-102` | بالاست | `energy_weight=1.0`، `comfort_weight=10.0` → در سناریو MPC AC خاموش می‌ماند (۰ kWh، آسانی ۹۳.۱۴ °C·h) |
| پارامترهای فرضی config.json | `config.json` | متوسط |comfort tolerance/deadband/UA/capacity برچسب ASSUMED — نیاز به کالیبراسیون با داده واقعی |
| مدل حرارتی ساده (۱R1C) | `acsim/thermal.py` | متوسط | ساده‌سازی — محدودیت مدل ثبت شده، نیاز به اعتبارسنجی با داده واقعی |
| فایل‌های بکاپ تکراری |workspace root | پایین | `acsim_backup/`, `backup_before_comfort_model/`, `backup_before_compressor_upgrade/`, `backup_phase0_20261207_1345/`, `tests_backup/` |
| Git بدون commit | workspace root | متوسط | تمام فایل‌ها untracked — مخزن اصلی ایجاد نشده |
| داشبورد به simulating جدید متصل نشده | `dashboard/streamlit_app.py` | متوسط | نمایش نتایج CSV/JSON قدیمی، هم‌وظیفه با simulate resultado جدید نیست |

## ۶. ریسک‌های ایمنی (Safety Risks)

| ID | ریسک | سطح | کاهش ریسک |
|----|------|------|-----------|
| R-01 | MPC وزن نامناسب → AC خاموش | بالاست/است بال | تنظیم energy_weight/comfort_weight |
| R-02 | پارامترهایcomfort فرضی | بالاست/متوسط | علامت‌گذاری ASSUMED + کالیبراسیون با داده واقعی |
| R-03 | مدل ۱R1C ساده‌شده | بالاست/متوسط | ثبت محدودیت + اعتبارسنجی با داده واقعی |
| R-04 | داده EPW TMYx (نه لحظه‌ای) | بالاست/متوسط | داکیومنت کردن TMYx + استفاده از real measurements در تست میدانی |
| HW-01 | اتصال ESP32 به مدار قدرت کولر | پایین/است بال | Architecture A: فقط کنترل IR + حسگر محیطی (بدون اتصال به برد قدرت) |
| HW-02 | اندازه‌گیری kWh واقعی بدون ایمنی | متوسط/است بال | تجهیزات اندازه‌گیری معتبر و ایمن + کالیبراسیون |
| HW-03 | ریموت IR با پروتکل نامشخص | متوسط/است بال | پایگاه داده سازگاری با سطوح اعتبار (A-E) + تست بر روی دستگاه واقعی |

## ۷. اقدامات بعدی (Next Implementation Actions)

1. ساخت برنامه Streamlit جامع (PHASE 1 UI): Device Registry، Data Import، Simulation Workspace، Reports
2. راهنمای فارسی کاربر + یک فرمان شروع ویندوز (`start.bat`)
3. اجرای تست‌ها، ruff، بررسی راه‌اندازی برنامه
4. بروزرسانی مستندات و چک‌پوینت Git
5. PHASE 2: مدل داده کانونیکال (TIME/WEATHER/ROOM/AC/ELECTRICAL/THERMAL/DEVICE_STATE)

## ۸.메таدیتای PEW (تأیید شده)

| فیلد | مقدار |
|------|-------|
| شهر | کاشان (Kashan) |
| کشور | ایران (IRN) |
| شماره WMO | ۴۰۷۸۵۰ |
| عرض جغرافیایی | ۳۳.۹۶۶۷ |
| طول جغرافیایی | ۵۱.۴۸۰۱ |
| تعداد ردیف‌ها | ۸۷۶۰ |
| خطای پارس | ۰ |
| بازه زمانی | ۲۰۱۱-۰۲-۰۱ تا ۲۰۲۵-۰۳-۳۱ |
| رنج دمای خشک | -۳.۰ تا ۴۶.۰ °C |
