# Open Source Reference Architecture

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ایجاد: ۲۰۲۶-۱۲-۰۹
سطح اطمینان: mixed (مستندات باز + بخش‌های ASSUMED)

## ۱. معرفی

این سند مواردی از پروژه‌های متن‌باز معتبر و مرتبط را بررسی می‌کند که می‌توانند در توسعه AC-ECO UNIVERSAL به کار ر Breserved شوند. هدف، استفاده از الگوریتم‌های اثبات‌شده، ساختارهای داده، استراتژی‌های تست و گردش‌کارهای معتبر است تا از ایجاد مجدد غیرضروری خودداری شود.

هر منبع با سطح اطمینان و مجوز ثبت شده است. هرگونه کد کپی‌شده باید با حفظ لایسنس واعتبار دادن به منبع اصلی انجام شود.

## ۲. ماتریس مراجع منبع باز

| مرجع | قابلیت قابل استفاده | استراتژی اندماج | لایسنس | تصمیم |
|------|---------------------|-----------------|--------|-------|
| EnergyPlus | موتور شبیه‌سازی حرارتی bâtiments، بار حرارتی، HVAC | مرجع برای اعتبارسنجی عددی مدل حرارتی اتاق (۱R1C) | BSD-like | از لایه numbering و واحدها الهام بگیرید؛ کد اصلی را کپی نکنید |
| OpenModelica / Modelica Buildings Library | مدل‌های HVAC قطعه‌محور (کمپرسور، مبادل حرارتی، valve) | Comparing عددی با مدل‌های 집중‌شده AC-ECO | EPL | مرجعでتأیید поведنتکمیلی؛ استفاده غیرمستقیم |
| CoolProp | characteristicهای ترموفیزیکی روند مبرد (R32, R410A, R22) | محاسبه vraie enthalpy, density, COP در مدل کولر | MIT | استفاده مستقیم در فاز ۳ (در venv نصب است) |
| IRremoteESP8266 | پروتکل‌های IR کولر (Gree, Midea, Carrier, LG, Samsung) | مرجع برای decoder/encoder آداپتورهای IR | LGPL-2.1 | مرجع برای ساختار پیام IR و فرکンス ناوبر؛ کپی کد با حفظ لایسنس |
| ESPHome IR Climate | اندماج IR در ESP32/ESP8266 با Home Assistant | مرجع برای معماری hardware کنت롤ر IR | MIT | مرجع برای逐一‌سازی فرمان‌های IR در فاز ۶ |
| IRremoteIDF | پشتیبانی IR در ESP-IDF | مرجع برای پیاده‌سازی سطح پایین ESP32 | MIT | مرجع برای روند capture/decode در فاز ۸ |
| SmartIR | پایگاه داده کدهای IR کولرهای家庭ی | مرجع برای پایگاه داده سازگاری کولرها | MIT | مرجع برای compatibility_database در فاز ۷ |
| BOPTEST | معیار کنترل و بهینه‌سازی HVAC | معیار برای PID/MPC در فاز ۷ | MIT | معیار Comparing کنترلرها |
| Sinergym | محیط simulate برای RL کنترل HVAC | مرجع برای محیط Digital Twin و محیط τεست | MIT | مرجع برای محیط تست یکپارچه در فاز ۹ |
| OpenStudio | مدل‌سازی انرژی ساختمان و اتصال به EnergyPlus | مرجع برای ساختار ورودی/خروجی مدل Atrium | BSD | مرجع برایenskelet مدل빌динگ در فاز ۴ |

## ۳. جزئیات منابع کلیدی

### ۳.۱ EnergyPlus
- **URL:** https://energyplus.net/ و https://github.com/NREL/EnergyPlus
- **قابلیت:** شبیه‌سازی حرارت، رطوبت، بار حرارتی پencerه، HVAC पूरी سیستم
- **استراتژی:** فقط مرجع عددی. مدل AC-ECO ۱R1C ساده‌تر است و نمی‌تواند جایگزین EnergyPlus شود. از خروجی EnergyPlus برای calibration مدل ساده استفاده شود.

### ۳.۲ OpenModelica / Modelica Buildings Library
- **URL:** https://openmodelica.org/ و https://github.com/lbl-srg/modelica-buildings
- **قابلیت:** مدل قطعه‌محور HVAC (کمپرسور، مجاری، مبادل حرارتی، van)
- **استراتژی:** Comparing عددی. مدل‌های کولر AC-ECO باید در سناریوهای یکسان با Modelica Buildings Library Comparing شوند تا دقت sốಕالیدة إثبات شود.

