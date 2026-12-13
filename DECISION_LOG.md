# DECISION_LOG.md — ثبت تصمیمات پروژه AC-ECO

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ ایجاد: ۲۰۲۶-۱۲-۰۸

## ۱. تصمیمات انجام‌شده (این جلسه)

| # | تصمیم | تاریخ | توضیحات | وضعیت |
|---|------|-------|----------|--------|
| D-01 | اتصال مدل‌های پیشرفته کولر به simulating | ۲۰۲۶-۱۲-۰۸ | `EnhancedFixedSpeedAC`/`EnhancedInverterAC` جایگزین مدل‌های پایه در `simulation.py` | انجام شده |
| D-02 | اضافه کردن `forced_fraction` به `deliver()` | ۲۰۲۶-۱۲-۰۸ | برای کنترل مستقیمFraction توسط PID/MPC | انجام شده |
| D-03 | اتصال داده‌های واقعی EPW کاشان | ۲۰۲۶-۱۲-۰۸ | `use_epw=True` با اندیس شروع ۴۷۰۴ (آغاز Семи fils تابستان) | انجام شده |
| D-04 | فعال‌سازی Economizer در simulating | ۲۰۲۶-۱۲-۰۸ | `use_economizer` پارامتر جدید برای free cooling | انجام شده |
| D-05 | ۵ سناریو در main.py | ۲۰۲۶-۱۲-۰۸ | Legacy، PID، MPC، Legacy+Eco، PID+Eco | انجام شده |
| D-06 | رفع هشدارهای ruff BLE001 | ۲۰۲۶-۱۲-۰۸ | `# noqa: BLE001` برای fallback psychrolib intentional | انجام شده |
| D-07 | رفع مشکل B023 closure binding | ۲۰۲۶-۱۲-۰۸ | bind کردن `parts` به عنوان default arg در epw_parser.py | انجام شده |
| D-08 | حذف `setpoint_function` unused | ۲۰۲۶-۱۲-۰۸ | بازنویسی منطق انتخاب setpoint در simulating | انجام شده |
| D-09 | ایجاد فایل‌های حافظه پروژه | ۲۰۲۶-۱۲-۰۸ | PROJECT_AUDIT.md، PROJECT_STATUS.md، RISK_REGISTER.md | انجام شده |
| D-10 | اندماج UniversalCore با simulation.py | ۲۰۲۶-۱۲-۰۹ | فاز ۲.۱: RoomConfiguration، compute_comfort، update_safety، record_energy، get_summary در حلقه simulating | انجام شده |
| D-11 | بازنویسی PHASE 1 با داده‌های مبدا-confirmed | ۲۰۲۶-۱۲-۰۹ | research/IRAN_AC_MARKET.md، compatibility/BRAND_MODEL_MATRIX.csv، compatibility/REMOTE_PROTOCOL_MATRIX.csv، compatibility/compatibility_database.json — منابع iran-duct.com و IRremoteESP8266 SupportedProtocols.md، حذف نام‌های پروتکل جعلی | انجام شده |
| D-12 | حذف فایل تکراری research/BRAND_MODEL_MATRIX.csv | ۲۰۲۶-۱۲-۰۹ | مسیر اشتباه و تکراری با compatibility/BRAND_MODEL_MATRIX.csv | انجام شده |
| D-V1 | قفل دارایی سه‌بعدی فقط CC0/MIT وندورشده | ۲۰۲۶-۱۲-۱۳ | GLB یونیت داخلی/خارجی از 3dassets.dev ‏(CC0، مجموع ۱۶۳KB) + three.js 0.160.0 ‏(MIT) در `webapp/assets/`؛ Poly Haven رد شد (سنگین)؛ EGSim ‏(NC-ND) فقط مرجع؛ سند `docs/VIRTUAL_TWIN_REFERENCES.md` | انجام شده |
| D-V2 | فیزیک ریزاقلیم کندانسور با اثر واقعی کوچک | ۲۰۲۶-۱۲-۱۳ | ΔT هوای ورودی کندانسور از مواجهه آفتاب/سایه + سایبان + انسداد گردش + طول لوله ‏(FSEC-PF-302-96/Applied Energy؛ اثر معمول ۰–۳٪، نه ادعای بزرگ)؛ پیش‌فرض neutral = صفر، خروجی main دست‌نخورده | انجام شده |
| D-V3 | پارامترهای V2 در LabState با پیش‌فرض خنثی | ۲۰۲۶-۱۲-۱۳ | طبقه/مجاورت، پنجره باز/پرده، یونیت خارجی، ولتاژ/PF/کابل، مود cool/dry/fan، پریست دستگاه از DB ‏(null = UNKNOWN بدون حدس) | انجام شده |
| D-V4 | صحنه سه‌بعدی اصلی در وب (Three.js)، Streamlit پیش‌نمایش | ۲۰۲۶-۱۲-۱۳ | ساختمان پارامتریک رویه‌ای + GLB؛ خورشید NOAA موجود (نه SunCalc)؛ کلیک روی جزء = فوکوس کنترل؛ پخش نتیجه JS با سرعت ×؛ fallback رویه‌ای هنگام خطای GLB | انجام شده |
| D-V5 | سخت‌افزار خارج از این دور | ۲۰۲۶-۱۲-۱۳ | ‏R10 ‏(PlatformIO) و R11b ‏(خرید/HIL/measure) طبق برنامه قبلی باقی‌اند؛ همه خروجی‌ها SIMULATED/ASSUMED | انجام شده |

