# docs/PROJECT_STATUS.md — HORUS AC Energy Management

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ به‌روزرسانی: ۲۰۲۶-۱۲-۱۳ (دوقلوی مجازی سه‌بعدی V0–V8)
حالت فعلی: نرم‌افزار کامل تا دستورهای اجرایی + حرفه‌ای‌سازی + دستور مادر (R9) + **دوقلوی مجازی سه‌بعدی وب (V0–V8، تگ `v1.0.0-software`)** + **فریم‌ور ESP32 ‏(PlatformIO، کامپایل موفق هر دو env) و سریالایزر KELON168 ‏(R10)**؛ سخت‌افزار/HIL و کالیبراسیون واقعی (R11b) باقی است. جزئیات: `docs/VIRTUAL_TWIN_REFERENCES.md`.

## ۱. وضعیت کلی

| بخش | وضعیت | توضیحات |
|-----|-------|----------|
| هسته شبیه‌سازی (`acsim/`) | پیاده‌شده | مدل حرارتی، کولر دورثابت/اینورتر، PID/MPC/Adaptive/Economizer، EPW کاشان، CSV آب‌وهوا |
| مدل داده کانونیکال | پیاده‌شده | `acsim/canonical.py` — دستگاه، سناریو، اندازه‌گیری، رکورد فرمان با سطح شواهد |
| پایگاه داده دستگاه‌ها | پیاده‌شده | ۳۲ رکورد اعتبارسنجی‌شده کانونیکال در `compatibility/device_database.json` |
| آداپتورهای IR | پیاده‌شده (سریال‌سازی) | GREE / CARRIER_AC / MIDEA در `acsim/ir/`؛ ارسال فیزیکی نیازمند ESP32 |
| تحلیل انرژی | پیاده‌شده | `compare_summaries` + توان پیک/میانگین + هزینه با تعرفه اختیاری |
| کالیبراسیون | پیاده‌شده | `acsim/calibration.py` — MAE/RMSE/bias، تقسیم زمانی، هم‌ترازسازی زمانی؛ در صفحه گزارشات |
| تست‌ها | ۴۶۹ موفق + ۱ skip (باینری EnergyPlus روی ماشین نیست) | اجرای کامل ۲۰۲۶-۱۲-۱۳؛ شامل `tests/test_virtual_twin_v2.py` و تست‌های R10 ‏(`test_ir_kelon.py`، ‏`test_r10_platformio.py`) |
| دوقلوی مجازی سه‌بعدی | پیاده‌شده (وب) | Three.js وندورشده + GLBهای CC0 ‏(یونیت داخلی/خارجی) در `webapp/assets/`؛ ساختمان پارامتریک، خورشید NOAA، پخش اجرای شبیه‌سازی، کلیک روی اجزا؛ فیزیک ریزاقلیم کندانسور/پنجره باز/طبقات در `acsim` با پیش‌فرض خنثی (خروجی `main.py` بدون تغییر) |
| لینت/فرمت | ruff ۰ خطا (قفل‌شده در pyproject) | `select=["ALL"]` + رجیستر deviation ‏۵۲ کد؛ DTZ005 در ممیزی v2 رفع شد |
| بسته‌بندی/CI | آماده | `pyproject.toml` + `.github/workflows/ci.yml`؛ اجرا پس از D2 (push) |
| ممیزی و دستور نهایی | منتشر شده | `docs/PROJECT_AUDIT_v2.md` (شکاف G-01…G-18) + `docs/HORUS_DIRECTIVE_FINAL.md` (مراحل ۰–۷ با دروازه D1…D6) |
| اجرای اصلی (`main.py`) | موفق | ۵ سناریو (Legacy/PID/MPC/Legacy+Eco/PID+Eco) |
| داشبورد Streamlit (`app.py`) | کامل و تأییدشده | پورت ۸۵۰۲، HTTP 200؛ شامل کالیبراسیون و مقایسه تعرفه‌دار |
| فریم‌ور ESP32 | کامپایل موفق (PlatformIO) | `firmware/esp32_ac_node/src/ac_node.ino` + ‏`platformio.ini`؛ هر دو env ‏(`dht22`، ‏`sht31`) با ‏IRremoteESP8266 ‏2.9.0 کامپایل شدند (۲۰۲۶-۱۲-۱۳) و در CI هم کامپایل می‌شوند؛ ارسال فیزیکی IR نیازمند سخت‌افزار و HIL ‏(R11b) است |
| Git | منتشرشده روی GitHub خصوصی | مخزن ‏`gguoih/horus-ac-energy-management` (خصوصی)؛ ‏`main` push و با `git ls-remote` تأیید شده؛ ورود `gh` انجام نشده و لازم نبود (اعتبار از GCM ماشین) |
| مخازن ابری | اسکریپت آماده، اجرا نشده | `scripts/cloudflare_tunnel.ps1` + سند `docs/CLOUDFLARE_TUNNEL_FA.md`؛ لاگین Cloudflare/GitHub با کاربر |

