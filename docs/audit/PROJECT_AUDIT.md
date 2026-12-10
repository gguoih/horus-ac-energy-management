# گزارش ممیزی کامل پروژه AC Energy Management v0.1 — فاز ۰

**مسیر پروژه:** `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`  
**تاریخ ممیزی:** ۱۳ آذر ۱۴۰۳ (۷ دسامبر ۲۰۲۶)  
**مهندس مسئول:** تیم R&D کد Kilo  
**نسخه فایل:** PROJECT_AUDIT.md v1.0

---

## ۱. نمای کلی وضعیت پروژه

| مورد | وضعیت | توضیح |
|------|-------|-------|
| فایل‌های اصلی | ✅ سالم | main.py, config.json, requirements.txt, README_FA.md |
| ماژول شبیه‌سازی | ✅ قابل اجرا | acsim/thermal.py, air_conditioner.py, controllers.py, simulation.py |
| تست‌های واحد | ✅ ۹/۹ پاس | tests/test_models.py |
| داده آب‌هوایی | ✅ موجود | weather/kashan_tmyx_2011_2025/IRN_ES_Kashan...epw |
| فایل مرجع کولر | ✅ موجود | reference_unit_24000.json |
| محیط Python | ✅ 3.13.8 | .venv با numpy, matplotlib |
| Git ریپازیتوری | ❌ عدم وجود | نیاز به راه‌اندازی با تأیید مالک |
| استラクタ कठिन | ❌ نیست | پروژه تک‌پوشه، بدون ماژول‌بندی engineered |

**امتیاز کل آموزشی:** ۴.۵/۱۰ — پایهریافت، نیازمند توسعهplays инженерی گسترده

---

## ۲. ساختار فایل‌ها

```
ac_energy_management_v0_1/
├── main.py                                 # ورودی برنامه — اجرا ۴ سناریو
├── config.json                             # پیکربندی — پارامترها 대부분 فرضی
├── config_backup.json                      # نسخه قبلی پیکربندی
├── requirements.txt                        # numpy>=1.26, matplotlib>=3.8
├── README_FA.md                            # مستندات فارسی 프로젝та
├── reference_unit_24000.json              # مرجع کولر GPlus GAC-HF24TQ1
├── reference_unit_24000.previous.json     # نسخه قبلی مرجع
├── source_review.txt                       # بررسی کد قدیمی (nasbshodeh، ممکن است dust کد فعلی باشد)
├── acsim/
│   ├── __init__.py                        # خالی
│   ├── thermal.py                         # مدل ۱R1C — Forward Euler
│   ├── air_conditioner.py                 # FixedSpeedAC, InverterAC
│   ├── controllers.py                     # baseline_setpoint, scheduled_setpoint
│   ├── simulation.py                      # حلقه اصلی شبیه‌سازی + خروجی CSV/JSON/PNG
│   └── simulation.py.before_stop_fix      # نسخه قبلی با باگ شمارش استاپ
├── tests/
│   ├── test_models.py                     # ۹ تست واحد
│   └── __pycache__/
├── results/                               # خروجی‌های قبلی (CSV, JSON, PNG)
├── weather/kashan_tmyx_2011_2025/         # داده TMYx کاشان
│   ├── IRN_ES_Kashan.407850_TMYx.2011-2025.epw
│   ├── ...clm, .ddy, .stat, .rain, .pvsyst, .wea
├── .venv/                                 # محیط مجازی Python
├── backup_before_compressor_upgrade/      # نسخه قبلی آপگрейد کمپرسور
├── backup_before_comfort_model/           # نسخه قبلی مدل آسایش
├── acsim_backup/                          # نسخه قبلی acsim
├── tests_backup/                          # نسخه قبلی تست‌ها
└── backup_phase0_20261207_1345/           # بک‌آپ فعلی فاز ۰ (تازه ساخته شده)
```

---

## ۳. بررسی فایل‌های کلیدی

