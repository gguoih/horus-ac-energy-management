# معماری نهایی سامانه مدیریت هوشمند انرژی کولر — v1.0 Final

**مسیر پروژه:** `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`  
**نسخه:** 1.0.0 Final  
**تاریخ:** ۸ دی ۱۴۰۳  
**وضعیت:** آماده برای توسعه فاز‌های بعدی R&D

---

## ۱. نمای کلی معماری

سامانه بر روی سه لایه اصلی ساخته شده است:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER (Dashboard)                    │
│  Streamlit + Plotly — visualization و گزارش‌دهی (فقط localhost)      │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER (Control Logic)                 │
│  Controllers: PID / MPC / Adaptive Setpoint / Economizer / Safety   │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│                    CORE ENGINEERING LAYER                            │
│  Thermal Engine (EnhancedRoom) | AC Models (Fixed/Inverter)          │
│  Weather Engine (EPW Parser)   | Energy Engine                        │
└─────────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────────┐
│                    DATA & INFRASTRUCTURE LAYER                       │
│  Config (JSON/YAML) | Results (CSV/JSON/PNG) | Tests (pytest)       │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ۲. ماژول‌های نهایی و فایل‌ها

### ۲.1 لایه شبیه‌سازی (Simulation Layer — SIL)

| فایل | 무엇이 انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `acsim/simulation.py` | حلقه اصلی شبیه‌سازی، محاسبه kWh، خروجی CSV/JSON/PNG | ✅ فعال |
| `acsim/thermal/room_model.py` | مدل حرارتی پیشرفته ۱R1C + رطوبت + بار لن + نفوذ هوا | ✅ فعال |
| `acsim/thermal/__init__.py` | الصاق EnhancedRoom، RoomParameters، WeatherConditions | ✅ فعال |
| `acsim/thermal.py` | مدل قبلی Room (برای سازگاری后ی) | ✅ preserving |

### ۲.2 لایه مدل‌های کولر (AC Models Layer)

| فایل | چیزی انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `acsim/air_conditioner/enhanced_ac.py` | EnhancedFixedSpeedAC، EnhancedInverterAC، ACPerformanceMap، SHR، circulating loss | ✅ فعال |
| `acsim/air_conditioner/base.py` | مدل‌های قبلی FixedSpeedAC / InverterAC (منقول شده) | ✅ فعال |
| `acsim/air_conditioner/__init__.py` | الصاق همه مدل‌ها + ورپرهای سازگاری | ✅ فعال |
| `acsim/air_conditioner.py` | قبلی (برای سازگاری后ی) | ✅ preserving |

### ۲.3 لایه آب‌وهوا (Weather Engine Layer)

| فایل | چیزی انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `acsim/weather/epw_parser.py` | پارس فایل .epw (۸۷۶۰ رکورد)، load_kashan_weather() | ✅ فعال |
| `acsim/weather/__init__.py` | الصاق WeatherParser، load_kashan_weather | ✅ فعال |

### ۲.4 لایه کنترل (Control Layer)

| فایل | چیزی انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `acsim/controllers.py` | PIDController، MPCController، AdaptiveSetpointController، EconomizerController، توابع قبلی | ✅ فعال |

### ۲.5 لایه داشبورد (Dashboard Layer)

| فایل | چیز انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `dashboard/streamlit_app.py` | داشبورد Streamlit با نمودار Plotly، جداول، متریک‌ها | ✅ فعال |
| `dashboard/pages/` | صفحات آینده داشبورد (خالی، آماده) | ⏳ آماده |

### ۲.6 لایه اسکریپت و ابزار (Scripts Layer)

| فایل | چیزی انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `scripts/run_environment_check.ps1` | بررسی venv، پکیج‌ها، تست‌ها، EPW، Git، گزارش | ✅ فعال |

### ۲.7 لایه تست (Testing Layer)

| فایل | چیزی انجام می‌دهد | وضعیت |
|------|------------------|-------|
| `tests/test_models.py` | ۹ تست أساسي (حرارتی، کولر، شبیه‌سازی) | ✅ فعال |
| `tests/test_enhanced.py` | ۲۷ تست جدید (EPW، EnhancedRoom، EnhancedAC، کنترلرها) | ✅ فعال |
| **کل** | **۳۶ تست** | ✅ **همه پاس** |

---

## ۳. Diagram معماری لایه‌ای (سه بعدی کاربرgesehenی)

فایل `dashboard/system_3d.html` حاوی نمایش تعاملی سه بعدی معماری سیستم است که با Three.js ساخته شده و شامل:

- لایه Presentation (داشبورد)
- لایه Application (کنترل)
- لایه Core Engineering (حرارتی، کولر، آب‌وهوا، انرژی)
- لایه Data & Infrastructure (پیکربندی، خروجی، تست)
- ويندوز ورودی/خروجی (EPW، CSV، JSON، PNG)

---

## ۴. flujo داده (Data Flow)

