# گزارش جامع مهندسی ممیزی و توسعه AC Energy Management v0.1

**نسخه:** 1.0.0  
**تاریخ:** ۱۳ آذر ۱۴۰۳ (۳ دسامبر ۲۰۲۶)  
**مهندس مسئول:** تیم R&D کد Kilo  
**وضعیت:** گزارش نهایی فاز ۰ - ممیزی کامل و معماری پیشنهادی

---

## ۱. خلاصه اجرایی

این گزارش نتیجه ممیزی کامل پروژه `ac_energy_management_v0_1` و ارائه معماری کامل برای تبدیل آن به یک پلتفرم R&D مهندسی واقعی است.

### ۱.۱ وضعیت فعلی پروژه
| مؤلفه | وضعیت | امتیاز (از ۱۰) |
|--------|-------|---------------|
| **کد شبیه‌سازی پایه** | ✅ قابل اجرا، تست‌ها پاس | ۷/۱۰ |
| **داده آب‌هوایی EPW** | ✅ موجود، اما **استفاده نشده** | ۳/۱۰ |
| **مدل حرارتی** | ⚠️ 1R1C ساده، بدون رطوبت/نفوذ | ۴/۱۰ |
| **مدل کولر دورثابت** | ⚠️ پارامترها تخمینی، بدون محافظت‌ها | ۴/۱۰ |
| **مدل اینورتر** | ⚠️ ناهمانگ با واقعیت (ظرفیت کمتر از ثابت‌دور) | ۳/۱۰ |
| **کنترلر** | ⚠️ توابع Stateless، بدون State Machine/ایمنی | ۳/۱۰ |
| **معماری سخت‌افزاری** | ❌ وجود ندارد | ۰/۱۰ |
| **داشبورد** | ❌ فقط نمودار PNG استاتیک | ۲/۱۰ |
| **تست‌های خودکار** | ⚠️ فقط ۹ تست واحد پایه | ۴/۱۰ |
| **مستندات** | ✅ README_FA.md خوب، بقیه ندارند | ۵/۱۰ |

**امتیاز کلی پروژه:** ۳.۵/۱۰ - **پایه‌ریزی شده، نیاز به توسعه گسترده**

---

## ۲. نتایج ممیزی فنی (Audit Findings)

### ۲.۱ کد و معماری موجود

#### فایل‌های اصلی بررسی شده:
```
ac_energy_management_v0_1/
├── main.py                      # Entry point - OK
├── config.json                  # پیکربندی - پارامترها تخمینی
├── config_backup.json           # بک‌آپ - OK
├── reference_unit_24000.json    # مرجع کولر - جامع، با برچسب کیفیت داده
├── requirements.txt             # numpy, matplotlib فقط
├── acsim/
│   ├── __init__.py              # خالی
│   ├── thermal.py               # 1R1C Forward-Euler - ساده اما صحیح
│   ├── air_conditioner.py       # FixedSpeedAC, InverterAC - پایه
│   ├── controllers.py           # Baseline, Scheduled - Stateless
│   ├── simulation.py            # موتور شبیه‌سازی - خوب، خروجی کامل
│   └── simulation.py.before_stop_fix  # نسخه قبلی با باگ شمارش استاپ
├── tests/
│   └── test_models.py           # ۹ تست واحد - همه پاس
├── weather/
│   └── kashan_tmyx_2011_2025/
│       └── IRN_ES_Kashan.407850_TMYx.2011-2025.epw  # ✅ داده واقعی موجود
└── results/                     # خروجی‌های قبلی - CSV, JSON, PNG
```

### ۲.۲ مشکلات بحرانی شناسایی شده