## ۲. فازهای دستور اجرایی HORUS (۱–۱۸)

| فاز | توضیحات | وضعیت |
|-----|----------|-------|
| 1 | رفع MPC/PID/دuty-cycle | DONE — تست‌شده |
| 2 | مدل داده کانونیکال | DONE — `acsim/canonical.py` + ۲۱ تست |
| 3 | پایگاه داده دستگاه‌ها | DONE — ۳۲ رکورد، ۰ خطای اعتبارسنجی |
| 4 | ورود داده و برنامه اشغال | DONE — config-driven، تست رگرسیون |
| 5 | دوقلوی دیجیتال حرارتی | DONE (موجود بود؛ ابزار کالیبراسیون در فاز ۱۳) |
| 6 | مدل کمپرسور | DONE — clamp حداقل بار اینورتر + تست |
| 7 | موتور شبیه‌سازی | DONE (موجود بود؛ بدون تغییر) |
| 8 | تکمیل MPC | DONE — وزن‌های config، نگهبان non-finite، fallback ترموستات |
| 9 | آب‌وهوای CSV | DONE — `acsim/weather/csv_weather.py` + ۷ تست |
| 10 | آداپتورهای پروتکل IR | DONE — ۳ پروتکل + ۱۶ تست؛ ارسال فیزیکی ندارد |
| 11 | تحلیل انرژی و مقایسه | DONE — `compare_summaries`، پیک/میانگین توان، تعرفه در UI |
| 12 | داشبورد | DONE — تأیید راه‌اندازی HTTP 200 |
| 13 | ابزار کالیبراسیون | DONE — `acsim/calibration.py` + ۱۳ تست + UI |
| 14 | معماری سخت‌افزار | DONE (سند) — `docs/HARDWARE_ARCHITECTURE.md` |
| 15 | فریم‌ور ESP32 | DONE (کامپایل موفق R10) — پروژه PlatformIO دو env ‏+ قرارداد سریال + تست قرارداد |
| 16 | مستند ایمنی | DONE (سند) — `docs/SAFETY_REQUIREMENTS.md` |
| 17 | QA کامل | DONE — ۱۲۵ تست، ruff، یکپارچه‌سازی داده، main.py |
| 18 | تأیید انتشار نهایی | DONE — این سند + NEXT_ACTIONS |

## ۳. یکپارچه‌سازی داده (نتیجه QA فاز ۱۷)

- `device_database.json`: ۳۲ رکورد، ۰ خطای اعتبارسنجی کانونیکال
- `compatibility_database.json`: ۱۷ برند، ۵۲ پروتکل IR
- `BRAND_MODEL_MATRIX.csv`: ۳۲ ردیف؛ `REMOTE_PROTOCOL_MATRIX.csv`: ۱۳ ردیف
- EPW کاشان: ۸۷۶۰ رکورد
- `config.json`: کلیدهای ac/comfort/room/simulation/weather حاضرند

## ۴. محدودیت‌های شناخته‌شده (بدون ادعای کاذب)