```
EPW File (8760 records)
    │
    ▼
Weather Engine (epw_parser.py)
    │
    ├─► Thermal Engine (EnhancedRoom)
    │       ├─► Envelope load (UA × ΔT)
    │       ├─► Solar gain (DNI/DHI/GHI × window)
    │       ├─► Infiltration load (ACH × volume)
    │       ├─► Internal gain (people + equipment)
    │       └─► Latent load (humidity)
    │
    ▼
AC Models (EnhancedFixedSpeedAC / EnhancedInverterAC)
    │
    ├─► Capacity derating (outdoor temp)
    ├─► COP calculation (PLR curve)
    ├─► Sensible/Latent split (SHR)
    └─► Input power
    │
    ▼
Controllers (PID / MPC / Adaptive / Economizer)
    │
    ▼
Simulation Loop (5-min steps, 24h)
    │
    ├─► CSV output (simulation_results.csv)
    ├─► JSON summary (summary.json)
    ├─► PNG charts (temperature_*.png, power_*.png)
    └─► Streamlit Dashboard
```

---

## ۵. مشخصات فنی نهایی

| مؤلفه | مقدار |
|-------|-------|
| زبان برنامه‌نویسی | Python 3.13.8 |
| محیط مجازی | `.venv` (در مسیر پروژه) |
|مدل حرارتی | ۱R1C پیشرفته + رطوبت + بار لن + نفوذ |
|مدل کولر | ثابت‌دور و اینورتر با نقشه کارایی |
|کنترلرها | PID، MPC ساده، تنظیم تطبیقی، آزاد cooled |
|داده آب‌هوایی | EPW کاشان TMYx ۲۰۱۱–۲۰۲۵ (۸۷۶۰ ساعت) |
|گام زمانی | ۵ دقیقه (قابل تغییر در config) |
|مدت شبیه‌سازی | ۲۴ ساعت (قابل تغییر) |
|خروجی‌ها | CSV، JSON، PNG، داشبورد Streamlit |
|تست‌ها | ۳۶ تست unittest/pytest (همه PASSED) |
|ایمنی | کنترل فقط از طریق IR، بدون قطع برق اصلی کولر |

---

## ۶. دستورهای اجرا

```bash
# ۱. بررسی محیط توسعه
pwsh -ExecutionPolicy Bypass -File scripts\run_environment_check.ps1

# ۲. اجرای شبیه‌سازی کامل
python main.py

# ۳. اجرای تمام تست‌ها
python -m pytest tests/ -v

# ۴. اجرای داشبورد تعاملی (فقط localhost)
streamlit run dashboard/streamlit_app.py

# ۵. نمایش معماری سه بعدی
# باز کردن dashboard/system_3d.html در مرورگر
```

---

## ۷. محدودیت‌های شناخته‌شده (Final)

| # | محدودیت | شدت | راهکار پیشنهادی |
|---|---------|------|------------------|
| F-01 | توان fixed_speed ۱۶۰۰W vs ۲۲۳۷W تخمین | 🟠 بالا | تأیید از پلاک کارخانه |
| F-02 | اینورتر ظرفیت ۵۲۰۰W < ثابت‌دور ۷۰۳۴W | 🟠 بالا | بازبینی منحنی‌های اینورتر |
| F-03 | پارامترهای اتاق (UA، C) فرضی | 🟠 بالا | کالیبراسیون با داده واقعی |
| F-04 | jupyterlab نصب نشده | 🟢 کم | اختیاری (برای notebook) |
| F-05 | Git بدون کامیت اولیه | 🟢 کم | نیاز به کامیت کاربر |

---

## ۸. آمادگی برای توسعه بعدی

ماژول زیر آماده است برای پیاده‌سازی در فازهای آینده:

- **لایه انتزاع سخت‌افزار (HAL):** پوشه `hardware/interfaces/` آماده برای ABC Interfaceها
- **فریم‌ور ESP32:** پوشه `firmware/` آماده برای scaffold
- **سنجش انرژی:** پوشه `metering/` آماده برای درایور PZEM/ATM90E32
- **تست HIL:** پوشه `tests/` آماده برای تست‌های یکپارچگی
- **داشبورد پیشرفته:** `dashboard/pages/` آماده برای صفحات جدید

---

## ۹. ایمنی

> **هیچ اتصال یا کنترل واقعی به برق شهر وجود ندارد.** کنترل تنها از طریق IR و سنجش محیط انجام می‌شود. حفاظت‌های کارخانه‌ای کولر دست‌نخورده باقی می‌مانند. هرگونه کار سخت‌افزاری نیازمند تأیید مهندس واجد صلاحیت است.

---

**فایل‌های کلیدی نهایی:**
- `main.py` — نقطه ورودی
- `config.json` — پیکربندی
- `acsim/` — هسته مهندسی
- `dashboard/` — رابط کاربری
- `tests/` — ۳۶ تست اعتبارسنجی
- `reports/` — گزارش‌های مهندسی
- `scripts/run_environment_check.ps1` — ابزار بررسی محیط