### ۳.۱ main.py
```
from acsim.simulation import run_all
summaries = run_all()
# نمایش ۴ خط خلاصه در کنسول
```
- **وضعیت:** کار می‌کند، خروجی قابل چاپ است.
- **نقص:** بدون آرگومان خط فرمان، بدون لاگگذاری، بدون حالت dry-run، بدون نمایش وضعیت SIMULATION.

### ۳.۲ config.json
پارامترهای فعلی (همه بار بار استخراج نشده، فرضی):
```json
{
  "simulation": { "duration_hours": 24, "dt_minutes": 5, "initial_indoor_c": 29.0 },
  "room": {
    "ua_w_per_k": 180.0,
    "thermal_capacity_wh_per_k": 4500.0,
    "internal_gain_w_occupied": 350.0,
    "internal_gain_w_unoccupied": 80.0,
    "solar_gain_w_peak": 650.0
  },
  "weather": { "mean_outdoor_c": 36.0, "daily_amplitude_c": 5.0 },
  "ac": {
    "fixed_speed": { "cooling_capacity_w": 7034, "input_power_w": 1600.0 },
    "inverter": { "max_cooling_capacity_w": 5200.0, "max_input_power_w": 1700.0, "min_fraction": 0.22 }
  },
  "comfort": { "occupied_setpoint_c": 25.0, "unoccupied_setpoint_c": 27.0, "deadband_c": 0.6 }
}
```
**مشکلات:**
- `fixed_speed.input_power_w: 1600` در حالی که مرجع `2237` تخمین می‌دهد (اختلاف ۲۸٪)
- `inverter.max_cooling_capacity_w: 5200` کمتر از fixed_speed است — نامنطقی برای اینورتر واقعی
- `weather` فقط mean و amplitude، نه استفاده از EPW واقعی
- بار entrou به innen به سه دسته فقط (busy/unoccupied/solar) تقسیم شده

### ۳.۳ acsim/thermal.py — مدل حرارتی ۱R1C
```python
def step(self, outdoor_c, internal_gain_w, solar_gain_w, cooling_w, dt_hours):
    net_heat_w = ua * (outdoor - indoor) + internal + solar - cooling
    indoor += (net_heat_w / capacity) * dt_hours
```
| مؤلفه | وضعیت | شرح |
|--------|-------|-----|
| معادله حرارت | ✅ صحیح | Forward Euler پایدار با dt=۵ دقیقه |
|UA (ضریب انتقال) | ⚠️ فرضی | ۱۸۰ W/K استخراج نشده از ابعاد/مصالح |
| ظرفیت حرارتی | ⚠️ فرضی | ۴۵۰۰ Wh/K استخراج نشده |
| رطوبت | ❌ عدم وجود | بار نهان (latent) مدل نشده |
| نفوذ هوا | ❌ عدم وجود | جداگانه از UA مدل نشده |
| تابش | ⚠️ ساده | فقط峰 زای ۶۵۰W با Sinus |
|血变ات | ❌ عدم وجود | أثر دمای 겉 بر روی EER/model کولر مد نظر نیست |

### ۳.۴ acsim/air_conditioner.py

**FixedSpeedAC:**
- ترموستات دوcase با 히ستریزیس (deadband/2) — صحیح
- توان ورودی ثابت هنگام ON — فرضی (در واقعیت در دمای خارج مختلف است)
- بدون min_on_time / min_off_time — ❌ نقص ایمنی
- بدون anti-short-cycle — ❌ نقص ایمنی

**InverterAC:**
```python
fraction = min(1.0, max(min_fraction, error / 4.0))
power = max_power * (fraction**1.08)
```
- مدولاسیون خطی ساده — ❌ نه منحنی واقعی اینورتر
- ظرفیت ماکزیمم ۵۲۰۰W کمتر از fixed ۷۰۳۴W — نامنطقی
- بدون EER متغیر — ❌ در واقعیت EER با fraction تغییر می‌کند