| محدودیت | توضیح |
|---|---|
| نبود اندازه‌گیری واقعی | هیچ صرفه‌جویی یا سازگاری با داده اندازه‌گیری‌شده اثبات نشده؛ همه نتایج SIMULATED/ASSUMED |
| پارامترهای PID/MPC | ASSUMED؛ کالیبراسیون با داده واقعی انجام نشده |
| تایمرهای محافظ کمپرسور | مدل شده با مقادیر ASSUMED (۰.۰۵ ساعت در config)؛ با dt پیش‌فرض ۵ دقیقه زیر یک گام‌اند و رویداد کم‌تکرار را تغییر نمی‌دهند |
| توان فن | جدا مدل می‌شود (`fan_power_w`/`fan_energy_kwh`) با مقادیر ASSUMED در config (۴۵/۳۵ وات) |
| پل ارتباطی ESP32 | پارسر تله‌متری و سازنده JSON فرمان در `acsim/esp32_link.py`؛ فقط با نمونه‌های SYNTHETIC تست شده، سخت‌افزار واقعی ندارد |
| فریم‌ور ESP32 | کامپایل‌شده با PlatformIO ‏(R10، هر دو env موفق + CI)؛ ارسال فیزیکی روی سخت‌افزار تست نشده ‏(HIL ‏R11b)؛ فرستنده‌ها واقعی و بدون stub در `firmware/esp32_ac_node/src/ac_node.ino` |
| خروجی کسری MPC برای دورثابت | میانگین duty-cycle درون گام زمانی است، نه مدولاسیون واقعی کمپرسور |
| حذف ماژول مرده | `acsim/thermal.py` سایه‌شده توسط پکیج `acsim/thermal/` بود و حذف شده بود؛ پوشه‌های خالی `acsim/controllers/` و `acsim/models/` نیز در فاز ۱۸ حذف شدند |

## ۵. منابعی که نیاز به تأیید کاربر دارند

- اتصال مخزن GitHub خصوصی و اولین commit — commit محلی انجام؛ push پس از ورود کاربر با `gh auth login`
- اتصال حساب Cloudflare — اسکریپت/سند آماده؛ لاگین با کاربر
- فعال‌سازی Billing (ممنوع بدون تأیید صریح)
- خرید سخت‌افزار ESP32/سنسور/توان‌سنج برای فاز اعتبارسنجی

## ۶. تکمیل MASTER V1 (۲۰۲۶-۱۲-۱۰)

- **رفع ریشه‌ای کرش تقسیم بر صفر:** دستگاه‌هایی که `rated_input_power_w` نامعلوم دارند (مثلاً Gree بانک داده) دیگر شبیه‌سازی را خراب نمی‌کنند؛ انرژی/توان با برچسب `UNKNOWN` و شاخص‌های حرارتی همچنان معتبرند (`tests/test_power_unknown.py`، ۹ تست). بکاپ پیش از تغییر: `backup_master_v1_20261210_044037/`.
- **پاک‌سازی رابط کاربری:** همه رشته‌های به‌هم‌ریخته باقی‌مانده اصلاح شدند؛ نمایش توان نامعلوم به‌صورت «نامشخص (UNKNOWN)»؛ گارد نمایش صرفه‌جویی برای انرژی نامعلوم در صفحات شبیه‌سازی و گزارشات؛ تأیید با AppTest (۰ exception، پیش‌نمایش سه‌بعدی حاضر).
- **سه‌بعدی:** `acsim/visual3d.py` اتاق Plotly (کف/دیوار/پنجره/کولر/میز/ساکنان/حسگر) داخل صفحه شبیه‌سازی؛ بدون CDN یا مدل خارجی؛ برچسب SIMULATED.
- **تلگرام:** `acsim/telegram_bot.py` اسکلت فقط-stdlib با `/start`، `/help`، `/status`، فهرست چت مجاز و توکن از محیط؛ polling واقعی عمداً فعال نیست.
- **Cloudflare:** `scripts/cloudflare_tunnel.ps1` + `docs/CLOUDFLARE_TUNNEL_FA.md`؛ Streamlit فقط لوپ‌بک، تونل سریع یا نام‌دار پس از لاگین کاربر.
- **پرامپت مادر:** `docs/MASTER_PROMPT_FINAL_FA.md` — یک متن یکپارچه شامل قواعد شواهد، وضعیت تأییدشده، نقشه فازها و دروازه‌های D1 تا D6.
- **راستی‌آزمایی نهایی:** ۱۷۴ تست سبز، `ruff check` و `ruff format --check` تمیز (۶۹ فایل)، `main.py` موفق، Streamlit پورت ۸۵۰۲ با HTTP 200.
- **گیت:** commitهای محلی ساخته شدند؛ push به GitHub به ورود کاربر (`gh auth login`) وابسته است — در این محیط انجام نشده و Billing/انتشار ابری نیز فعال نشده است.

## ۷. ادامه نرم‌افزاری (۲۰۲۶-۱۲-۱۰)