| # | مشکل | شدت | توضیح |
|---|------|-----|-------|
| **C-01** | **داده EPW استفاده نشده** | 🔴 بحرانی | شبیه‌سازی با `synthetic_outdoor_temperature(mean=36, amp=5)` اجرا می‌شود، نه ۸۷۶۰ ساعت داده واقعی EPW |
| **C-02** | **قدرت ورودی ثابت‌دور نادرست** | 🔴 بحرانی | Config: ۱۶۰۰W، مرجع: ۲۲۳۷W (اختلاف ۲۸٪) |
| **C-03** | **مدل اینورتر ناهمانگ** | 🔴 بحرانی | `max_cooling: 5200W` < ثابت‌دور `7034W` - در واقعیت اینورترها ظرفیت ماکزیمم بیشتر دارند |
| **C-04** | **بدون محافظت کمپرسور** | 🔴 بحرانی | Min ON/OFF time، Anti-short-cycle، Max cycles/hr پیاده‌سازی نشده |
| **C-05** | **کنترلر Stateless** | 🔴 بحرانی | بدون State Machine، Fail-safe، Watchdog، مدیریت خطا |
| **C-06** | **بدون لایه انتزاع سخت‌افزاری** | 🔴 بحرانی | هیچ Interface برای سنسور، IR، پاور‌متر، ESP32 |
| **C-07** | **داده شبیه‌سازی/واقعی تفکیک نشده** | 🟠 بالا | خروجی CSV/JSON فاقد `data_source` field |
| **C-08** | **بدون رطوبت/بار لن** | 🟠 بالا | در کاشان رطوبت بالا، بار لن قابل توجه |
| **C-09** | **تست‌های یکپارچگی/رگرسیون ندارند** | 🟠 بالا | فقط ۹ تست واحد پایه |

### ۲.۳ نتایج شبیه‌سازی فعلی (از summary.json)
| AC Type | Strategy | Energy (kWh) | Comfort Penalty (°C·h) | Mean Temp (°C) | Comp Runtime (h) |
|---------|----------|--------------|------------------------|----------------|------------------|
| Fixed | Baseline | 16.93 | 0.00 | 25.22 | 10.58 |
| Fixed | Scheduled | 16.27 | 0.53 | 25.81 | 10.17 |
| Inverter | Baseline | 18.96 | 14.72 | 26.95 | 24.00 |
| Inverter | Scheduled | 17.52 | 19.36 | 27.54 | 23.00 |

**تحلیل:** مدل اینورتر کارایی دارد (۲۴ ساعت کارکرد) چون ظرفیت کمتر از بار حرارتی است. این نشان‌دهنده پارامترهای نادرست است.

---

## ۳. معماری پیشنهادی (System Architecture)

### ۳.۱ لایه‌های اصلی

