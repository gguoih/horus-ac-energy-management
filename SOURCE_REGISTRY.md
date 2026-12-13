# SOURCE_REGISTRY.md — ثبت منابع کد و داده‌های پروژه AC-ECO

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ایجاد: ۲۰۲۶-۱۲-۰۸

## ۱. کد منبع اصلی پروژه

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `main.py` | نقطه ورودی | اجرای شبیه‌سازی با ۵ سناریو کنترلر | فعال |
| `config.json` | پیکربندی | شبیه‌سازی ۲۴ ساعته کاشان | فعال |
| `acsim/simulation.py` | موتور simulating | Enhanced AC + EPW + Controllers | فعال |
| `acsim/air_conditioner/base.py` | مدل کولر پایه | FixedSpeedAC / InverterAC | فعال (backward-compat) |
| `acsim/air_conditioner/enhanced_ac.py` | مدل کولر پیشرفته | EnhancedFixedSpeedAC / EnhancedInverterAC | فعال |
| `acsim/thermal.py` | مدل حرارتی پایه | Room ۱R1C | فعال (backward-compat) |
| `acsim/thermal/room_model.py` | مدل حرارتی پیشرفته | EnhancedRoom + humidity + infiltration | فعال |
| `acsim/controllers.py` | کنترلرها | PID / MPC / AdaptiveSetpoint / Economizer | فعال |
| `acsim/weather/epw_parser.py` | پارسر آب‌هوایی | EPWParser + load_kashan_weather | فعال |
| `tests/test_models.py` | تست unit | Thermal/AC/Simulation tests | فعال |
| `tests/test_enhanced.py` | تست پیشرفته | EPW/Room/AC/Controllers/Property-based | فعال |

## ۲. داده‌های آب‌هوایی

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw` | داده EPW | ۸۷۶۰ ردیف ، ۰ خطای پارس | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.wea` | داده WEA | نسخه جایگزین EPW | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.stat` | آمار آب‌هوایی | آمار اقلیمی کاشان | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.ddy` | داده DDY | طراحی روز | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.clm` | داده CLM |ีمناخی | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.pvsyst` | داده PVSyst | برای پ�یوست | فعال |
| `weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.rain` | داده بارش | بارش کاشان |فعال |
| `weather/tehran_tmyx_2011_2025/` | داده EPW (باندل کامل TMYx) | تهران مهرآباد WMO 407540؛ ۸۷۶۰ ردیف، ۰ خطای پارس | فعال |
| `weather/ahvaz_tmyx_2011_2025/` | داده EPW (باندل کامل TMYx) | اهواز WMO 408110؛ ۸۷۶۰ ردیف، ۰ خطای پارس | فعال |
| `weather/bandarabbas_tmyx_2011_2025/` | داده EPW (باندل کامل TMYx) | بندرعباس WMO 408750؛ ۸۷۶۰ ردیف، ۰ خطای پارس | فعال |
| `weather/rasht_tmyx_2011_2025/` | داده EPW (باندل کامل TMYx) | رشت WMO 407190؛ ۸۷۶۰ ردیف، ۰ خطای پارس | فعال |
| `weather/mashhad_tmyx_2011_2025/` | داده EPW (باندل کامل TMYx) | مشهد WMO 407450؛ ۸۷۶۰ ردیف، ۰ خطای پارس | فعال |

## ۳. منابع مرجع

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `reference_unit_24000.json` | مشخصات کولر | واحد مرجع ۲۴۰۰۰ BTU | فعال |
| `reference_unit_24000.previous.json` | نسخه قبلی | مشخصات قبلی واحد | بکاپ |
| ابلاغیه تعرفه‌های برق ۱۴۰۵ وزارت نیرو، شماره ۱۴۰۴/۱۱۰۴۰۶/۱۰۰ مورخ ۱۴۰۴/۱۲/۲۶ (هزینه تأمین ۱۳۲۵۶ ریال/kWh از ۱۴۰۵/۰۲/۰۱) | منبع تعرفه `REFERENCE_DATA` | متن در `qavanin.ir/Law/TreeText/?IDS=15827827430810791489` (واکشی مستقیم در ۲۰۲۶-۱۲-۱۲ با دیوار ریدایرکت مواجه شد)؛ آینه متن کامل: `hoghogh.ai/circulars/c-a85d77da` و PDF نامه وزارت نیرو: `plus.barghapp.com/wp-content/uploads/2026/06/1111.pdf`؛ فقط هزینه تأمین پایه در `acsim/tariff.py` پیاده شده، جداول پلکانی فاز 5b | فعال |