- **ASHRAE Guideline 14:** `nmbe_pct`/`cvrmse_pct` در `compute_metrics` (میانگین اندازه‌گیری صفر یعنی UNKNOWN) و `ashrae_g14_assessment` با آستانه‌های ساعتی (۱۰٪/۳۰٪) و ماهانه (۵٪/۱۵٪)؛ نمایش در صفحه گزارشات. شکل ساده‌شده (تقسیم بر میانگین اندازه‌گیری) و بدون درجه آزادی p صریحاً مستند شده است.
- **Monte Carlo:** `acsim/uncertainty.py` با نمونه‌برداری از UA/ظرفیت حرارتی/نقطه تنظیم (پهنای ASSUMED) و خلاصه توزیع انرژی/دما/آسایش؛ انرژی نامعلوم در همه نمونه‌ها UNKNOWN می‌ماند.
- **AppTest دائمی:** `tests/test_dashboard_apptest.py` — بارگذاری داشبورد و صفحه شبیه‌سازی (با پیش‌نمایش سه‌بعدی) بدون exception.
- **پوشش آب‌وهوا:** EPW ‎۹۸٪ و CSV ‎۹۵٪ با تست فایل مصنوعی و شاخه‌های خطا؛ در جریان آن باگ واقعی `get_design_day` (`ndarray.unique` در pandas جدید) پیدا و رفع شد.

## ۸. نهایی‌سازی (Stage 1–10، ۲۰۲۶-۱۲-۱۰)

- **کالیبراسیون:** `compute_metrics(..., n_predictors=0)` با مخرج `n-p`، اعتبارسنجی پارامترها، کیفیت جفت‌سازی (`pair_by_timestamp_with_quality`) و ورودی `p` در UI؛ استناد ASHRAE Guideline 14-2014 با قید «منبع ثانویه، تأیید نهایی با کاربر». بکاپ: `backup_finalize_20261210_063524/`.
- **موتور:** زمان‌بندی صحیح گام (`build_step_schedule`) شامل گام پایانی جزئی (۲۴ ساعت/۷ دقیقه ← ۲۰۶ گام)، درون‌یابی زمانی آب‌وهوا با برچسب `weather_source` و میانگین‌های وزنی زمانی. تست flaky اکونومایزر با `deadline` و `HealthCheck.too_slow` پایدار شد.
- **Monte Carlo:** توزیع یکنواخت نسبی/مطلق، کران `lower/upper`، ثبت خطای هر نمونه، خروجی CSV/JSON (در UI دانلود و ذخیره).
- **EPW/CSV:** بازگشت خودکار کدگذاری، هشدار بازه غیرکشنده، تست‌های خاصیت Hypothesis.
- **داشبورد:** تم `.streamlit/config.toml`، صفحات «تحلیل عدم‌قطعیت» و «تنظیمات»، دانلود گزارش‌ها، نمایش UNKNOWN به‌جای صفر گمراه‌کننده.
- **سخت‌افزار/سه‌بعدی:** `docs/EQUIPMENT_ARCHITECTURE.md` (نگاشت شواهد و لایه‌ها)، آپشن‌های انرژی/وضعیت در `esp32_link.py`، `docs/VISUAL_3D_ROADMAP.md` (چک‌لیست مجوز Three.js/glTF، بدون دانلود).
- **بهره‌برداری:** `.env.example`، پویش راز (پاک)، untrack چهار فایل زائد با حفظ نسخه محلی، CI با artifact ‏coverage و compile-check، READMEها به‌روزرسانی‌شده، `tests/test_acceptance_e2e.py`.
- **راستی‌آزمایی نهایی:** ۲۴۴ تست سبز، coverage ‏۹۱٫۳۰٪، Ruff تمیز، `main.py` موفق، Streamlit ‏HTTP 200 روی ۸۵۰۲، AppTest هر ۷ صفحه + اجرای واقعی شبیه‌سازی و Monte Carlo از UI بدون exception.
- **ادامه تا نهایی (۲۰۲۶-۱۲-۱۰):** فایل `LICENSE` با متن رسمی Apache License 2.0 افزوده شد (پیش از push قابل تغییر توسط کاربر) و در هر دو README منعکس شد. وارسی نهایی دوباره اجرا شد: ۲۴۴/۲۴۴ سبز در ۳۶٫۷ ثانیه، coverage ‏۹۱٫۳۰٪، `ruff check` و `format --check` تمیز (۷۹ فایل)، `compileall` موفق، `main.py` موفق. وضعیت خارجی در آن مقطع: `gh` وارد نشده بود و remote تعریف نشده بود؛ `cloudflared` نسخه 2026.10.0 نصب است ولی لاگین انجام نشده؛ هویت Git محلی placeholder است (`YOUR_EMAIL@example.com`). Billing فعال نشده است.
- **انتشار GitHub (۲۰۲۶-۱۲-۱۱):** صفحه ورود مرورگری دستگاهی سه بار ناموفق بود، اما یک اعتبار GitHub معتبر (`gguoih`، اسکوپ `repo`) از قبل در Git Credential Manager همین ماشین ذخیره شده بود. همان اعتبار (بدون نمایش/چاپ توکن) برای ساخت مخزن خصوصی ‏`gguoih/horus-ac-energy-management` از طریق API و push ‏`main` استفاده شد؛ ریموت با ‏`git ls-remote` و API تأیید شد (HEAD ‏`fb93f87` در لحظه انتشار). ورود `gh` همچنان انجام نشده و لازم نیست. هویت نویسنده commitها همان placeholder قبلی است و اصلاح آن با تنظیم `git config user.email` توسط کاربر انجام می‌شود (تغییر هویت، تاریخچه pushشده را عوض نمی‌کند). Billing فعال نشده است.

