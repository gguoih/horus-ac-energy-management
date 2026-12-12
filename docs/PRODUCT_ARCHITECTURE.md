# docs/PRODUCT_ARCHITECTURE.md — معماری محصول HORUS (فاز ۲)

تاریخ: ۲۰۲۶-۱۲-۱۱
این سند معماری «Universal Core + Adapters» را بر اساس کد موجود تعریف می‌کند و
شکاف‌های واقعی تا محصول نهایی را صریح فهرست می‌کند. هیچ ادعای سخت‌افزاری
تأییدنشده‌ای در این سند نیست؛ همه خروجی‌ها `SIMULATED` و پارامترهای فرضی `ASSUMED`اند.

## ۱. اصول

1. **هسته (Core) خنثی و بدون برند است:** مدل حرارتی، مدل کولر، کنترلرها و کالیبراسیون
   هیچ وابستگی به برند/پروتکل خاص ندارند.
2. **آداپتورها لبه سیستم‌اند:** هر برند، پروتکل، منبع داده یا سطح نمایش یک آداپتور
   جدا دارد که فقط از طریق قرارداد مشخص با هسته حرف می‌زند.
3. **شواهد جدا از مقدار:** هر رکورد داده سطح شواهد (`REAL_MEASURED`، `SIMULATED`،
   `ASSUMED`، `REFERENCE_DATA`، `USER_PROVIDED`، `UNKNOWN` و…) و اطمینان جدا دارد
   (`acsim/canonical.py`). آداپتور حق ندارد سطح شواهد را ارتقا دهد.
4. **ایمنی:** هسته و آداپتورهای نرم‌افزاری هیچ‌وقت مستقیم فرمان برق/کمپرسور صادر
   نمی‌کنند؛ ارسال فیزیکی فقط از مسیر گیت‌دار ESP32 و پس از HIL (فاز ۹/۱۰) است.
5. **قابل بازتولید:** یک سناریو با یک `config`/LabState و seed مشخص، در پایتون و
   (با نسخه ساده‌شده و اعلان‌شده) در وب، نتایج هم‌خانواده می‌دهد.

## ۲. نقشه لایه‌ها

```mermaid
flowchart TB
    subgraph ADAPT_IN["آداپتورهای ورودی"]
        EPW["weather/epw_parser<br/>EPW کاشان TMYx"]
        CSVW["weather/csv_weather<br/>CSV کاربر"]
        DEVDB["compatibility/<br/>device_database.json"]
        USR["ورودی کاربر<br/>تعرفه/تنظیمات (USER_PROVIDED)"]
    end
    subgraph CORE["Universal Core — acsim/"]
        CAN["canonical.py<br/>مدل داده + سطوح شواهد"]
        LAB["lab_state.py<br/>LabState"]
        TH["thermal/room_model<br/>اتاق 1R1C + رطوبت/نفوذ"]
        AC["air_conditioner/<br/>FixedSpeed / Inverter"]
        CTL["controllers.py<br/>Legacy / PID / MPC / Adaptive / Economizer"]
        SIM["simulation.py<br/>run_case / run_all"]
        CAL["calibration.py + uncertainty.py"]
        PHYS["solar.py · tariff.py<br/>electrical.py · thermal_flows.py"]
    end
    subgraph ADAPT_OUT["آداپتورهای خروجی"]
        IR["acsim/ir/ — سریالایزر IR<br/>Gree · Carrier · Midea"]
        ESP["esp32_link.py<br/>قرارداد JSON سریال"]
        DASH["app.py — داشبورد Streamlit"]
        WEB["webapp/index.html<br/>آزمایشگاه مرورگری (JS)"]
        PDF["lab_pdf.py · گزارش‌ها"]
        TWIN["visual3d.py<br/>پیش‌نمایش سه‌بعدی اتاق"]
    end
    ADAPT_IN --> CAN --> LAB --> SIM
    TH --> SIM
    AC --> SIM
    CTL --> SIM
    PHYS --> SIM
    SIM --> CAL
    SIM --> ADAPT_OUT
    DEVDB --> CAN
```