### ۳.۵ acsim/controllers.py
```python
baseline_setpoint: ۲۵°C ثابت
scheduled_setpoint: ۲۵°C occupied، ۲۷°C unoccupied
occupancy_profile: ۰۸:۰۰–۲۳:۰۰ (سخت، غیرقابل پیکربندی)
```
- کنترل Stateless — ❌ بدون State Machine
- بدون preserving state بین Stepها
- بدون управляемого min on/off

### ۳.۶ acsim/simulation.py
- حلقه ۲۴ ساعت با گام ۵ دقیقه — صحیح
- محاسبه kWh، degree-hours، starts/stops — کامل
- خروجی CSV کامل با هر متغیر حالت — خوب
- نمودارهای PNG برای هر سناریو — خوب
- **نقص:** استفاده از `synthetic_outdoor_temperature` نه داده EPW واقعی
- **نقص:** بدون data_source برچسب در خروجی‌ها
- **نقص:** نسخه قبلی `before_stop_fix` با باگ استاپ اضافه‌شده در پایان

---

## ۴. بررسی مدل کولر مرجع (reference_unit_24000.json)

| پارامتر | مقدار گزارش‌شده | منبع | وضعیت |
|---------|--------------|------|--------|
| مدل | GPlus GAC-HF24TQ1 | فروشنده | secondary |
| ظرفیت سرمایش | 7179 W / 24500 BTU | فروشنده | secondary |
| tipos | Fixed Speed Rotary | فروشنده | secondary |
| ولتاژ | 220–240V 50Hz | فروشنده | secondary |
| جریان | 10 A | فروشنده | secondary |
| EER | 3.21 | فروشنده | secondary |
| توان ورودی تخمینی | 2237 W | 7179/3.21 | ❌ محاسبه‌شده، تأیید نشده |
| power_factor | null | — | مفقود |
| پ تأیید شده | false | — | ⚠️ |

**نتیجه:** ۲۲۳۷W تخمین است، نهamount قطعی. هر ادعای صرفه‌جویی بر اساس آن غیرعلمی است.

---

## ۵. بررسی داده آب‌هوایی EPW کاشان

فایل: `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw`

| مشخصه | مقدار |
|--------|-------|
| شهر | کاشان، ایران |
| مختصات | ۳۳.۹۶۶۷°ش، ۵۱.۴۸۰۱°ق |
| ارتفاع | ۱۰۵۶ متر |
| دوره ثبت | ۲۰۱۱–۲۰۲۵ (۱۵ سال) |
| منبع | Climate.OneBuilding.org (NCEI ISD/ERA5) |
| متغیرها | دمای خشک/مرطوب، رطوبت، فشار، باد، DNI/DHI/GHI، ابر، بارش |

**وضعیت:** فایل کامل و معتبر وجود دارد، اما **داخل کد gebruikt نمی‌شود**. کد فعلی از `synthetic_outdoor_temperature(mean=36, amp=5)` استفاده می‌کند که differential واقعی ندارد.

---

## ۶. نتایج تست‌های خودکار (فاز ۰)

```
test_fixed_speed_switches_on ... ok
test_inverter_power_is_nonnegative ... ok
test_case_outputs_positive_energy ... ok
test_comfort_metrics_are_nonnegative ... ok
test_compressor_runtime_within_simulation_duration ... ok
test_compressor_starts_not_less_than_stops ... ok
test_summary_contains_temperature_statistics ... ok
test_cooling_reduces_temperature ... ok
test_heating_increases_temperature ... ok

Ran 9 tests in 0.034s — OK
```

**تحلیل کیفیت تست:**
| покрито | وضعیت |
|--------|-------|
| مدل حرارتی (cooling/heating) | ✅ پوشش 되어 있다 |
| مدل AC (power non-negative, fixed on) | ✅ پوشش شده |
| محاسبه انرژی مثبت | ✅ پوشش شده |
| سیکل‌های کمپرسور | ⚠️ فقط bounds، بدون validate min on/off |
| آسایش | ⚠️ فقط non-negative، بدون بررسی محدوده معقول |
| داده ناقص / قطع حسگر | ❌ عدم وجود |
| قطع ارتباط | ❌ عدم وجود |
| Fail-safe | ❌ عدم وجود |
| dữ liệu EPW | ❌ عدم وجود |

