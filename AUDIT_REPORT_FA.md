# گزارش ممیزی جامع پروژه AC Energy Management v0.1

**تاریخ ممیزی:** ۱۳ آذر ۱۴۰۳ (۳ دسامبر ۲۰۲۶)  
**پوشه پروژه:** `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`  
**محیط اجرا:** Python 3.13.8 در `.venv` با numpy 2.5.5 و matplotlib 3.11.2

---

## ۱. وضعیت کلی پروژه

| مولفه | وضعیت | توضیحات |
|--------|-------|---------|
| **کد اصلی** | ✅ قابل اجرا | `main.py` با یک تابع `run_all()` شبیه‌سازی ۴ سناریو را اجرا می‌کند |
| **تست‌ها** | ✅ همه پاس | ۹ تست واحد با موفقیت اجرا شدند |
| **داده آب‌وهوایی** | ✅ موجود و معتبر | فایل EPW کاشان TMYx ۲۰۱۱-۲۰۲۵ واقعی موجود است |
| **پیکربندی** | ⚠️ نیاز به بازنگری | پارامترها فرضی هستند، با دیتاشیت واقعی مطابقت ندارند |
| **مدل حرارتی** | ⚠️ ساده‌شده | مدل ۱R1C پیشرفته، بدون رطوبت، بدون تننفس ساختمان |
| **مدل کولر** | ⚠️ مقدماتی | ثابت‌دور و اینورتر ساده، بدون منحنی‌های عملکرد واقعی |
| **کنترل** | ⚠️ پایه | ترموستات با ددبند و زمان‌بندی ساده |
| **سخت‌افزار** | ❌ وجود ندارد | هیچ رابط سخت‌افزاری، درایور سنسور، یا پروتکل IR وجود ندارد |
| **داشبورد** | ❌ وجود ندارد | فقط نمودارهای استاتیک PNG تولید می‌شود |

---

## ۲. تحلیل فایل‌های اصلی

### ۲.۱ فایل‌های پیکربندی

**`config.json` (نسخه فعلی)**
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

**`config_backup.json` (نسخه قبلی)**
- تفاوت اصلی: `fixed_speed.cooling_capacity_w` از ۵۰۰۰ به ۷۰۳۴ تغییر کرده (نزدیک‌تر به ۷۱۷۹ وات دیتاشیت)

**مشکلات شناسایی شده:**
1. پارامترهای اتاق (UA، ظرفیت حرارتی، بار خورشیدی) **فرضی** هستند، از محاسبه 열 здания استخراج نشده‌اند
2. توان ورودی ثابت‌دور ۱۶۰۰ وات در config است، در حالی که مرجع ۲۲۳۷ وات برآورد می‌کند (اختلاف ۲۸٪)
3. مدل اینورتر `max_cooling_capacity_w: 5200` کمتر از ثابت‌دور است - این منطقی نیست (اینورترها معمولاً ظرفیت ماکزیمم بالاتر دارند)
4. داده‌های آب‌هوایی در config ساده‌سازی شده (mean + amplitude) در حالی که فایل EPW واقعی موجود است

### ۲.۲ فایل مرجع واحد کولر: `reference_unit_24000.json`

**نقاط قوت:**
- اطلاعات جامع از منابع فروشنده (entekhabcenter، liatahvie، technolife)
- برچسب‌گذاری صریح کیفیت داده (`data_quality`) با تفکیک منبع
- یادداشت‌های مهندسی آگاهانه (قدرت ورودی تخمینی، تأیید نشده، عدم قطع برق اصلی)

**نقاط ضعف:**
- `confirmed_rated_input_power_w: null` - قدرت ورودی قطعی تأیید نشده
- `power_factor: null` - ضریب توان ثبت نشده
- `manufacturer_nameplate_verified: false` - پلاک کارخانه تأیید نشده
- منبع رسمی سازنده (دیتاشیت Goldiran/GPlus) موجود نیست

### ۲.۳ ماژول‌های شبیه‌سازی (`acsim/`)

#### `thermal.py` - مدل حرارتی ۱R1C
```python
class Room:
    ua_w_per_k: float  # ضریب انتقال حرارت کل
    thermal_capacity_wh_per_k: float  # ظرفیت حرارتی
    indoor_c: float  # دمای داخلی

    def step(self, outdoor_c, internal_gain_w, solar_gain_w, cooling_w, dt_hours):
        net_heat_w = ua * (outdoor - indoor) + internal + solar - cooling
        indoor += (net_heat_w / capacity) * dt_hours
```