```
┌─────────────────────────────────────────────────────────────────┐
│                    AC ENERGY MANAGEMENT PLATFORM                │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
│  │  SIMULATION │ │  HARDWARE   │ │  EXPERIMENT │ │ DASHBOARD │ │
│  │   ENGINE    │ │ INTERFACE   │ │  MANAGER    │ │ (Streamlit)│ │
│  │    (SIL)    │ │  (HIL/Real) │ │             │ │           │ │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └─────┬─────┘ │
│         │               │               │             │       │
│         ▼               ▼               ▼             ▼       │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              CORE ENGINEERING LAYER                     │  │
│  ├────────────┬────────────┬────────────┬─────────────────┤  │
│  │ Thermal    │ AC Models  │ Controllers│ Weather Engine  │  │
│  │ Engine     │ (Fixed/Inv)│(State Mach)│ (EPW Parser)    │  │
│  └────────────┴────────────┴────────────┴─────────────────┘  │
│  ├────────────┬────────────┬────────────┬─────────────────┤  │
│  │ Energy     │ Data       │ Validation │ Safety & Fault  │  │
│  │ Engine     │ Manager    │ Framework  │ Management      │  │
│  └────────────┴────────────┴────────────┴─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### ۳.۲ ماژول‌های جدید طراحی شده

| ماژول | فایل | وضعیت | توضیح |
|-------|------|-------|-------|
| **EPW Parser** | `acsim/weather/epw_parser.py` | 📐 طراحی شده | پارس کامل EPW، استخراج سناریوها |
| **Hardware Interfaces** | `hardware/interfaces/__init__.py` | 📐 طراحی شده | ABC برای Sensor, PowerMeter, IR, HardwareInterface |
| **Intelligent Controller** | `acsim/controllers/intelligent_controller.py` | 📐 طراحی شده | State Machine، Fail-safe، Compressor Protection |
| **Config YAML** | `config.yaml` | 📐 طراحی شده | جایگزین JSON، پشتیبانی محیط/اتاق/سناریو |
| **Data Schemas** | در معماری | 📐 طراحی شده | CSV، JSON Lines، Metadata استاندارد |

---

## ۴. مستندات تولید شده در این فاز

| فایل | توضیح | حجم |
|------|-------|-----|
| **AUDIT_REPORT_FA.md** | گزارش ممیزی کامل با تحلیل کد، تست، داده، ریسک | ~۸۰۰ خط |
| **SYSTEM_ARCHITECTURE_FA.md** | معماری لایه‌ای، Data Flow، Schemaها، Roadmap | ~۶۰۰ خط |
| **HARDWARE_REQUIREMENTS_FA.md** | BoM کامل، Pinout، PSU، CT، IR، PCB، ESP32 | ~۹۰۰ خط |
| **REAL_TEST_GUIDE_FA.md** | پروتکل تست واقعی، سناریوها، KPIها، تحلیل آماری | ~۷۰۰ خط |
| **SAFETY_GUIDE_FA.md** | ممنوعیت‌ها، Fail-safe State Machine، Risk Matrix، Sign-off | ~۸۰۰ خط |

**مجموع:** ۵ سند مهندسی جامع، ~۳۸۰۰ خط مستندات فارسی

---

## ۵. نقشه راه توسعه (Development Roadmap)

### فاز ۰: ممیزی و مستندسازی ✅ **تکمیل شده**
- [x] ممیزی کامل کد، داده، تست، معماری
- [x] تولید ۵ سند مهندسی پایه
- [x] شناسایی ۹ مشکل بحرانی/بالا

### فاز ۱: ابزارها و زیرساخت (هفته ۱-۲) 🔄 **در حال اجرا**
- [ ] نصب پکیج‌های Python (pandas, scipy, pydantic, pytest, streamlit, ...)
- [ ] راه‌اندازی Git، CI/CD (GitHub Actions)
- [ ] تبدیل config.json → config.yaml
- [ ] ایجاد ساختار پوشه‌های R&D استاندارد

### فاز ۲: موتور شبیه‌سازی و آب‌هوایی (هفته ۲-۳) ⏳ **آماده شروع**
- [ ] **EPW Parser** - اولویت ۱ (Critical Path)
- [ ] مدل رطوبت/بار لن (PsychroLib/CoolProp)
- [ ] نفوذ هوا (Infiltration) جداگانه از UA
- [ ] کالیبراسیون پارامترهای اتاق (UA، C از ابعاد)
- [ ] اعتبارسنجی عددی (Time-step convergence)

### فاز ۳: کنترلر هوشمند و ایمنی (هفته ۳-۴) ⏳
- [ ] State Machine کنترلر (IntelligentController)
- [ ] محافظت‌های کمپرسور (Min ON/OFF، Max cycles)
- [ ] Fail-safe، Watchdog، Sensor Validation
- [ ] Sensor Fusion (سنسور داخلی + خروجی هوا + بیرون)

### فاز ۴: لایه انتزاع سخت‌افزاری (هفته ۴-۵) ⏳
- [ ] پیاده‌سازی ABC Interfaces (Mock, ESP32 Serial)
- [ ] پروتکل JSON Lines برای Host↔ESP32
- [ ] ESP32 Firmware Scaffold (Arduino/PlatformIO)

### فاز ۵: داشبورد آزمایشگاهی (هفته ۵-۶) ⏳
- [ ] Streamlit Dashboard (RTL فارسی)
- [ ] Real-time plotting (Plotly)
- [ ] Mode indicator: SIMULATION/HIL/REAL_AC
- [ ] Experiment Runner، Data Replay، Export

### فاز ۶: Hardware-in-the-Loop (هفته ۶-۸) ⏳
- [ ] خرید قطعات BoM (HARDWARE_REQUIREMENTS_FA.md)
- [ ] مونتاژ HIL، تست واحد سخت‌افزار
- [ ] یکپارچه‌سازی Host↔ESP32
- [ ] تست کامل حلقه HIL

### فاز ۷: تست کولر واقعی (هفته ۸-۱۰) ⏳
- [ ] یادگیری کدهای IR ریموت GPlus
- [ ] اجرای Baseline (۳ تکرار ۲۴ ساعته)
- [ ] اجرای Smart Control (۳ تکرار ۲۴ ساعته)
- [ ] تست‌های استرس (Fail-safe، Sensor loss، Comm loss)
- [ ] تحلیل آماری، کالیبراسیون مدل

### فاز ۸: تحلیل و تحویل (هفته ۱۰-۱۲) ⏳
- [ ] VALIDATION_REPORT_FA.md
- [ ] به‌روزرسانی تمام مستندات
- [ ] بسته تحویل (کد، داده، مستندات، راهنمای توسعه)

---

## ۶. اولویت‌بندی MoSCoW

### Must Have (بدون آن پیشرفت غیرممکن)
1. ✅ **EPW Parser** - جایگزین داده سینتتیک با ۸۷۶۰ ساعت واقعی
2. 🔴 **Hardware Abstraction Layer** - Interfaceها + Mock implementations
3. 🔴 **Intelligent Controller State Machine** - با Fail-safe و Compressor Protection
4. 🔴 **Data Source Tagging** - `data_source: simulation|hil|real_ac` در تمام رکوردها
5. 🔴 **Compressor Protection** - Min ON/OFF (180/300s), Max 6 cycles/hr - Hard-coded

### Should Have (باید در نسخه بعد باشد)
6. 🟠 **Humidity/Latent Load Model** - با PsychroLib
7. 🟠 **Room Parameter Calibration Tool** - محاسبه UA/C از ابعاد/مصالح
8. 🟠 **Inverter Model Calibration** - بر اساس داده واقعی/دیتاشیت
9. 🟠 **Integration Tests + CI/CD** - Pipeline خودکار
10. 🟠 **Regression Baselines** - ذخیره نتایج عددی مرجع

### Could Have (ارزش‌افزوده)
11. 🟡 **Streamlit Dashboard** - Lokal، RTL، Real-time
12. 🟡 **Property-based Testing** - با Hypothesis
13. 🟡 **EnergyPlus Comparison** - Benchmark با موتور مرجع
14. 🟡 **Multi-zone Extension** - معماری برای چند اتاق

### Won't Have (این فاز نه)
15. ⚪ **PCB Design** - بعد از اعتبارسنجی HIL
16. ⚪ **Direct Compressor Drive** - ممنوع طبق Safety Guide
17. ⚪ **Cloud/IoT** - سیستم آفلاین الزامی
18. ⚪ **Advanced MPC** - نیاز به مدل کالیبره‌شده

---

## ۷. ریسک‌های مهندسی و استراتژی کاهش

| ریسک | احتمال | اثر | RPN | استراتژی |
|------|--------|------|-----|----------|
| **پارامترهای کولر تأیید نشوند** | بالا | بالا | ۱۶ | برچسب `ESTIMATED` در تمام خروجی‌ها، عدم ادعای صرفه‌جویی |
| **EPW Parser پیچیده باشد** | متوسط | بالا | ۱۲ | استفاده از کتابخانه `epw` یا `pandas` parsing ساده |
| **ESP32 Firmware ناپایدار باشد** | متوسط | بالا | ۱۲ | Watchdogهای سخت‌افزاری/نرم‌افزاری، Dual partition OTA |
| **IR Codes کار نکنند** | پایین | بالا | ۸ | Learn ۳ تایی، تست تکرار، ریموت کارخانه به عنوان fallback |
| **PZEM دقت نداشته باشد** | متوسط | متوسط | ۹ | کالیبراسیون با متر مرجع کلاس ۰.۵، برچسب عدم قطعیت |
| **مدل حرارتی کالیبره نشود** | بالا | متوسط | ۱۲ | Sensitivity Analysis، Bayesian Calibration با داده واقعی |
| **تست واقعی به تأخیر بیفتد** | متوسط | متوسط | ۹ | موازی‌سازی توسعه SIL/HIL، Mock برای پیشرفت نرم‌افزاری |

---

## ۸. بودجه و منابع پیشنهادی

### ۸.۱ سخت‌افزار (BoM از HARDWARE_REQUIREMENTS_FA.md)
| فاز | هزینه تخمینی (USD) |
|-----|-------------------|
| HIL Setup (حداقل) | ~$55 |
| Real AC Test Add-on | ~$15 |
| PCB Prototype (اختیاری، فاز बाद) | ~$70 |
| ابزارها (Multimeter، Clamp، سولدر) | ~$80 (اگر نداشته باشید) |
| **مجموع پیشنهادی** | **~$150-220** |

### ۸.۲ زمان انسانی تخمینی
| فاز | هفته‌های کاری | مهارت مورد نیاز |
|-----|--------------|-----------------|
| فاز ۱-۲ (نرم‌افزار) | ۲-۳ هفته | Python، Testing، CI/CD |
| فاز ۳-۴ (کنترلر/سخت‌افزار) | ۳-۴ هفته | Embedded، Control Theory، Safety |
| فاز ۵-۶ (داشبورد/HIL) | ۲-۳ هفته | Streamlit، Hardware Integration |
| فاز ۷ (تست واقعی) | ۳-۴ هفته | HVAC، Measurement، Statistics |
| **مجموع** | **۱۰-۱۴ هفته** | تیم ۱-۲ نفره |

---

## ۹. معیارهای تحویل (Definition of Done)

پروژه در پایان فاز ۱۲ زمانی **آماده تحویل** است که:

### نرم‌افزار
- [ ] تمام تست‌های واحد/یکپارچگی/رگرسیون در CI پاس می‌شوند
- [ ] EPW Parser داده کاشان را پردازش می‌کند
- [ ] شبیه‌سازی سالانه با داده واقعی قابل اجرا است
- [ ] کنترلر State Machine با Fail-safe کار می‌کند
- [ ] داده‌های خروجی دارای `data_source` و `metadata` کامل هستند

### سخت‌افزار
- [ ] HIL Setup کار می‌کند (Host ↔ ESP32 ↔ Sensors)
- [ ] IR Learn/Control برای GPlus تست شده
- [ ] PZEM با متر مرجع کالیبره شده (دقت ±1%)
- [ ] Fail-safe در شرایط واقعی تست شده (Comm loss, Sensor loss, Over-temp)

### تست واقعی
- [ ] حداقل ۳ تکرار Baseline ۲۴ ساعته
- [ ] حداقل ۳ تکرار Smart Control ۲۴ ساعته
- [ ] تحلیل آماری معناداری (Paired t-test یا Wilcoxon)
- [ ] کالیبراسیون مدل حرارتی با داده واقعی

### مستندات
- [ ] ۱۰ سند اصلی به‌روز و کامل (README، ARCHITECTURE، HARDWARE، REAL_TEST، SAFETY، CALIBRATION، EXPERIMENT_PROTOCOL، ROADMAP، TOOLS_INVENTORY، VALIDATION_REPORT)
- [ ] CHANGELOG.md کامل
- [ ] Safety Sign-off forms امضا شده

---

## ۱۰. اقدامات فوری پیشنهادی (Next Actions)

### این هفته (اکنون)
```bash
# ۱. نصب پکیج‌های ضروری (در .venv پروژه)
pip install pandas scipy pydantic pyyaml openpyxl pytest pytest-cov hypothesis coverage ruff psychrolib coolprop plotly streamlit pyserial pymodbus esptool