## ۳. قرارداد آداپتورها

| آداپتور | ورودی | خروجی به هسته | وضعیت |
|---------|-------|----------------|-------|
| EPW کاشان | فایل EPW | رکورد هوای ساعتی (`HISTORICAL_WEATHER`) | ✅ پیاده‌شده |
| CSV آب‌وهوا | فایل CSV کاربر | رکورد هوای زمانی با هشدار بازه | ✅ پیاده‌شده |
| پایگاه دستگاه‌ها | `device_database.json` (۳۵ رکورد) | `DeviceRecord` کانونیکال | ✅ پیاده‌شده |
| تعرفه | برنامه تخت/TOU از ورودی کاربر | تابع هزینه (`USER_PROVIDED`/`ASSUMED`) | ✅ پیاده‌شده؛ برنامه رسمی ایران موجود نیست |
| سریالایزر IR | فرمان کانونیکال + وضعیت فرضی | فریم باینری پروتکل (فقط سریال‌سازی) | ✅ Gree/Carrier/Midea/LG/Samsung/Hisense AUD/TCL112AC ‏(LG2 نام مستعار)؛ ارسال فیزیکی ندارد |
| پل ESP32 | فرمان کانونیکال | JSON سریال برای نود ESP32 | ✅ قرارداد + تست `SYNTHETIC`؛ سخت‌افزار ندارد |
| داشبورد Streamlit | LabState/سناریو | جداول/نمودار/PDF با برچسب شواهد | ✅ پیاده‌شده |
| وب‌اپ مرورگری | پارامترهای فرم | شبیه‌سازی JS ساده‌شده 1R1C | ✅ پیاده‌شده (نسخه ساده‌شده اعلان‌شده) |

## ۴. نقشه شکاف تا محصول نهایی

| شکاف | فاز مرتبط | وضعیت |
|------|-----------|-------|
| سریالایزر IR برای Hisense و TCL | ۲/۷ | ✅ در ۲۰۲۶-۱۲-۱۱ به‌صورت serialize-only اضافه شدند: TCL112AC از IRremoteESP8266 ‏(ir_Tcl، LGPL-2.1، بردار known-good واقعی) و HISENSE_AUD از مشخصات رفتاری ToniA/arduino-heatpumpir ‏(GPLv2؛ فقط واقعیت‌های پروتکل، بدون کپی کد). انطباق با مدل‌های خاص پایگاه دستگاه‌ها اثبات نشده است (`protocol` رکوردهای Hisense/TCL همچنان `null`)؛ ارسال فیزیکی همچنان در ردیف زیر است |
| ارسال فیزیکی IR و تله‌متری زنده | ۶/۹/۱۰ | ⛔ مسدود: برد ESP32 و ابزار اندازه‌گیری لازم است |
| کالیبراسیون با داده واقعی و تأیید G14 | ۹ | ⛔ مسدود: داده `REAL_MEASURED` وجود ندارد |
| دوقلوی دیجیتال زنده (تله‌متری→مدل→پیش‌بینی) | ۵ | ⛔ مسدود: نیازمند سخت‌افزار؛ نسخه آفلاین/سه‌بعدی ایستا موجود است |
| حافظه ابری/همگام‌سازی چنددستگاهی | ۸ | ⛔ مسدود: نیازمند حساب و تصمیم کاربر؛ حافظه محلی (رجیستری دستگاه‌ها) موجود است |
| برنامه تعرفه رسمی ایران (TOU) | ۳/۸ | ❌ داده رسمی در دسترس نیست؛ فقط ورودی کاربر |
| تست A/B واقعی روی کولر واقعی | ۱۱ | ⛔ مسدود: نیازمند فاز ۱۰ |

## ۵. دستور ساخت آداپتور جدید (الگوی فاز ۷)