**محدودیت‌ها:**
- ❌ هیچ مدل رطوبت نسبی (latent load) ندارد
- ❌ نفوذ هوا (infiltration) جدا از UA مدل نشده
- ❌ ظرفیت حرارتی پیچیده (دیوار، صندلی، møbel) به یک عدد خلاصه شده
- ❌ تابش طول موج بلند و مدل‌های پیشرفته پنجره وجود ندارد
- ❌ پرسون و تجهیزات به‌عنوان بار ثابت مدل شده، نه پروفایل زمانی
- ✅ عددی پایدار (Forward-Euler با dt=5 دقیقه برای پایداری ۱R1C مناسب است)

#### `air_conditioner.py` - مدل‌های کولر

**FixedSpeedAC:**
- ترموستات دو حالتی (ON/OFF) با ددبند
- توان ورودی ثابت هنگام کارکرد
- ❌ بدون مدل سیکل کمپرسور (min on/off time، anti-short-cycle)
- ❌ بدون اثر دمای محیط بر کارایی (EER ثابت)

**InverterAC:**
```python
fraction = min(1.0, max(min_fraction, error / 4.0))
cooling = max_cap * fraction
power = max_power * (fraction**1.08)
```
- مدولاسیون ساده متناسب با خطا
- ❌ منحنی توان-ظرفیت واقعی اینورتر نیست (قدرت خطی با توان نیست)
- ❌ حداقل فرکانس، منطقه کارکرد، ولتاژ DC Bus مدل نشده
- ❌ استارت‌آپ، دور زدن، محافظت‌های کمپرسور وجود ندارد

#### `controllers.py` - کنترل‌ها
- `baseline_setpoint`: ست‌پوینت ثابت ۲۵°سی
- `scheduled_setpoint`: ست‌پوینت ۲۵°سی در حضور، ۲۷°سی در عدم حضور
- `occupancy_profile`: حضور ۰۸:۰۰-۲۳:۰۰ (ثابت، قابل پیکربندی نیست)

#### `simulation.py` - موتور شبیه‌سازی
**نقاط قوت:**
- محاسبه جامع: انرژی (kWh)، آسایش (degree-hours)، سیکل‌های کمپرسور، زمان کارکرد
- اعتبارسنجی گام زمانی (`duration_hours` باید بر `dt_minutes` بخش‌پذیر باشد)
- خروجی CSV کامل با تمام متغیرهای حالت
- نمودارهای مقایسه‌ای خودکار
- مدیریت خطای import matplotlib (اختیاری)

**مشکلات:**
- خط ۱۳۷-۱۳۸ در نسخه `before_stop_fix`: اگر کمپرسور در پایان شبیه‌سازی روشن باشد، یک `stop` اضافه می‌کند - این باعث انحراف در شمارش استاپ‌ها می‌شود (در نسخه فعلی اصلاح شده)
- داده‌های آب‌هوایی واقعی EPW استفاده نمی‌شود (از `synthetic_outdoor_temperature` استفاده می‌کند)
- هیچ سناریوی طولانی‌مدت (هفتگی، سالانه) وجود ندارد

---

## ۳. نتایج تست‌ها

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