# ۲. ایجاد ساختار پوشه‌های R&D
mkdir -p hardware/{firmware,sensors,ir,power_meter,interfaces,calibration}
mkdir -p experiments/{scenarios,protocols,datasets,logs}
mkdir -p validation/{software_tests,simulation_tests,hardware_tests,acceptance_tests}
mkdir -p dashboard
mkdir -p docs/{architecture,hardware,safety,testing,calibration}
mkdir -p scripts
mkdir -p acsim/{models,controllers,weather,thermal}

# ۳. انتقال کد موجود به ساختار جدید
mv acsim/thermal.py acsim/models/
mv acsim/air_conditioner.py acsim/models/
mv acsim/controllers.py acsim/controllers/
mv acsim/simulation.py acsim/models/

# ۴. اجرای تست‌ها برای Baseline
python -m pytest tests/ -v

# ۵. شروع پیاده‌سازی EPW Parser (Critical Path)
# فایل: acsim/weather/epw_parser.py
```

### هفته بعد
1. **EPW Parser** - کامل کردن و تست با فایل کاشان
2. **Config YAML** - مهاجرت از JSON، افزودن محیط/اتاق/سناریو
3. **Hardware Interfaces ABC** - پیاده‌سازی Mock برای SIL
4. **Intelligent Controller** - State Machine با Fail-safe

---

## ۱۱. جمع‌بندی

**پروژه AC Energy Management v0.1 یک پایه‌ریزی خوب اما ناکامل است.**

### نقاط قوت:
✅ کد تمیز، ماژولار، با type hints  
✅ تست‌های واحد پاس  
✅ داده EPW واقعی کاشان موجود  
✅ مرجع کولر با برچسب کیفیت داده  
✅ خروجی CSV/JSON/Plot کامل  

### شکاف‌های اصلی (Gap Analysis):
| حوزه | وضعیت فعلی | وضعیت هدف | تلاش مورد نیاز |
|-------|------------|-----------|----------------|
| **داده آب‌هوایی** | سینتتیک (mean/amp) | EPW واقعی ۸۷۶۰ ساعته | ۱ هفته (Parser) |
| **مدل حرارتی** | 1R1C ساده، خشک | 1R1C + رطوبت + نفوذ + بار لن | ۱-۲ هفته |
| **مدل کولر** | ثابت پارامتر، بدون حفاظت | کالیبره، محافظت‌های کامل | ۱-۲ هفته |
| **کنترلر** | Stateless Functions | State Machine + Fail-safe + Safety | ۲-۳ هفته |
| **سخت‌افزار** | هیچ | Abstraction Layer + ESP32 + Sensors | ۳-۴ هفته |
| **تست واقعی** | هیچ | پروتکل کامل + اجرای A/B | ۴-۶ هفته |

### توصیه استراتژیک:
> **تمرکز ۱۰۰٪ روی فاز ۱-۳ (نرم‌افزاری) قبل از هر خرید قطعه.**
> معماری لایه‌ای، EPW Parser، کنترلر با Fail-safe، و تست‌های یکپارچگی **پیش‌نیاز** هر کار سخت‌افزاری هستند. بدون این‌ها، تست واقعی ریسک ایمنی و داده‌های غیرقابل اعتماد دارد.

---

## ۱۲. پیوست‌ها

1. **AUDIT_REPORT_FA.md** - ممیزی کامل فنی (این سند درiginal)
2. **SYSTEM_ARCHITECTURE_FA.md** - معماری سیستم، Data Flow، Schemas
3. **HARDWARE_REQUIREMENTS_FA.md** - BoM، Pinout، PSU، CT، IR، PCB، ESP32
4. **REAL_TEST_GUIDE_FA.md** - پروتکل تست واقعی، سناریوها، KPI، آماری
5. **SAFETY_GUIDE_FA.md** - ممنوعیت‌ها، Fail-safe، Risk Matrix، Sign-off

---

**امضای مهندس مسئول:** ________________________  
**تاریخ:** ۱۳ آذر ۱۴۰۳  
**نسخه:** 1.0.0 - FINAL DRAFT

---

*این گزارش بخشی از فاز ۰ (Full Project Audit) است و پایه مراحل بعدی توسعه را تشکیل می‌دهد.*