---

## ۷. تحلیل نتایج شبیه‌سازی فعلی (از results/summary.json)

| AC | استراتژی | kWh | ر펠ت آسایش (°C·h) | دما °C | زمان کارکرد h | استارت |
|----|----------|-----|-------------------|--------|--------------|--------|
| Fixed | Baseline | 16.93 | 0.00 | 25.22 | 10.58 | 11 |
| Fixed | Scheduled | 16.27 | 0.53 | 25.81 | 10.17 | 10 |
| Inverter | Baseline | 18.96 | 14.72 | 26.95 | 24.00 | 1 |
| Inverter | Scheduled | 17.52 | 19.36 | 27.54 | 23.00 | 1 |

**مشاهدات بحرانی:**
1. اینورتر ۲۴ ساعت کار می‌کند (ظرفیت ناکافی در مدل)
2. ر펠ت آسایش اینورتر بسیار بالاست (14.7–19.4)
3. صرفه‌جویی scheduled در fixed فقط ۳.۹٪ — با پیکربندی فعلی تأثیر کم
4. همه خروجی‌ها شبیه‌سازی است، هرگز تمیز نامش «داده واقعی» نباشد

---

## ۸. محدودیت‌های مدل و فرضیات غیرواقعی

| # | محدودیت | نوع | شدت | پیامد |
|---|---------|-----|------|--------|
| M-01 | داده EPW استفاده نشده | فیزیکی | 🔴 بحرانی | خروجی غیرواقعی برای کاشان |
| M-02 | توان fixed ۱۶۰۰W vs ۲۲۳۷W تخمین | عددی | 🔴 بحرانی | خطای ۲۸٪ در Projection |
| M-03 | اینورتر ظرفیت کمتر از fixed | فیزیکی | 🔴 بحرانی | مدل نامنطقی |
| M-04 | بدون رطوبت/بار نهان | فیزیکی | 🟠 بالا | در کاشان رطوبت بالا، خطای 냉방 burden |
| M-05 | بدون نفوذ هوا جداگانه | فیزیکی | 🟠 بالا | بار داخل underestimated |
| M-06 | بدون محافظت کمپرسور (min on/off) | ایمنی | 🔴 بحرانی | خطر سیکل کوتاه در實際 |
| M-07 | کنترلر Stateless | معماری | 🔴 بحرانی | عدم مدیریت حالت و خطا |
| M-08 | بدون لایه سخت‌افزاری | معماری | 🔴 بحرانی | عدم امکان اتصال ESP32/سنسور |
| M-09 | خروجی بدون data_source | داده | 🟠 بالا | در ش mellem شبیه‌سازی/حقیقی |
| M-10 | UA و ظرفیت حرارتی فرضی | فیزیکی | 🟠 بالا | نیاز به کالیبراسیون با real room |

---

## ۹. وابستگی‌ها و محیط اجرا

| بسته | نسخه | وضعیت | نکات |
|------|-------|-------|------|
| Python | 3.13.8 | ✅ نصب شده | در .venv |
| NumPy | 2.5.5 | ✅ نصب شده | با پروژه سازگار |
| Matplotlib | 3.11.2 | ✅ نصب شده | با پروژه سازگار |
| Pandas | ❌ نبود | ⚠️ نیاز به نصب | برای مدیریت داده‌های EPW |
| SciPy | ❌ نبود | ⚠️ نیاز به نصب | برای محاسبات حرارتی پیشرفته |
| Pytest | ❌ نبود | ⚠️ نیاز به نصب | برای تست جامع‌تر |
| Streamlit | ❌ نبود | ⚠️ نیاز به نصب | برای داشبورد |
| PySerial | ❌ نبود | ⚠️ نیاز به نصب | برای ارتباط ESP32 |
| Pydantic | ❌ نبود | ⚠️ نیاز به نصب | برای اعتبارسنجی پیکربندی |