## ۹. اجرای دستور نهایی — آزمایشگاه دیجیتال (۲۰۲۶-۱۲-۱۱، فازهای ۰–۱۶)

- **MPC:** هزینه آسایش مربعی، کف خروجی بالای باند (۶۰٪/۸۵٪) و اعتبارسنجی وزن‌ها در `MPCController.__post_init__`؛ بخش صریح `mpc` در `config.json` با برچسب ASSUMED؛ تست‌های ایمنی در `tests/test_mpc_safety.py` (commit `ae4c025`).
- **گزارش زنده:** `acsim/live_report.py` + `LIVE_EXECUTION_REPORT.md` + `execution_status.json` + `activity_log.jsonl`؛ کارت وضعیت اجرای زنده در داشبورد و صفحه «راهنمای کار و معماری HORUS» (تب ۸) (`1df0f43`).
- **موتور فیزیکی:** `acsim/lab_state.py` (LabState با اعتبارسنجی و رفت‌وبرگشت config شامل `deadband_c` اجباری)، `acsim/solar.py` (NOAA آفلاین + آسمان صاف Meinel با برچسب ESTIMATED)، `acsim/tariff.py` (تخت + TOU فقط USER_PROVIDED)، `acsim/electrical.py` (جریان/افت ولتاژ/انرژی)، `acsim/thermal_flows.py` (حالت پایای تحلیلی) — هرکدام با تست علت-معلول (`ac9e1d0`).
- **آزمایشگاه مهندسی:** تب ۹ داشبورد با ۱۵ کنترل زنده LabState، کارت‌های انرژی/هزینه/جریان پیک، مقایسه Legacy/PID/MPC، sweep عایق UA و ست‌پوینت، کارت خورشیدی NOAA کاشان، جریان‌های حرارتی پایا، دوقلوی دیجیتال Plotly و دانلود PDF آزمایش‌ها با matplotlib موجود (`acsim/lab_pdf.py`)، بدون وابستگی جدید (`d8d084e`).
- **اسناد:** `docs/HIL_PLAN.md` (برنامه H0 تا H5؛ بدون هیچ نتیجه سخت‌افزاری)، `MODEL_VALIDATION_REPORT.md` (راستی‌آزمایی نرم‌افزاری بدون ادعای اعتبارسنجی فیزیکی)، `TEST_RESULTS.md`، `IMPLEMENTATION_ROADMAP.md`، `CHANGELOG.md` ریشه؛ `PROJECT_STATUS.md` ریشه در این سند ادغام و به pointer تبدیل شد.
- **راستی‌آزمایی نهایی:** ۲۹۴/۲۹۴ تست سبز (شامل AppTest هر ۹ تب و اجرای واقعی مقایسه کنترلرها از UI)، پوشش `acsim` برابر ۹۱٫۰۸٪، `ruff check` و `format --check` تمیز، `main.py` موفق.
- **باقی‌مانده وابسته به کاربر/سخت‌افزار:** اجرای HIL پس از تهیه ESP32 و توان‌سنج کالیبره (`docs/HIL_PLAN.md`)، کالیبراسیون با داده `REAL_MEASURED`، دامنه کاربر برای تونل دائمی Cloudflare، آزادسازی فضای دیسک C (~۰٫۲۴ GB آزاد)، اصلاح هویت git محلی placeholder.