1. منبع پروتکل را در `compatibility/compatibility_database.json` با URL و تاریخ دسترسی ثبت کن.
2. سریالایزر را در `acsim/ir/` با قرارداد «فرمان کانونیکال → بایت» پیاده کن (بدون ارسال).
3. در رجیستری آداپتورها ثبت و برای هر فریم تست با داده `SYNTHETIC` بنویس.
4. رکوردهای دستگاه برند را در `device_database.json` با سطوح شواهد صادقانه (`REFERENCE_DATA`/`ASSUMED`/`UNVERIFIED`) اضافه کن.
5. ارسال فیزیکی فقط پس از تأیید سخت‌افزاری در HIL؛ تا آن زمان وضعیت آداپتور «serialize-only» می‌ماند.

## ۶. تصمیم‌های معماری ثبت‌شده

- موتور پایتون مرجع است؛ نسخه JS مرورگر عمداً ساده‌شده و با اعلان صریح است، نه جایگزین موتور.
- برای دورثابت، خروجی کسری MPC میانگین duty-cycle درون گام زمانی است، نه مدولاسیون واقعی.
- هیچ آداپتور ابری (Wi-Fi سازنده/IP‌محلی کولر) در دامنه محصول نیست مگر با داده و تأیید کاربر.

## ۷. نگاشت دستورالعمل MASTER به ماژول‌های واقعی (Phase 1، 2026-12-12)

برنامه حاکم: `.kilo/plans/1796749856040-master-directive-final-plan.md`؛ گزارش محیط:
`SELF_AUDIT_REPORT.md`. نگاشت ۱۲ مؤلفه Directive به کد موجود (بدون بازنویسی موتور):

| مؤلفه Directive | ماژول/دارایی واقعی | وضعیت |
|-----------------|--------------------|-------|
| 1. Real Data Repository | `compatibility/device_database.json` (۳۵ رکورد) + `SOURCE_REGISTRY.md` + EPWها در `weather/` | IN PROGRESS (Phase 2) |
| 2. HVAC Physical Models | `acsim/air_conditioner/` (Fixed/Inverter + نقشه DOE-2/datasheet فاز ۴) | COMPLETED جزئی |
| 3. Electrical Circuit Models | `acsim/electrical.py` + مدل‌های مدار در `docs/` (Phase 4 دستور) | IN PROGRESS |
| 4. Refrigeration Cycle Models | `acsim/refrigerant.py` (CoolProp پشت فلگ) — خواص مبرد، نه چرخه کامل ترمودینامیکی؛ چرخه کامل NOT VERIFIED و خارج از دامنه عددی فعلی | PARTIAL |
| 5. Building Thermal Models | `acsim/thermal/room_model.py` (1R1C + 2R2C opt-in) + `acsim/thermal/envelope.py` (ISO 6946) | COMPLETED جزئی |
| 6. Weather Simulation | `acsim/weather/epw_parser.py` + `acsim/solar.py` (NOAA)؛ کراس‌چک pvlib SPA | COMPLETED جزئی (۵ شهر در Phase 5) |
| 7. Energy Measurement | `acsim/simulation.py` خروجی‌های انرژی + `acsim/electrical.py`؛ اندازه‌گیری سخت‌افزاری BLOCKED | PARTIAL |
| 8. Baseline Simulation | `main.py` پنج سناریو + سوئیت بنچمارک (Phase 6) | IN PROGRESS |
| 9. Intelligent Optimization | `acsim/controllers.py` (Legacy/PID/MPC/Adaptive/Economizer) | IN PROGRESS (F5) |
| 10. Inverter Control | `EnhancedInverterAC` + منحنی PLR/COP | COMPLETED جزئی |
| 11. Experimental Validation | `acsim/calibration.py` (G14) + `acsim/uncertainty.py` + کراس‌چک EnergyPlus (dev-only) | IN PROGRESS |
| 12. Dashboard & Reporting | `app.py` (۹ تب Streamlit) + `webapp/` (GitHub Pages زنده) | COMPLETED جزئی |

قرارداد داده بین لایه‌ها همان `LabState.to_config()` ← `simulation.run_case` است؛
هیچ مؤلفه جدیدی خارج از این قرارداد وارد موتور نمی‌شود. مرز ایمنی همچنان IR-only است
(اصل ۴ همین سند) و EnergyPlus فقط ابزار توسعه می‌ماند، هرگز runtime.