## ۲. determinands در انتظار

| # | تصمیم در انتظار | توضیحات | تاریخ هدف |
|---|--------------|----------|-----------|
| P-01 | تنظیم MPC weights | energy_weight/comfort_weight برای جلوگیری از خاموش شدن AC | PHASE 4 |
| P-02 |initialize Git repository | نیاز به تأیید کاربر برای commit اولیه | PHASE 1 |
| P-03 | اتصال GitHub خصوصی | نیاز به تأیید کاربر | PHASE C1 |
| P-04 | اتصال Cloudflare | نیاز به تأیید کاربر | PHASE C4 |
| P-05 | انتخاب تجهیزات اندازه‌گیری kWh | در صورت Toll BOM | PHASE 6 |

## ۳. توسعه‌دهنده‌های ثبت‌شده در決定 لاگ

- connects enhanced AC models to simulation loop
- integrates real EPW Kashan weather data
- adds free cooling (economizer) option
- adds controller-type scenarios (legacy/pid/mpc)
- cleans ruff lint and format

## ۴. تصمیم‌های حرفه‌ای‌سازی (از ۲۰۲۶-۱۲-۱۱)

| شناسه | تصمیم | دلیل/شاهد | تاریخ |
|------|-------|-----------|-------|
| D-F3-EPW | اصلاح ترتیب فیلدهای تابش EPW در پارسر به مشخصات رسمی (۱۴=Global، ۱۵=Direct Normal، ۱۶=Diffuse؛ روشنایی‌ها و فیلدهای انتهایی نیز اصلاح شدند) | کراس‌چک pvlib در فاز ۳ چرخش فیلدها را آشکار کرد؛ اعداد `main.py` عمداً تغییر می‌کنند و این اصلاح باگ است نه رگرسیون | ۲۰۲۶-۱۲-۱۱ |
| D-F3-PMV | PMV اصلی از pythermalcomfort (Fanger، ASHRAE 55-2023) و fallback خطی فقط هنگام نبود کتابخانه | بردار مرجع ۲۵°C/۵۰٪: واقعی PMV=0.08 در برابر تقریبی 0.25 | ۲۰۲۶-۱۲-۱۱ |
| D-F3-PSY | استفاده از `GetTDewPointFromHumRatio(t, w, p)` به‌جای فراخوانی ناموجود `GetDPFromHumRatio` | PsychroLib 2.5 این نماد را ندارد؛ خطا قبلاً در fallback پنهان می‌شد | ۲۰۲۶-۱۲-۱۱ |
| D-F4-ISO | مشتق‌سازی UA از ISO 6946 فقط opt-in (`ua_derivation="iso6946"`)؛ پیش‌فرض `direct` و UA=180 تاریخی | تغییر پیش‌فرض یعنی تغییر همه اعداد مبنا بدون داده واقعی؛ ورودی‌های مصالح `ASSUMED` می‌مانند | ۲۰۲۶-۱۲-۱۲ |
| D-F4-2R2C | 2R2C پشت همان رابط `step` و پیش‌فرض خاموش؛ برتری ادعا نمی‌شود (در کراس‌چک EnergyPlus فعلاً MAE بدتر: 6.018 در برابر 5.605) | Decision D-E نقشه راه؛ بازنویسی موتور ریسک رگرسیون داشت | ۲۰۲۶-۱۲-۱۲ |
| D-F4-MAP | نقشه DOE-2 biquadratic + درون‌یابی دوخطی datasheet هر دو opt-in روی `ACPerformanceMap`؛ پیش‌فرض None یعنی مسیر derating خطی legacy | اعداد موجود مبنای مقایسه‌اند؛ دیتاشیت واقعی در فاز داده (۲) جایگزین می‌شود | ۲۰۲۶-۱۲-۱۲ |
| D-F4-EP | باینری EnergyPlus فقط ابزار توسعه است (هرگز runtime) و خروجی `results/energyplus_xcheck/` gitignored شد؛ IDF پس از ۲۱ خطای Severe با ساختار ExampleFiles بازنویسی شد | کراس‌چک واقعی اولین اجرای موفق را داد؛ اختلاف MAE عمدتاً از نبود زاویه تابش خورشیدی است — رفع در فاز ۳ دستورالعمل مادر با دروازه MAE | ۲۰۲۶-۱۲-۱۲ |
| D-SOLAR | پروجکشن زاویه تابش روی صفحه پنجره (NOAA + ‏DNI·max(0,cosθ)‏) با `use_solar_incidence=True` پیش‌فرض شد؛ دروازه EnergyPlus: MAE ‏5.605→2.338°C (144h). مسیر production در `simulation.py` هنوز GHI تجمیعی از wrapper سازگاری می‌گیرد و اعداد `main.py` عمداً ثابت ماندند؛ سیم‌کشی DNI/DHI/timestamp به بازکاری بنچمارک Phase 6 موکول شد | اصلاح بدون تغییر سایلنت اعداد مبنا؛ حالت legacy با `use_solar_incidence=False` و fallback برای timestamp نامعتبر حفظ شد | ۲۰۲۶-۱۲-۱۲ |
| D-P5-WEATHER | رجیستری `WEATHER_PROFILES` در `epw_parser.py` منبع واحد پروفایل‌هاست (۶ شهر TMYx ‏2011–2025، باندل کامل ZIP مانند کاشان)؛ `LabState.weather_profile` فقط نام را حمل می‌کند (پیش‌فرض `kashan`) و برابری نام‌ها با تست قفل است؛ `run_all` پروفایل را از آرگومان صریح > کانفیگ > kashan حل می‌کند | پیش‌فرض kashan اعداد `main.py` را byte-identical نگه می‌دارد؛ مسیر نسبت به ریشه ریپو حل می‌شود تا وابستگی به cwd حذف شود؛ `load_kashan_weather()` برای سازگاری delegate ماند | ۲۰۲۶-۱۲-۱۲ |
| D-P5-TARIFF | فقط هزینه تأمین پایه توانیر ۱۴۰۵ ‏(13256 ریال/kWh، ابلاغیه 1404/110406/100 از 1405/02/01) با برچسب `REFERENCE_DATA` در `acsim/tariff.py` پیاده شد؛ جداول پلکانی خانگی (الگوی مصرف/مناطق گرمسیر) فاز 5b است و هیچ ضریبی جعل نمی‌شود | واکشی مستقیم qavanin.ir با دیوار ریدایرکت مواجه شد؛ متن کامل ابلاغیه از آینه hoghogh.ai و PDF نامه وزارت نیرو بازیابی و در SOURCE_REGISTRY ثبت شد؛ کارخانه صریحاً «نه قبض نهایی» را مستند می‌کند | ۲۰۲۶-۱۲-۱۲ |
| D-P5B-TARIFF | جداول زیر الگو (بند ۱-۱ ابلاغیه) با `household_tariff_1405` پیاده شدند؛ جداول پرمصرف (بند ۱-۲) به فاز 5c موکول شدند و مصرف بالاتر از حد جدول خطای صریح می‌دهد | ضرایب بند ۱-۱ در هر دو آینه (hoghogh و PDF نامه) یکسان تطبیق داده شدند؛ ضریب‌های اعمال تعرفه بند ۱-۲ بین آینه‌ها ناسازگارند (0.78 در برابر 0.876) و تا تطبیق با متن رسمی qavanin نباید وارد کد شوند | ۲۰۲۶-۱۲-۱۲ |
| D-R6-SOLAR | سیم‌کشی production در R6: رکوردهای دارای DNI/DHI واقعی (EPW) با timestamp، رطوبت، نقطه شبنم، فشار و باد به `EnhancedRoom` می‌رسند تا پروجکشن زاویه تابش واقعاً در `run_case` فعال شود؛ رکوردهای فقط-GHI (CSV) مسیر legacy قبلی را بی‌تغییر نگه می‌دارند و `solar_gain_w_peak` فقط در مسیر synthetic/legacy مصرف می‌شود. فلگ opt-out با `room.use_solar_incidence=False` (و LabState) حفظ شد؛ پارامترهای پنجره/جهت/سایه و latitude/longitude از کانفیگ می‌آیند (پیش‌فرض config.json اصلی: پنجره 4m² جنوبی هم‌راستا با IDF کراس‌چک؛ LabState پیش‌فرض 2m² دارد — هر دو ASSUMED). اعداد main.py عمداً تغییر کردند و جدول قبل/بعد در docs/BENCHMARK_RESULTS.md منتشر شد | دروازه EnergyPlus با باینری 26.2.0 و همان IDF/EPW دوباره اجرا شد: MAE برابر 2.338°C بدون بدترشدن؛ harness کراس‌چک از glob الفبایی (که پس از فاز ۵ اهواز را برمی‌گزید) به مسیر صریح کاشان در رجیستری اصلاح شد؛ محور زمان رکوردها برای EPWهای TMYx با پرش سال بین ماه‌ها مقاوم شد (وقتی timestampها یکنوا افزایشی نیستند فاصله ساعتی اندیسی رکوردها به کار می‌رود، وگرنه درون‌یابی دوپورگی (bisect) روی زمان‌های نامرتب خراب می‌شد؛ با تست رگرسیون) | ۲۰۲۶-۱۲-۱۳ |
| D-R6-TZ | محدودیت شناخته‌شده: timestamp رکوردهای EPW هنگام محاسبه موقعیت خورشید NOAA منطقه زمانی ندارد و naive به‌صورت UTC تفسیر می‌شود؛ اصلاح آن با offset هدر EPW (+3.5) روی همان کراس‌چک MAE را از 2.338 به 2.409°C رساند (+0.071) و میانگین بایاس تقریباً ثابت ماند (34.00 در برابر 34.06°C در برابر EP برابر 32.11). اصلاح در R6 اعمال نشد چون دروازه طرح «بدتر نشدن از 2.338» بود؛ رفع آن کار فیزیکی جداگانه با دروازه خودش است | اندازه‌گیری مستقیم روی سری ذخیره‌شده اجرای EnergyPlus مورخ 2026-12-12 و تأیید با اجرای مجدد باینری | ۲۰۲۶-۱۲-۱۳ |
| D-R7-PID | ارتقاهای PID (derivative-on-measurement + فیلتر مشتق مرتبه‌اول با tau) opt-in شدند و پیش‌فرض مستند همان قانون قدیمی (derivative-on-error بدون فیلتر) ماند تا اعداد main.py ثابت بمانند؛ gains از بخش config با برچسب ASSUMED می‌آیند و LabState هم آن‌ها را حمل می‌کند | قاعده طرح «تغییر عددی main.py فقط R6»؛ تست kick نقطه تنظیم و تضعیف اسپایک فیلتر سبز | ۲۰۲۶-۱۲-۱۳ |
| D-R7-MPC | بهینه‌ساز SLSQP‏ (scipy) با قیود خطی صریح نرخ تغییر و قفل گام اول ‏min-on/min-off به‌صورت opt-in (`mpc.optimizer="slsqp"`)؛ پیش‌فرض `grid` قدیمی و کف ایمنی اتاق داغ (60/85%) بدون رگرسیون حفظ شدند؛ قیمت نهایی انرژی در تابع هدف opt-in با نرمال‌سازی بر پایه 13256 ریال (`ASSUMED` حاشیه‌ای). قیود سوئیچینگ گام‌های بعدی relaxation پیوسته‌اند و صریحاً مستندند، نه ادعای MILP | مقایسه کانونیکال: SLSQP انرژی بیشتر (+2.7 تا +2.9%) با آسایش یکسان و استارت اینورتر کمتر (10→2) — هیچ ادعای صرفه‌جویی؛ اعداد main.py با پیش‌فرض grid دقیقاً ثابت ماندند | ۲۰۲۶-۱۲-۱۳ |
| D-R7-MORRIS | غربال Morris با پیاده‌سازی numpy-only در `acsim/sensitivity.py` (seed ثابت 20261212)؛ SALib به وابستگی‌ها اضافه نشد تا زنجیره تأمین uv دست‌نخورده بماند | رتبه‌بندی غربال: UA و نقطه تنظیم غالب‌اند، horizon کم‌اثرترین؛ همه وزن‌ها ASSUMED می‌مانند تا کالیبراسیون واقعی R11b | ۲۰۲۶-۱۲-۱۳ |
| D-R8-EP | کراس‌چک EnergyPlus به سه سناریو تعمیم یافت: کاشان ژوئیه (1R1C ‏MAE=2.338 و 2R2C ‏MAE=2.591)، بندرعباس هفته گرم (MAE=2.236) و مشهد هفته سرد (MAE=7.478) با IDF اقتباس‌شده از همان قالب (Site:Location/RunPeriod از هدر EPW) | بایاس بزرگ مشهد عمدتاً اختلاف ساختاری است: کف ثابت 18°C در IDF در برابر نبود کوپل زمین در acsim؛ در cold week دمای ناحیه EP گرم‌تر می‌ماند. بدون ادعای رفع نقص | ۲۰۲۶-۱۲-۱۳ |
| D-R8-CAL | بازیابی پارامتر مصنوعی شناخته‌شده (UA=260، ظرفیت=6500) با least_squares خطای زیر 1e-9٪ داد؛ این فقط اعتبارسنجی کد کالیبراسیون است. متریک‌های G14 با آستانه‌های ثانویه فعلی (hourly ‏|NMBE|≤10%/CVRMSE≤30%؛ monthly ‏5%/15%؛ dof=n−p) گزارش شدند و سطح شواهد ارتقا نیافت | متن رسمی ASHRAE Guideline 14 در محیط موجود نیست | ۲۰۲۶-۱۲-۱۳ |
| D-R9-UI | شکستن تدریجی app.py به بسته dashboard_ui (helpers/charts/lab_helpers) پشت AppTest؛ توابع صفحه در app.py ماندند تا رفتار حفظ شود. سلکتور پروفایل EPW شش شهر در شبیه‌سازی (run_all weather_profile) و آزمایشگاه (LabState.weather_profile، شروع رکورد 4704، کش lru) وصل شد؛ پیش‌فرض آزمایشگاه همچنان سنتیک است. پریست‌های تعرفه ۱۴۰۵ در آزمایشگاه: تأمین تخت 13256 (REFERENCE_DATA) و خانگی پلکانی با ماشین‌حساب ماهانه؛ وب: householdTariff1405 عین باندهای پایتون با parity نود، و انتخاب شهر فقط مختصات ASSUMED را تنظیم می‌کند چون EPW در مرورگر بارگذاری نمی‌شود (سنتتیک سینوسی می‌ماند) | اعداد main.py و موتور دست‌نخورده‌اند (تغییر فقط لایه UI)؛ AppTest هر ۹ صفحه و parity JS/پایتون سبز؛ بیلد Pages موفق و خروجی commit نمی‌شود (CI بازتولید) | 2026-12-13 |
| D-R10-KELON | پروتکل KELON168 (حالت ۲۱ بایتی = بخش‌های 6+8+7 بایتی، Sum1 روی بایت‌های 2..12 و Sum2 روی 14..19) به‌صورت serialize-only در `acsim/ir/kelon.py` پیاده و در رجیستری ثبت شد (`KELON168`)؛ رکورد Kelon K24INKH در دیتابیس دستگاه از `null` به `KELON168` ارتقا یافت. دمای هدف به بازه 16..31°C محدود است (`KELON168_MAX_TEMP_C=31`، بالاتر از سقف عمومی 30 در اسکچ ESP32) و مقادیر خارج بازه خطای صریح می‌دهند، نه clamp خاموش | منبع: IRremoteESP8266 ‏v2.9.0 ‏(`ir_Kelon.h`: ‏`kKelon168StateLength=21`، ‏`kKelon168AutoTemp=0x1E`)؛ بردار فریم دقیق cool/25/auto در تست قفل شد. ارسال فیزیکی IR همچنان نیازمند سخت‌افزار و HIL (R11b) است | ۲۰۲۶-۱۲-۱۳ |
| D-R10-PIO | فریم‌ور ESP32 به پروژه PlatformIO واقعی مهاجرت کرد (`firmware/esp32_ac_node/platformio.ini`، دو env به نام‌های `dht22` و `sht31` با پرچم‌های USE_DHT22/USE_SHT31؛ پلتفرم `espressif32 @ ~9.0.0`، ‏IRremoteESP8266 ‏2.9.0، ‏ArduinoJson ‏^7.2.0). همه فرستنده‌ها واقعی‌اند (از جمله `sendKelon168` و فرستنده خام Hisense AUD با تایمینگ‌های ToniA) و stubهای کامنت‌شده حذف شدند؛ گارد WDT ‏ESP-IDF 5 با `esp_arduino_version.h` جدا شده است | قرارداد تست‌های `test_firmware_contract` و تست جدید `test_r10_platformio` سبز؛ **کامپایل محلی PlatformIO ‏6.2.0 موفق** (هر دو env ‏SUCCESS، ‏2026-12-13؛ خطاهای واقعی `sendCarrierAC64`/`sendMidea` مقدارمحور و ternary تله‌متری در مسیر اصلاح شدند) و جاب `firmware` در CI اضافه شد. ارسال فیزیکی IR همچنان R11b است | ۲۰۲۶-۱۲-۱۳ |