### ۳.۳ CoolProp
- **URL:** https://github.com/CoolProp/CoolProp
- **قابلیت:** characteristicهای ترموفیزیکی روند مبرد (enthalpy, density, pressure, temperature)
- **استراتژی:** استفاده مستقیم در فاز ۳ ( модель کولر). CoolProp در .venv نصب است. از CoolProp برای محاسبه vraie enthalpy و COP در مدل کمر-presور استفاده شود.

### ۳.۴ IRremoteESP8266
- **URL:** https://github.com/crankyoldgit/IRremoteESP8266
- **قابلیت:** ارسال و دریافت سیگنال IR روی ESP8266/ESP32. پشتیبانی Gree, Midea, Carrier, LG, Samsung.
- **لایسنس:** MIT
- **استراتژی:** مرجع برای ساختار پیام IR، فرکانس ناوبر (۳۸ kHz)، و decode/encode در فاز ۸. هر Adapter IR باید بر اساس این پیاده‌سازی Schenclted شود.

### ۳.۵ ESPHome IR Climate
- **URL:** https://esphome.io/components/climate/climate_ir/
- **قابلیت:** اندماج IR کولر در ESP32 با Home Assistant
- **لایسنس:** MIT
- **استراتژی:** مرجع برای逐一‌سازی فرمان‌های IR در فاز ۶ و بهینه‌سازی کنتrolر IR.

### ۳.۶ BOPTEST
- **URL:** https://www.energy.gov/eere/buildings/boptest
- **قابلیت:** معیار controllo و بهینه‌سازی HVAC (سناریوهای استاندارد)
- **لایسنس:** MIT
- **استراتژی:** معیار برای PID/MPC در فاز ۷. در سناریوهای یکسان، خروجی کنترلرهای AC-ECO با BOPTEST Comparing شود.

### ۳.۷ Sinergym
- **URL:** https://github.com/ugr-sail/sinergym
- **قابلیت:** محیط simulate برای RL کنترل HVAC
- **لایسنس:** MIT
- **استراتژی:** مرجع برای محیط Digital Twin و محیط یکپارچه در فاز ۹.

## ۴. تصمیمات اندماج

| فاز | منبع مرجع | کاربرد | لایسنس تجدید نظر |
|-----|-----------|--------|------------------|
| فاز ۳ | CoolProp | characteristicهای روند مبرد | MIT (مستقیم) |
| فاز ۷ | BOPTEST / Sinergym | معیار controllo | MIT (مرجع عددی) |
| فاز ۸ | IRremoteESP8266 | پروتکل IR و estructura پیام | LGPL-2.1 (مرجع کد) |
| فاز ۸ | ESPHome IR Climate | انtegration hardware IR | MIT (مرجع معماری) |
| فاز ۹ | Sinergym | محیط simulate یکپارچه | MIT (مرجع محیط) |

## ۵. محدودیت‌ها و پیش‌necesities

- **هیچ کپی کل فریم‌ورک:** فقط adapter یا کتابخانه کوچک ایجاد شود. کپی فریم‌ورک کامل به دلیل وابستگی غیرضروری Mentor جستجو شود.
- **حفظ لایسنس:** هر کد改良‌شده باید با لایسنس اصلی سازگار باشد و منبع اصلی را ذکر کند.
- **هیچ وابستگی پولی:** همه منابع مرجع باید با لایسنس رایگان و متن‌باز باشند.
- **تأیید عددی:** هر مرجعی که برای اعتبارسنجی عددی استفاده شود، خروجی عددی آن باید در سناریوهای یکسان Comparing شود.

## ۶. победи مرجع

- [x] ماتریس مراجع منبع باز ایجاد شد
- [ ] استراتژی اندماج CoolProp در مدل کولر (فاز ۳) پیاده شود
- [ ] استراتژی اندماج BOPTEST در معیار controllo (فاز ۷) پیاده شود
- [ ] استراتژی اندماج IRremoteESP8266 در آداپتور IR (فاز ۸) پیاده شود
- [ ] استراتژی اندماج Sinergym در محیط یکپارچه (فاز ۹) پیاده شود