## ۴. مستندات

| مسیر | نوع | توضیحات | وضعیت |
|------|------|----------|-------|
| `README_FA.md` | مستندات فارسی | راهنمای پروژه | فعال |
| `SYSTEM_ARCHITECTURE_FA.md` | معماری فارسی | طراحی سیستم | فعال |
| `AUDIT_REPORT_FA.md` | ممیزی قبلی | گزارش ممیزی | فعال |
| `FINAL_AUDIT_REPORT_FA.md` | ممیزی نهایی | گزارش ممیزی نهایی | فعال |
| `HARDWARE_REQUIREMENTS_FA.md` | سخت‌افزار | yêu cats سخت‌افزار | فعال |
| `SAFETY_GUIDE_FA.md` | ایمنی | راهنمای ایمنی | فعال |
| `REAL_TEST_GUIDE_FA.md` | تست واقعی | راهنمای تست میدانی | فعال |
| `source_review.txt` | بررسی کد | مروری بر کد منبع | فعال |
| `PROJECT_AUDIT.md` | ممیزی این جلسه | گزارش ممیزی PHASE 0 | جدید |
| `PROJECT_STATUS.md` | وضعیت فعلی | وضعیت پروژه | جدید |
| `RISK_REGISTER.md` | ثبت ریسک | ریشه ریسک‌ها | جدید |
| `DECISION_LOG.md` | ثبت تصمیمات | تاریخچه تصمیمات | جدید |
| `SOURCE_REGISTRY.md` | ثبت منابع | این فایل | جدید |

## ۵. دایرکتوری‌های بکاپ (عدم استانداردسازی)

| مسیر | توضیحات | توصیه |
|------|----------|-------|
| `acsim_backup/` | بکاپ ماژول acsim | بررسی و آرشیو |
| `backup_before_comfort_model/` | قبل از مدل راحت | بررسی و آرشیو |
| `backup_before_compressor_upgrade/` | قبل از ارتقای کمپرسور | بررسی و آرشیو |
| `backup_phase0_20261207_1345/` | بکاپ فاز ۰ قبلی | بررسی و آرشیو |
| `tests_backup/` | بکاپ تست‌ها | بررسی و آرشیو |

## ۶. وابستگی‌های Python (requirements.txt در baseline؛ از فاز ۱: uv.lock + pyproject.toml تنها منبع)

numpy>=2.0, scipy>=1.18, pandas>=2,<4, matplotlib>=3.8, plotly>=5.0, pydantic>=2.0, PyYAML>=6.0, openpyxl>=3.0, streamlit>=1.50,<2 (هسته)؛ PsychroLib و CoolProp فقط در extra پژوهشی (requirements-optional.txt)

## ۷. پکیج‌های نصب‌شده در venv (راستی‌آزمایی ۲۰۲۶-۱۲-۱۱)

numpy 2.5.5, scipy 1.18.1, pandas 3.1.2, matplotlib 3.11.2, plotly 7.2.0, pydantic 2.14.4, PyYAML 6.0.4, openpyxl 3.1.5, PsychroLib 2.5.0, CoolProp 8.1.0, streamlit 1.68.0, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.6, hypothesis 6.170.32

## ۹. رجیستری مراجع معتبر (فاز ۰ حرفه‌ای‌سازی؛ دسترسی ۲۰۲۶-۱۲-۱۱)