---

## ۱۰. بررسی ایمنی و امنیت

| مورد | وضعیت | شرح |
|------|-------|-----|
| کنترل فقط از طریق IR | ✅ اصولاً | در کد فعلی (شبیه‌سازی) |
| بدون قطع برق اصلی کولر | ✅原则 | کد فعلی فقط شبیه‌سازی |
| Fail-safe State Machine | ❌ عدم وجود | برای تست_real لازم است |
| Watchdog | ❌ عدم وجود | در Firmware آینده |
| جداسازی اندازه‌گیری و کنترل | ❌ عدم وجود | در معماری آینده لाज़م است |
| محافظت‌های کارخانه حفظ شوند | ✅ principio | در کد فعلی 표정 نشده، باید mandatory شود |

---

## ۱۱. خلاصهای اشکالات شناسایی شده (Audit Findings)

| کد | اشکال | نوع | شدت | راهکار فوری |
|----|-------|-----|------|-------------|
| AF-01 | داده EPW در شبیه‌سازی استفاده نمی‌شود | داده | 🔴 بحرانی | پیاده‌سازی EPW Parser |
| AF-02 | توان fixed ۱۶۰۰W نادرست است | عددی | 🔴 بحرانی | به ۲۲۳۷W یا پ تأیید شده |
| AF-03 | اینورتر ظرفیت نامنطقی | فیزیکی | 🔴 بحرانی | بازبینی منحنی‌های اینورتر |
| AF-04 | بدون min_on/off_time | ایمنی | 🔴 بحرانی | افزودن به AC Model |
| AF-05 | کنترلر Stateless | معماری | 🔴 perilous | State Machine + Fail-safe |
| AF-06 | بدون لایه سخت‌افزار | معماری | 🔴 perilous | Abstraction Layer |
| AF-07 | خروجی بدون data_source | داده | 🟠 بالا | اضافه شدن فیلد metadata |
| AF-08 | بدون رطوبت/بار نهان | فیزیکی | 🟠 بالا | افزودن مدل رطوبت |
| AF-09 | تست‌های یکپارچگی عدم وجود | تست | 🟠 بالا | Unit/Integration test |
| AF-10 | بدون داشبورد | رابط | 🟡 متوسط | Streamlit Dashboard |

---

## ۱۲. پیشنهاد فاز بعدی (PHASE ۱)

1. **نصب پکیج‌های ضروری:** pandas, scipy, pydantic, pytest, streamlit, pyserial, esptool در .venv
2. **ایجاد ساختار پوشه‌های R&D:** hardware/, experiments/, validation/, dashboard/, docs/, scripts/
3. **پیاده‌سازی EPW Parser:** `acsim/weather/epw_parser.py` — первая crítico path
4. **به‌روزرسانی config.json:** توان fixed به ۲۲۳۷W، اضافه شدن brine label‌ها
5. **بک‌آپ و ثبت وضعیت:** انجام شده در `backup_phase0_20261207_1345/`

---

## ۱۳. تایید ایمنی ممیزی

- [x] هیچ فایل اصلی حذف نشده است
- [x] تمام فایل‌های اصلی بک‌آپ گرفته شده‌اند
- [x] تست‌های قبل اجرا شده و ۹/۹ پاس است
- [x] هیچ تغییر مخربي ایجاد نشده است
- [x] هیچ نصب سخت‌افزاری انجام نشده است
- [x] هیچ اتصال به برق شهر انجام نشده است

---

**متQuestion:** آیا برای ادامه به فاز ۱ (نصب ابزارها و ساختار R&D) تأیید می‌دهید یا تمایل دارید ابتدا برخی از fill gaps قبلی (مانند توان fixed) را بازبینی کنید؟

*این گزارش در مسیر `docs/audit/PROJECT_AUDIT.md` ذخیره شد و هیچ فایل اصلی بازنویسی نشده است.*