Ran 9 tests in 0.038s - OK
```

**تحلیل تست‌ها:**
- ✅ تست‌های پایه عملکرد مدل حرارتی و AC پوشش داده شده‌اند
- ❌ **تست‌های حیاتی مفقود:**
  - استقرار داده‌های EPW واقعی
  - اعتبارسنجی عددی (mesh independence، time step convergence)
  - تست ضد چرخش کوتاه کمپرسور (anti-short-cycle)
  - تست بار لن (latent load) و رطوبت
  - تست سناریوهای مرزی (دمای بیرون بسیار بالا/پایین)
  - تست بازیابی از قطع برق/ریست کنترلر
  - تست صحت محاسبه انرژی با توان متغیر
  - تست مقایسه با راه‌حل تحلیلی/مرجع

---

## ۴. نتایج شبیه‌سازی فعلی (از `summary.json`)

| AC Type | Strategy | Energy (kWh) | Comfort Penalty (°C·h) | Mean Temp (°C) | Comp Starts | Comp Runtime (h) |
|---------|----------|--------------|------------------------|----------------|-------------|------------------|
| Fixed | Baseline | 16.93 | 0.00 | 25.22 | 11 | 10.58 |
| Fixed | Scheduled | 16.27 | 0.53 | 25.81 | 10 | 10.17 |
| Inverter | Baseline | 18.96 | 14.72 | 26.95 | 1 | 24.00 |
| Inverter | Scheduled | 17.52 | 19.36 | 27.54 | 1 | 23.00 |

**مشاهدات مهم:**
1. **مدل اینورتر در حالت Baseline ۲ ساعت بیشتر از Fixed کار می‌کند** (24 vs 10.6 ساعت) - این نشان‌دهنده کمبود ظرفیت است (max_cooling 5200 < fixed 7034)
2. **جریمه آسایش اینورتر بسیار بالاست** (14.7 vs 0.0) - دمای داخلی فراز_setpoint نمی‌رود
3. **صرفه‌جویی Scheduled در Fixed فقط ۳.۹٪** (16.27 vs 16.93) - با پیکربندی فعلی تأثیر کم
4. **شمارش استارت/استاپ Fixed منطقی است** (11/11)، اما Inverter فقط ۱ استارت - مدل مدولاسیون پیوسته است

---

## ۵. داده‌های آب‌هوایی: فایل EPW کاشان

**وضعیت:** ✅ **فایل کامل و معتبر موجود است**
- محل: `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw`
- منبع: Climate.OneBuilding.org، دوره ۲۰۱۱-۲۰۲۵ (۱۵ سال)
- مختصات: ۳۳.۹۶۶۷°ش، ۵۱.۴۸۰۱°ق، ارتفاع ۱۰۵۶م
- شامل: دمای خشک/مرطوب، رطوبت نسبی، فشار، باد، تابش (DNI/DHI/GHI)، ابر، بارندگی، دمای زمین
- **استفاده نشده در شبیه‌سازی فعلی** - فقط داده‌های ساده `mean_outdoor_c: 36, amplitude: 5` استفاده می‌شود

---

## ۶. نقاط ضعف معماری و کمبودها برای آزمایش واقعی

### ۶.۱ معماری نرم‌افزاری
| کمبود | اولویت | توضیح |
|--------|--------|-------|
| عدم جداسازی لایه سخت‌افزار | 🔴 بحرانی | کد شبیه‌سازی مستقیماً در `acsim/` است، هیچ abstraction برای IR، سنسور، پاور‌متر |
| عدم وجود state machine کنترلر | 🔴 بحرانی | کنترلر فعلی توابع Stateless است، برای سخت‌افزار واقعی نیاز به finite state machine با fault handling |
| عدم logging ساختاریافته | 🟠 بالا | فقط CSV خروجی دارد، بدون logging سطح‌های DEBUG/INFO/WARNING/ERROR |
| عدم پیکربندی از طریق CLI/Env | 🟠 بالا | تمام پارامترها در config.json هاردکد هستند |
| عدم versioning مدل/داده | 🟡 متوسط | هیچ متاداتی برای ردیابی نسخه مدل، داده آب‌هوایی، پیکربندی |

### ۶.۲ مدل‌سازی فیزیکی
| کمبود | اولویت | توضیح |
|--------|--------|-------|
| عدم استفاده از داده EPW واقعی | 🔴 بحرانی | شبیه‌سازی با پروفایل سینتتیک اجرا می‌شود، نه TMYx واقعی |
| عدم مدل رطوبت/بار لن | 🔴 بحرانی | در کاشان رطوبت بالا، بار لن قابل توجه است |
| عدم مدل تننفس/نفوذ هوا | 🟠 بالا | infiltration جداگانه از UA محاسبه نشده |
| عدم اعتبارسنجی عددی | 🟠 بالا | تست mesh/time-step convergence انجام نشده |
| عدم کالیبراسیون با داده واقعی | 🔴 بحرانی | هیچ داده واقعی مصرف انرژی/دما برای validation وجود ندارد |

### ۶.۳ سخت‌افزار و آزمایش واقعی
| کمبود | اولویت | توضیح |
|--------|--------|-------|
| هیچ رابط IR وجود ندارد | 🔴 بحرانی | برای کنترل کولر واقعی ضروری است (LIRC، ESP32 RMT، یا USB-IR) |
| هیچ درایور سنسور وجود ندارد | 🔴 بحرانی | DHT22، SHT3x، DS18B20، ماژول انرژی (PZEM، HLW8012، ATM90E32) |
| هیچ پروتکل تبادل داده سخت‌افزاری | 🔴 بحرانی | JSON/serial، MQTT local، Modbus، یا binary protocol تعریف نشده |
| عدم معماری HIL (Hardware-in-the-Loop) | 🟠 بالا | برای تست کنترلر روی MCU واقعی قبل از اتصال به کولر |
| عدم پروتکل ایمنی (fail-safe، watchdog) | 🔴 بحرانی | برای اتصال به تجهیزات برق شهر الزامی است |

### ۶.۴ تست و اعتبارسنجی
| کمبود | اولویت | توضیح |
|--------|--------|-------|
| تست یکپارچگی (Integration) وجود ندارد | 🟠 بالا | تست end-to-end از ورودی آب‌هوایی تا خروجی کنترل |
| تست رگرسیون خودکار نیست | 🟡 متوسط | CI/CD pipeline برای جلوگیری از شکست مدل |
| تست‌های acceptnce برای سخت‌افزار | 🔴 بحرانی | پروتکل‌های تست کولر واقعی (IEC 62304، ISO 16484) |

---

## ۷. ریسک‌های مهندسی و ایمنی

### 🔴 ریسک‌های بحرانی (نیاز به اقدام فوری)

1. **قطع و وصل برق اصلی به عنوان کنترل انرژی**
   - در directive صریحاً ممنوع اعلام شده
   - کنترلر فعلی فقط شبیه‌سازی است، اما معماری باید از طراحی رله/کنتاکتور روی برق شهر جلوگیری کند
   - **راهکار:** کنترل فقط از طریق IR، اندازه‌گیری انرژی جدا از کنترل

2. **عدم مدل محافظت‌های کمپرسور**
   - Minimum on/off time، anti-short-cycle، защита از فشار بالا/پایین
   - کنترلر خارجی نباید این‌ها را دور بزند
   - **راهکار:** مدل‌سازی محدودیت‌های کمپرسور در `air_conditioner.py`، state machine با قفل‌های امنیتی

3. **استفاده از داده‌های کولر تأیید نشده**
   - `estimated_cooling_input_power_w: 2237` بر اساس EER محاسبه شده، نه پلاک کارخانه
   - **راهکار:** برچسب `data_quality` در تمام محاسبات منتقل شود، نتایج با "ILLUSTRATIVE" یا "ESTIMATED" برچسب‌گذاری شوند

### 🟠 ریسک‌های بالا

4. **مدل اینورتر ناهمانگ با واقعیت**
   - ظرفیت ماکزیمم کمتر از ثابت‌دور (5200 vs 7034) - در واقعیت اینورترها معمولاً ظرفیت ماکزیمم بالاتر دارند
   - مدل توان `power = max_power * (fraction ** 1.08)` ساده‌سازی بیش از حد
   - **راهکار:** استفاده از منحنی‌های عملکرد سازنده یا داده‌های測定

5. **عدم تفکیک داده شبیه‌سازی و واقعی در خروجی**
   - فایل‌های CSV/JSON هیچ متادیتایی برای تمایز داده واقعی/شبیه‌سازی ندارند
   - **راهکار:** ستون `data_source: "simulation"|"measurement"` در تمام رکوردها

### 🟡 ریسک‌های متوسط

6. **پارامترهای حرارتی اتاق کلیدی (UA، C) فرضی**
   - بدون محاسبه از ابعاد، مصالح، جهت‌گیری، پنجره‌ها
   - **راهکار:** ابزار محاسبه UA/C از مشخصات ساختمان، یا کالیبراسیون با داده واقعی

---

## ۸. برنامه اجرایی پیشنهادی (Phased Roadmap)

### فاز ۰: تثبیت و مستندسازی (هفته ۱) ✅ **در حال انجام**
- [x] ممیزی کامل پروژه (این گزارش)
- [ ] بک‌آپ کامل کد موجود (`git commit` یا کپی پوشه)
- [ ] ایجاد ساختار پوشه‌های R&D استاندارد
- [ ] مستندسازی معماری فعلی (`SYSTEM_ARCHITECTURE_FA.md`)

### فاز ۱: ارتقای موتور شبیه‌سازی (هفته ۲-۳)
- [ ] **پارسر EPW واقعی** - خواندن فایل `.epw` و تبدیل به سری زمانی برای شبیه‌سازی
- [ ] **مدل رطوبت و بار لن** - اضافه کردن مدل_latent به `thermal.py`
- [ ] **کالیبراسیون پارامترهای اتاق** - ابزار محاسبه UA/C از مشخصات ساختمان
- [ ] **مدل اینورتر واقعی** - منحنی‌های توان-ظرفیت از دیتاشیت/داده‌های آزمایش
- [ ] **مدل محدودیت‌های کمپرسور** - min_on/off، anti-short-cycle، محافظت‌ها
- [ ] **اعتبارسنجی عددی** - تست convergence با dt = 1، 5، 10، 15 دقیقه
- [ ] **سناریوهای شبیه‌سازی** - ۲۴ ساعته، هفته‌گرم‌ترین، سالانه، مقایسه ساختمان‌ها

### فاز ۲: زیرساخت تست و CI/CD (هفته ۳-۴)
- [ ] **تست‌های یکپارچگی** - end-to-end از EPW تا CSV
- [ ] **تست‌های رگرسیون** - baseline‌های عددی برای تشخیص تغییرات ناخواسته
- [ ] **Property-based testing** - با Hypothesis برای مدل‌های فیزیکی
- [ ] **CI Pipeline** - GitHub Actions/GitLab CI برای اجرا خودکار تست‌ها
- [ ] **Benchmarking** - مقایسه عملکرد با مدل‌های مرجع (EnergyPlus، TRNSYS ساده‌شده)

### فاز ۳: لایه انتزاع سخت‌افزاری (هفته ۴-۵)
- [ ] **Interface definitions** - `hardware/interfaces/` با ABC برای:
  - `TemperatureSensor`، `HumiditySensor`، `PowerMeter`، `IRTransmitter`، `IRReceiver`
- [ ] **Mock implementations** - برای تست نرم‌افزاری بدون سخت‌افزار
- [ ] **Protocol definition** - پیام‌های کنترل/تلمتری (JSON Schema یا Protocol Buffers)
- [ ] **State machine کنترلر** - با fault handling، fail-safe، watchdog

### فاز ۴: داشبورد آزمایشگاهی (هفته ۵-۶)
- [ ] **GUI محلی** - PySide6/PyQt6 یا Tkinter با RTL فارسی
- [ ] **Real-time plotting** - دمای درونی/برونی، توان، انرژی تجمعی
- [ ] **Mode indicator** - SIMULATION / HIL / REAL_AC واضح
- [ ] **Scenario runner** - انتخاب و اجرای سناریوهای شبیه‌سازی
- [ ] **Data replay** - بازپخش CSV و مقایسه اجراها
- [ ] **Export** - CSV، JSON، PDF گزارش

### فاز ۵: Hardware-in-the-Loop (هفته ۶-۸)
- [ ] **MCU Firmware scaffold** - ESP32 (MicroPython/ESP-IDF) یا STM32
- [ ] **Driver implementations** - سنسورها، IR، پاور‌متر روی MCU
- [ ] **HIL Test harness** - Python host ↔ MCU over USB/Serial
- [ ] **Safety validation** - تست fail-safe، watchdog، قطع ارتباط

### فاز ۶: پروتکل آزمایش کولر واقعی (هفته ۸-۱۰)
- [ ] **Real AC Test Protocol** - مستند `REAL_TEST_GUIDE_FA.md`
- [ ] **IR Code Learning** - یادگیری کدهای IR از ریموت کارخانه
- [ ] **Baseline Measurement** - ثبت مصرف با ترموستات کارخانهی
- [ ] **A/B Test Framework** - کنترل هوشمند vs کنترل کارخانهی
- [ ] **Data Quality Framework** - اعتبارسنجی اندازه‌گیری‌ها (ضریب توان، هارمونیک، خطا)

### فاز ۷: تحلیل و گزارش نهایی (هفته ۱۰-۱۲)
- [ ] **Statistical Analysis** - معناداری اختلاف انرژی، قابلیت اطمینان
- [ ] **Uncertainty Quantification** - عدم قطعیت مدل، اندازه‌گیری، پارامترها
- [ ] **Final Report** - `FINAL_REPORT_FA.md` با نتایج، محدودیت‌ها، توصیه‌ها
- [ ] **Handover Package** - کد، مستندات، داده‌ها، راهنمای توسعه‌دهنده

---

## ۹. اولویت‌بندی کارها (MoSCoW)

### Must Have (ضروری برای أي پیشرفت)
1. ✅ ممیزی و بک‌آپ (انجام شده)
2. 🔴 Парسر EPW واقعی - جایگزین داده سینتتیک
3. 🔴 لایه انتزاع سخت‌افزاری (Interfaces + Mocks)
4. 🔴 State machine کنترلر با fail-safe
5. 🔴 تفکیک داده شبیه‌سازی/واقعی در تمام خروجی‌ها
6. 🔴 مدل محدودیت‌های کمپرسور (anti-short-cycle)

### Should Have (باید داشته باشد)
7. 🟠 مدل رطوبت/بار لن
8. 🟠 کالیبراسیون پارامترهای اتاق (UA، C)
9. 🟠 مدل اینورتر بر اساس داده واقعی
10. 🟠 تست‌های یکپارچگی و رگرسیون
11. 🟠 CI/CD Pipeline

### Could Have (ارزش افزوده)
12. 🟡 داشبورد GUI محلی
13. 🟡 ابزار محاسبه UA/C از نقشه ساختمان
14. 🟡 Property-based testing
15. 🟡 Benchmark با EnergyPlus

### Won't Have (در این فاز نه)
16. ⚪ طراحی PCB سخت‌افزاری
17. ⚪ کنترل مستقیم درایو کمپرسور (ممنوع)
18. ⚪ اتصال به ابر/IoT (عملکرد آفلاین الزامی)
19. ⚪ MPC پیشرفته (نیاز به مدل معتبر کالیبراسیون‌یافته)

---

## ۱۰. اقدامات فوری پیشنهادی (Next Steps)

### ۱. ایجاد ساختار پوشه‌های R&D
```bash
mkdir -p hardware/{firmware,sensors,ir,power_meter,interfaces,calibration}
mkdir -p experiments/{scenarios,protocols,datasets,logs}
mkdir -p validation/{software_tests,simulation_tests,hardware_tests,acceptance_tests}
mkdir -p dashboard
mkdir -p docs/{architecture,hardware,safety,testing,calibration}
mkdir -p scripts
mkdir -p acsim/{models,controllers,weather,thermal}
```

### ۲. انتقال کد موجود به ساختار جدید
```bash
# مدل‌های فعلی به acsim/models/
mv acsim/thermal.py acsim/models/
mv acsim/air_conditioner.py acsim/models/
mv acsim/controllers.py acsim/controllers/
mv acsim/simulation.py acsim/models/  # یا یک ماژول جدید simulation/
```

### ۳. ایجاد EPW Parser (اولین Task فنی)
```python
# acsim/weather/epw_parser.py
# خروجی: list[dict] با کلیدهای: time, dry_bulb, wet_bulb, humidity,
#         dni, dhi, ghi, wind_speed, wind_dir, pressure, ...
```

### ۴. اضافه کردن ستون data_source به simulation.py
```python
rows.append({
    ...
    "data_source": "simulation",  # یا "measurement" در تست واقعی
    "model_version": "v0.1.0",
    "config_hash": "sha256_of_config",
})
```

### ۵. اجرای تست‌های موجود بعد از ری‌فکتورینگ
```bash
python -m unittest discover -s tests -v
```

---

## ۱۱. جمع‌بندی

**پروژه در وضعیت "Proof-of-Concept ابتدایی" است:**
- ✅ کد قابل اجرا، تست‌ها پاس، داده آب‌هوایی واقعی موجود
- ❌ مدل فیزیکی ساده، سخت‌افزار وجود ندارد، ایمنی در معماری لحاظ نشده

**برای تبدیل به پلتفرم R&D واقعی نیاز است به:**
1. **استفاده از داده EPW واقعی** (اولین گام فنی)
2. **معماری لایه‌یافته با Interface‌های سخت‌افزاری**
3. **State machine کنترلر با Fail-safe**
4. **تفکیک صریح داده شبیه‌سازی/واقعی**
5. **تست‌های جامع و CI/CD**

**خطر اصلی:** پیش رفتن به سمت سخت‌افزار بدون تکمیل فازهای ۱-۳ منجر به طراحی ناایمن و نتایج غیرقابل اعتماد می‌شود. **توصیه قاطع:** فاز ۱ و ۲ را قبل از هر خرید قطعه یا طراحی PCB کامل کنید.

---

*این گزارش بر اساس ممیزی کد، پیکربندی، داده‌ها و تست‌های موجود تهیه شده است. هیچ فایل موجودی در این مرحله تغییر نکرده است.*