| مرجع | نسخه/وضعیت | لایسنس (راستی‌آزمایی‌شده) | کاربرد | نوع استفاده |
|------|-------------|---------------------------|--------|-------------|
| IRremoteESP8266 | v2.9.0 (2026-01-02) شامل KELON168 | **LGPL-2.1** (متن LICENSE.txt مخزن، api.github.com) | پروتکل‌های GREE/Carrier/Midea/LG/Samsung/TCL112AC؛ ارزیابی KELON168؛ فریم‌ور PlatformIO | فقط واقعیت پروتکل/لینک کتابخانه؛ بدون کپی کد؛ تعهد LGPL (امکان لینک مجدد) در فاز ۸ مستند شود |
| EnergyPlus | 26.2.0 (Sep 2026) | BSD-like سفارشی ۳بندی + بند نام (متن LICENSE.txt مخزن NREL) | مرجع عددی مدل اتاق (IDF تک‌ناحیه) | فقط هارنس توسعه‌ای فاز ۳؛ هرگز runtime |
| pvlib-python | 0.16.1 (Sep 2026) | BSD-3-Clause (متن LICENSE مخزن) | مرجع SPA خورشیدی و read_epw برای تست تلرانس | extra پژوهشی/تستی (فاز ۳)؛ runtime سبک |
| pythermalcomfort | جاری PyPI | MIT (متادیتای PyPI؛ در فاز ۰ بازراستی‌آزمایی نشد) | PMV/PPD بر ASHRAE 55-2023 | optional با fallback (فاز ۳) |
| PsychroLib | 2.5.0 نصب‌شده | MIT (متادیتای PyPI؛ در فاز ۰ بازراستی‌آزمایی نشد) | روان‌سنجی اختیاری | موجود؛ رفتار بدون آن تست می‌شود (فاز ۲) |
| CoolProp | 8.1.0 نصب‌شده | MIT | خواص مبرد پشت flag | پژوهش (فاز ۴) |
| ASHRAE Guideline 14 | 2014/2023 | استاندارد تجاری | آستانه کالیبراسیون ساعتی/ماهانه با n−p | منبع ثانویه تا تهیه متن رسمی |
| ASHRAE 55 / ISO 7730 | 55-2023 | استاندارد تجاری | PMV/PPD | از طریق pythermalcomfort |
| ISO 6946 | جاری | استاندارد تجاری | مشتق‌سازی U از لایه‌ها | فرمول با برچسب REFERENCE_DATA (فاز ۴) |
| BOPTEST / Modelica Buildings | 0.7.x (2025) | منابع باز (تفکیکی در فاز ۵ بررسی شود) | تعریف KPI بنچمارک کنترلر | اقتباس KPI/سناریو |
| Sinergym | مقاله 2024 | MIT | مرجع معماری محیط تست | مطالعه؛ ادغام فقط در صورت نیاز |
| ToniA arduino-heatpumpir | master | GPLv2 | فقط واقعیت پروتکل HISENSE_AUD | انجام‌شده؛ بدون کپی کد |
| ESPHome | جاری | MIT | مرجع معماری IR Climate | فقط مطالعه (فاز ۸) |
| OneBuilding TMYx | جاری | رایگان با انتساب | EPW شهرهای ایران | داده HISTORICAL_WEATHER (فاز ۶) |
| توانیر/وزارت نیرو | آخرین ابلاغیه | دولتی | تنها منبع مجاز تعرفه REFERENCE_DATA | در صورت عدم یافتن: TOU فقط USER_PROVIDED (فاز ۶) |
| Ruff / uv / pre-commit / pyright | جاری ۲۰۲۶ | MIT/Apache-2 | کیفیت کد و lockfile | فاز ۱ |
| PlatformIO + espressif32 | جاری | MIT/Apache-2 | بیلد فریم‌ور در CI | فاز ۸ |
| 3dassets.dev ‏(مدل یونیت داخلی 14142 / خارجی 14144) | دسترسی ۲۰۲۶-۱۲-۱۳ | CC0 1.0 | GLB وندورشده در `webapp/assets/` ‏(49KB/114KB) | V0–V3؛ AI-generated از سوی تولیدکننده — بازبینی بصری در V7 |
| three.js r160 ‏(ماژول+OrbitControls+GLTFLoader) | 0.160.0 | MIT | صحنه سه‌بعدی وب، وندورشده در `webapp/assets/` | V3 |
| FSEC-PF-302-96 ‏«Measured Impacts of AC Condenser Shading» | 1996 | گزارش فنی | ضرایب ΔT هوای ورودی کندانسور (اثر سایه کوچک/واقعی) | V2 |
| Applied Energy 2010 ‏doi:10.1016/j.apenergy.2010.04.010 | 2010 | مقاله | سقف بهبود COP سایه ایده‌آل ≤۲٫۵٪ | V2 |

قاعده: هیچ کدی از GPL/LGPL کپی نمی‌شود؛ فقط واقعیت پروتکل/فرمول با ارجاع. هر مرجع جدید با URL+نسخه+لایسنس+تاریخ دسترسی در همین بخش ثبت شود.

## ۸.메таدیتا فایل EPW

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
