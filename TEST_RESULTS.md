# TEST_RESULTS.md — نتایج آزمون‌ها

تاریخ اجرا: ۲۰۲۶-۱۲-۱۱
محیط: Windows، Python 3.13.8 (`.venv/`)
دستور: `.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider`

## نتیجه کلی

- **۳۴۸ passed، ۰ failed** (با و بدون coverage تکرار شد)
- پوشش کد `acsim`: **۹۱٫۵۶٪** (آستانه CI برابر ۸۰٪)
- `ruff check .`: ۰ خطا
- `ruff format --check .`: ۱۱۳ فایل تمیز
- `main.py`: موفق — ۵ سناریو در `results/` ذخیره شد
- **حرفه‌ای‌سازی فاز ۰ (انجماد پایه، ۲۰۲۶-۱۲-۱۱):** همان نتایج روی `6956c21` بازراستی‌آزمایی شد (۳۴۸ passed، پوشش ۹۱٫۵۶٪، main.py پنج سناریو)؛ تگ `v0.1.0-baseline`؛ فضای آزاد دیسک C: برابر ۱۱٫۸۲GB؛ اصلاح ادعاهای لایسنس IRremoteESP8266 به LGPL-2.1 و بازسازی `SOURCE_REGISTRY.md` بخش ۹.
- **دوقلوی مجازی V0–V8 (۲۰۲۶-۱۲-۱۳):** ۴۵۹ passed، ۱ skipped ‏(باینری EnergyPlus روی ماشین حاضر نیست؛ قبل از این تغییر هم skip بود — مسیر خورشیدی کراس‌چک دست‌نخورده و پیش‌فرض‌ها خنثی‌اند)، ۱۱ subtests؛ `ruff check`/`format` و `pyright acsim` صفر خطا؛ `main.py` خروجی بایت‌به‌بایت یکسان با نسخه قبلی (پیش‌فرض خنثی)؛ تست‌های جدید `tests/test_virtual_twin_v2.py` ‏(LabState v2، ΔT کندانسور، مود fan/dry، پنجره باز، مجاورت، برق/ولتاژ، پریست دستگاه، دارایی CC0 و کپی بیلد، parity نود JS↔Python و `node --check` ماژول سه‌بعدی)؛ دارایی‌های وب لوکال روی پورت ۸۸۷۷/۸۸۷۸ با HTTP 200 تأیید شدند. دروازه EnergyPlus روی این ماشین قابل اجرا نبود (باینری موجود نیست) — MAE قبلی 2.338°C کاشان مرجع می‌ماند و مسیرش تغییر نکرده است.
- **حرفه‌ای‌سازی فاز ۱ (زنجیره ابزار uv، ۲۰۲۶-۱۲-۱۱):** مهاجرت به uv + `uv.lock` متعهد (۱۵۲ بسته)؛ `pyproject.toml` تنها منبع نسخه‌ها (سقف‌های تست‌شده، `requires-python>=3.12`، ruff target py312)؛ `[tool.uv] package=false`؛ گروه dev با pytest/hypothesis/ruff/pyright/pre-commit؛ `requirements*.txt` خروجی `uv export`؛ CI مدرن (checkout@v5/setup-python@v6/setup-uv@v6، ماتریس ۳٫۱۲/۳٫۱۳، jobهای security با pip-audit و pages-build) + Dependabot؛ pyright basic روی `acsim` به ۰ خطا رسید (رفع ۴۸ خطای یکتا شامل گارد PsychroLib که در sync تمیز به‌صورت واقعی آشکار شد)؛ محیط تمیز `uv sync --locked` (بدون extra پژوهشی) → **۳۴۸ passed، پوشش ۹۱٫۲۱٪، ruff/format تمیز، pyright ۰ خطا، pip-audit بدون آسیب‌پذیری، main.py خروجی عددی یکسان با baseline**.
- **حرفه‌ای‌سازی فاز ۲ (بهداشت کد، ۲۰۲۶-۱۲-۱۱):** تست رگرسیون نبود PsychroLib (`tests/test_psychrolib_optional.py`، subprocess با blocker)؛ پاک‌سازی یونیکد بیگانه در کامنت/docstring چهار فایل (۲۳ خط؛ فقط کامنت، بدون تغییر منطق؛ استثنای مستند نماد SI یعنی Ω)؛ بازکار‌ی import در `app.py` (حذف ۱۷ stub مقدار None، پیام خطای صریح در لایه نمایش)؛ پروتکل `IRAdapter` در `acsim/ir/base.py` و حاشیه‌نویسی کامل `acsim/ir` + `acsim/solar.py` با دروازه ANN در CI؛ `docs/CODING_STYLE.md` و `CONTRIBUTING.md`؛ → **۳۴۹ passed، پوشش ۹۱٫۲۲٪، ruff/format/pyright/ANN سبز، AppTest هر ۹ تب سبز، main.py بدون تغییر عددی**.
- **حرفه‌ای‌سازی فاز ۳ (هارنس‌های مرجع، ۲۰۲۶-۱۲-۱۱):** افزودن pvlib 0.16.1 و pythermalcomfort 4.8.1 به extra پژوهشی (lock به‌روز)؛ تست تلرانس خورشید در برابر pvlib SPA برای کاشان (اختلاف واقعی ارتفاع ≤۰٫۰۰۶° و سمت ≤۰٫۰۱°؛ تلرانس تست ۰٫۱°/۰٫۵°) و تست read_epw؛ جایگزینی PMV تقریبی با Fanger واقعی ASHRAE 55-2023 از طریق pythermalcomfort (`pythermalcomfort.models.pmv_ppd_ashrae`، بردار مرجع ۲۵°C/۵۰٪ → PMV=0.08, PPD=5.1) با fallback خطی قبلی هنگام نبود کتابخانه؛ رفع باگ واقعی PsychroLib (`GetDPFromHumRatio` ناموجود → `GetTDewPointFromHumRatio(t,w,p)`؛ نقطه شبنم ۲۵°C/۵۰٪ = ۱۳٫۸۶°C)؛ هارنس EnergyPlus آماده (IDF + اسکریپت + تست skip-محافظ) ولی باینری هنوز دانلود نشده (شبکه کند) → تست skip و گزارش «در انتظار اجرا»؛ → **۳۵۵ passed، ۱ skipped (EnergyPlus)، پوشش ۹۱٫۴۹٪، ruff/format/pyright سبز**.
- **رفع باگ EPW (کشف‌شده توسط کراس‌چک pvlib، فاز ۳ — تغییر عددی در همه خروجی‌های شبیه‌سازی):** ترتیب فیلدهای تابش در پارسر برخلاف مشخصات رسمی EPW (فیلد ۱۴=Global، ۱۵=Direct Normal، ۱۶=Diffuse و روشنایی‌ها و فیلدهای دُم) چرخیده بود؛ اصلاح نگاشت در `acsim/weather/epw_parser.py` + تست ترتیب مشخصات در `tests/test_epw_parser.py` + تأیید مستقل با pvlib. اعداد `main.py` نسبت به baseline تغییر کردند (نمونه PID+Eco: ثابت مبنا ۲۳٫۷۳۱ kWh، اینورتر مبنا ۳۳٫۳۶۶ kWh)؛ این تغییر «اصلاح باگ» است نه رگرسیون و همه مقایسه‌های قبلی صرفه‌جویی با تابش چرخیده باید با احتیاط تفسیر شوند.

## شمارش تست به‌تفکیک فایل

| فایل تست | تعداد |
|----------|-------|
| tests/test_acceptance_e2e.py | 1 |
| tests/test_calibration.py | 23 |
| tests/test_canonical.py | 21 |
| tests/test_dashboard_apptest.py | 8 |
| tests/test_device_db.py | 9 |
| tests/test_electrical.py | 7 |
| tests/test_enhanced.py | 52 |
| tests/test_epw_parser.py | 8 |
| tests/test_esp32_link.py | 20 |
| tests/test_firmware_contract.py | 3 |
| tests/test_ir_protocols.py | 16 |
| tests/test_ir_lg.py | 11 |
| tests/test_ir_samsung.py | 12 |
| tests/test_ir_hisense.py | 14 |
| tests/test_ir_tcl.py | 15 |
| tests/test_lab_pdf.py | 2 |
| tests/test_lab_state.py | 6 |
| tests/test_live_report.py | 6 |
| tests/test_models.py | 9 |
| tests/test_mpc_safety.py | 5 |
| tests/test_pages_build.py | 2 |
| tests/test_power_unknown.py | 9 |
| tests/test_solar.py | 9 |
| tests/test_step_schedule.py | 10 |
| tests/test_tariff.py | 6 |
| tests/test_telegram_bot.py | 11 |
| tests/test_thermal_flows.py | 6 |
| tests/test_uncertainty.py | 19 |
| tests/test_visual3d.py | 8 |
| tests/test_weather_csv.py | 20 |
| **مجموع** | **348** |

## پوشش ماژول‌های جدید (این دستور اجرایی)

| ماژول | پوشش |
|-------|-------|
| acsim/lab_state.py | 93% |
| acsim/solar.py | 92% |
| acsim/tariff.py | 87% |
| acsim/electrical.py | 87% |
| acsim/thermal_flows.py | 83% |
| acsim/lab_pdf.py | 94% |
| acsim/live_report.py | 94% |
| **TOTAL (acsim)** | **91.56%** |

## نکات پوشش داشبورد

- `tests/test_dashboard_apptest.py` هر ۹ تب از جمله «آزمایشگاه مهندسی» را بدون exception بار می‌کند.
- مقایسه کنترلرها از UI آزمایشگاه واقعاً اجرا می‌شود و دکمه دانلود PDF در AppTest ظاهر می‌شود.
- اجرای کامل تست‌ها حدود ۴۰–۶۰ ثانیه طول می‌کشد؛ تست‌ها از شبکه و مرورگر واقعی استفاده نمی‌کنند.

## اجرای واقعی روی ماشین (Real Execution Run) — ۲۰۲۶-۱۲-۱۱

این بخش اجرای واقعی نرم‌افزار روی همین ماشین را ثبت می‌کند. همه خروجی‌های
شبیه‌سازی همچنان `SIMULATED` با پارامترهای `ASSUMED` هستند و این اجرا
**اعتبارسنجی فیزیکی/HIL نیست** (فازهای ۹ و ۱۰ همچنان مسدود بر سخت‌افزارند).

| گام | دستور/مسیر | نتیجه |
|-----|------------|-------|
| اجرای اصلی | `.venv/Scripts/python.exe main.py` | موفق — ۵ سناریو × ۴ ترکیب (۲۰ اجرا)؛ خروجی تازه در `results/` (`simulation_results.csv` ‏~۲۰۶ KB، `summary.json`، نمودارهای توان و دما) |
| سوییت تست | `.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider` | **۲۹۶ passed، ۰ failed** در ~۵۰ ثانیه |
| داشبورد زنده | `streamlit run app.py --server.port 8503 --server.headless true` | `GET /_stcore/health` → ‏200 ‏`ok`؛ ریشه داشبورد → ‏200؛ پس از بررسی سرور متوقف شد |
| نسخه وب عمومی | `https://gguoih.github.io/horus-ac-energy-management/` | ‏HTTP 200 با نشانگرهای نسخه تعاملی (`simulateCase`) |

نمونه نتایج اجرای واقعی (همه `SIMULATED`/`ASSUMED`، بدون ادعای صرفه‌جویی واقعی):
MPC دورثابت (baseline) ‏۲۱٫۳۰۲ kWh با شاخص آسایش ۰٫۰۰۰ °C·h — در عمل تأیید می‌کند
که اصلاح ایمنی MPC (فاز ۱ دستور) در اجرای کامل نیز برقرار است. در مقابل، اینورتر با
کنترلر Legacy ‏(baseline) شاخص آسایش ۱۸٫۳۲۰ °C·h داشت، درحالی‌که PID و MPC برای اینورتر
نزدیک صفر بودند.

## فاز ۴ حرفه‌ای‌سازی — ارتقای موتور فیزیکی (2026-12-12)

| مورد | نتیجه |
|----|-------|
| مشتق‌سازی ISO 6946 | ماژول جدید `acsim/thermal/envelope.py`؛ U از لایه‌ها (`REFERENCE_DATA`)، ورودی‌ها `ASSUMED`؛ انتخاب opt-in در LabState با `ua_derivation="iso6946"`؛ پیش‌فرض `direct` بدون تغییر |
| مدل 2R2C | `RoomParameters.use_2r2c` پشت همان `EnhancedRoom.step`؛ پیش‌فرض خاموش (1R1C)؛ آزمون هم‌ارزی پایای دقیق 1R1C≡2R2C سبز |
| نقشه DOE-2 | `BiquadraticCoefficients` + درون‌یابی دوخطی `DatasheetPoint` + برازش `fit_biquadratic_coefficients` در `enhanced_ac.py`؛ opt-in، پیش‌فرض legacy بدون تغییر عددی |
| CoolProp | `acsim/refrigerant.py` پشت فلگ `use_coolprop`؛ تست fallback با مسدودسازی import (ساب‌پروسس) سبز |
| EnergyPlus واقعی | باینری 26.2.0 دانلود/اجرا شد؛ IDF اصلاح (۲۱ Severe → اجرای موفق)؛ کراس‌چک هفته اول ژوئیه کاشان: 1R1C ‏MAE=5.605°C/RMSE=5.670/max=7.143 (144h)؛ 2R2C ‏MAE=6.018 — علت: نبود پروجکشن زاویه تابش در بار خورشیدی HORUS (نقص مستند، رفع آن در فاز ۳ دستورالعمل مادر برنامه‌ریزی شده) |
| LabState | فیلدهای `thermal_model`/`ua_derivation`/`wall_*` با اعتبارسنجی و رفت‌وبرگشت config؛ configهای قدیمی با پیش‌فرض سازگارند |
| کل سوئیت | **381 passed + 1 EnergyPlus passed با `ENERGYPLUS_BIN`** (در CI بدون باینری skip می‌شود)، coverage **91.14%** |
| lint/type | ruff check + format تمیز؛ pyright ‏0 خطا |
| `main.py` | PID+Eco بدون تغییر عددی نسبت به پس‌از-اصلاح-EPW فاز ۳ (ثابت‌دور baseline ‏23.731 kWh، اینورتر baseline ‏33.366 kWh) — مسیرهای پیش‌فرض byte-identical |
| تست‌های جدید | `tests/test_phase4_physics.py` (۲۶ تست) + تست EnergyPlus با پشتیبانی `ENERGYPLUS_BIN` |

## فاز ۵ دستورالعمل مادر — پروفایل‌های آب‌وهوا و تعرفه ۱۴۰۵ (2026-12-12)

| مورد | نتیجه |
|----|-------|
| پروفایل‌های EPW | رجیستری `WEATHER_PROFILES` (۶ شهر: کاشان پیش‌فرض، تهران، اهواز، بندرعباس، رشت، مشهد) در `acsim/weather/epw_parser.py` + `load_weather_by_profile`؛ هر فایل ۸۷۶۰ ردیف و ۰ خطای پارس با تست پارامتریزه قفل شد |
| سیم‌کشی | `LabState.weather_profile` + `run_all(weather_profile=...)` با اولویت آرگومان صریح > کانفیگ > kashan؛ `load_kashan_weather()` delegate ماند؛ مسیر پیش‌فرض نسبت به ریشه ریپو حل می‌شود (نه cwd) |
| تعرفه ۱۴۰۵ | `iran_tavanir_supply_cost_1405()` در `acsim/tariff.py`: ‏13256 ریال/kWh از 1405/02/01، برچسب `REFERENCE_DATA` (هزینه تأمین پایه، نه قبض پلکانی نهایی) |
| تست‌های جدید | `tests/test_weather_profiles.py` (۱۵ تست: ۶ پروفایل + رجیستری/LabState + دو تست یکپارچه `run_all` + کارخانه تعرفه)؛ اصلاح تست pvlib که اولین EPW الفبایی را برمی‌داشت (پس از افزودن شهرها مسیر کاشان صریح شد) |
| کل سوئیت | **400 passed، 1 skipped (EnergyPlus بدون باینری)، 5 subtests passed**؛ coverage ‏**91.20%** |
| lint/type | ruff check + format تمیز (132 فایل)؛ pyright ‏0 خطا |
| `main.py` | اعداد دقیقاً یکسان با baseline پیش از تغییر (Legacy ثابت baseline ‏22.480 kWh، PID+Eco ثابت baseline ‏23.731 kWh، اینورتر baseline ‏33.366 kWh) — پیش‌فرض kashan حفظ شد |

## مرحله R6 — سیم‌کشی DNI/DHI production و بنچمارک مبنا (2026-12-13)

| مورد | نتیجه |
|----|-------|
| سیم‌کشی تابش | `acsim/simulation.py`: سری آب‌وهوا (timestamp، DNI، DHI، رطوبت، شبنم، فشار، باد) به `WeatherConditions` و `Room.step_with_weather` پاس داده می‌شود؛ پروجکشن زاویه تابش در production فعال است. رکوردهای فقط-GHI (CSV) مسیر legacy را حفظ می‌کنند؛ opt-out با `use_solar_incidence=False` در کانفیگ و LabState |
| پارامترهای خورشیدی | `window_area_m2`/`window_orientation`/`shading_coefficient`/`latitude_deg`/`longitude_deg` از کانفیگ اتاق (config.json صریح: 4m² جنوبی، کاشان)؛ LabState همین فیلدها را با اعتبارسنجی و رفت‌وبرگشت حمل می‌کند |
| دروازه EnergyPlus | باینری 26.2.0 (SHA-256 zip برابر ‏15AB6988…4461E7، تطبیق با ثبت قبلی) با همان IDF/EPW کاشان دوباره اجرا شد: **MAE=2.338°C**، RMSE=2.458، max=4.037 (144h) — بدون بدترشدن نسبت به 2.338. باگ harness (انتخاب الفبایی EPW اهواز پس از فاز ۵) اصلاح و مسیر کاشان صریح شد |
| بنچمارک | `scripts/run_benchmarks.py`: هفته گرم هر ۶ پروفایل + هفته کانونیکال کاشان (اندیس 4704) × Legacy/PID × ثابت/اینورتر + ۹ خانواده فاز ۲ در اقلیم کانونیکال = **۳۷ کیس**؛ خروجی `docs/BENCHMARK_RESULTS.md` و `results/benchmarks/benchmarks.json`؛ TEKNOKIT با انرژی `UNKNOWN`؛ هزینه خانگی بالاتر از جدول زیر الگو تهی (فاز 5c) |
| `main.py` | تغییر عددی عمدی و مستند (جدول قبل/بعد در BENCHMARK_RESULTS.md): Legacy ثابت baseline ‏22.480→22.471 kWh، PID+Eco ثابت baseline ‏23.731→23.927 kWh، MPC اینورتر baseline ‏31.386→31.576 kWh — همه `SIMULATED` |
| تست‌های جدید | `tests/test_benchmarks_r6.py` (۱۰ تست: برابری step_with_weather با EnhancedRoom، فعال‌بودن timestamp/DNI در production، opt-out، fallback فقط-GHI، رفت‌وبرگشت LabState، KPI پیک ۱۵دقیقه‌ای، انتخاب هفته گرم، عدم برون‌یابی هزینه، بازتولیدپذیری رانر، رگرسیون پرش سال TMYx در محور زمان) |
| محدودیت ثبت‌شده | تفسیر UTC برای timestampهای naive EPW در NOAA (D-R6-TZ)؛ اثر اصلاح منطقه زمانی +0.071°C بر MAE اندازه‌گیری شد و اعمال نشد |

## مرحله R7 — ارتقای موتور بهینه‌سازی (2026-12-13)

| مورد | نتیجه |
|----|-------|
| PID | `derivative_on_measurement` و `derivative_filter_tau_hours` به‌صورت opt-in؛ پیش‌فرض دقیقاً قانون قدیمی. تست حذف kick با تغییر نقطه تنظیم و تضعیف اسپایک با tau سبز |
| MPC | بهینه‌ساز `slsqp` با `LinearConstraint` صریح (نرخ تغییر، min-on/min-off گام اول از حالت به‌یادمانده) + قیمت نهایی opt-in (نرمال‌سازی 13256 ریال، ASSUMED)؛ پیش‌فرض `grid` و کف ایمنی 60/85% بدون رگرسیون (`test_mpc_safety.py` سبز). relaxation پیوسته قیود سوئیچینگ در docstring مستند است |
| Morris | `acsim/sensitivity.py` (numpy-only، seed ‏20261212) + `scripts/run_sensitivity.py`؛ رتبه PID: UA > نقطه تنظیم > ظرفیت > ki > kp > kd؛ رتبه MPC: UA > نقطه تنظیم > ظرفیت > comfort_weight > energy_weight > horizon. خروجی `docs/SENSITIVITY_RESULTS.md` |
| بنچمارک مجدد | اجرای پیش‌فرض R6 دوباره انجام شد و `benchmarks.json` بدون تغییر بازتولید شد (**۳۷ کیس**)؛ مقایسه grid/SLSQP روی هفته کانونیکال به گزارش افزوده شد: SLSQP انرژی +2.7~2.9%، آسایش یکسان، استارت اینورتر 10→2 (`SIMULATED`، بدون ادعای صرفه‌جویی) |
| `main.py` | **بدون تغییر عددی** نسبت به پس از R6 (پیش‌فرض‌های grid/قانون قدیمی PID) — Legacy ثابت ‏22.471، PID ثابت ‏23.927، MPC ثابت ‏22.367، MPC اینورتر ‏31.576 kWh |
| تست‌های جدید | `tests/test_controllers_r7.py` (۱۶ تست) |

## مرحله R8 — آزمون‌های مقایسه‌ای و اعتبارسنجی (2026-12-13)

| مورد | نتیجه |
|----|-------|
| ماتریس مقایسه‌ای | `scripts/run_comparative.py`: کنترل‌های Legacy/PID/MPC/Adaptive/Economizer × ثابت/اینورتر × هفته گرم ۶ اقلیم = **۶۰ کیس** (زمان ماتریس و کل اجرا در JSON/گزارش ثبت شد)؛ خروجی `docs/COMPARATIVE_TEST_REPORT.md` + `results/comparative/r8_matrix.json` |
| EnergyPlus توسعه‌یافته | کاشان ژوئیه 1R1C ‏MAE=2.338°C / 2R2C ‏2.591°C؛ بندرعباس گرم‌مرطوب ‏2.236°C؛ مشهد سرد ‏7.478°C (بایاس ساختاری کف 18°C در IDF، تصمیم D-R8-EP). در CI بدون باینری skip |
| pvlib | `read_epw` هر ۶ EPW در برابر پارسر داخلی: هر ۶ پروفایل PASS (8760 ردیف، اختلاف دما/GHI در ایندکس‌های نمونه صفر) |
| کالیبراسیون | بازیابی مصنوعی شناخته‌شده (UA‏260، ظرفیت ‏6500) با `least_squares`: خطای بازیابی زیر ‏1e-9٪؛ گزارش G14 با آستانه‌های ثانویه و dof=n−p (اعتبارسنجی کد، نه فیزیک — D-R8-CAL) |
| Monte Carlo جفت‌شده | PID در برابر Legacy روی ۱۲ نمونه جفت‌شده (seed ‏20261212): توزیع صرفه‌جویی ‏SIMULATED با p5/میانه/p95 گزارش شد (میانه منفی، یعنی PID در این فرضیه‌ها انرژی بیشتری مصرف کرد) — هیچ عدد منفرد واقعی ادعا نشد |
| تست‌های جدید | `tests/test_comparative_r8.py` (۷ تست) + تست pvlib شش‌پروفایله در `tests/test_solar_pvlib.py` |

## مرحله R9 — داشبورد و وب (2026-12-13)

| مورد | نتیجه |
|----|-------|
| شکستن app.py | بسته dashboard_ui ساخته شد: helpers (metric/safe_float/positive_or_none/format_energy + برچسب‌های فارسی پروفایل/منطقه) و charts (سازنده‌های Plotly) و lab_helpers (رکورد سنتیک/ردیف آزمایش/هزینه اجرا + کش پروفایل EPW)؛ توابع صفحه در app.py ماندند و رفتار مشاهده‌پذیر حفظ شد (AppTest هر ۹ صفحه سبز) |
| سلکتور آب‌وهوا | صفحه شبیه‌سازی: پروفایل EPW شش شهر به run_all و config (simulation.weather_profile) وصل شد؛ آزمایشگاه: حالت سنتیک (پیش‌فرض، بدون تغییر) یا EPW با شروع از رکورد 4704 و ذخیره در LabState.weather_profile |
| پریست تعرفه | آزمایشگاه: تخت کاربر / تأمین توانیر ۱۴۰۵ (13256 ریال، REFERENCE_DATA) / خانگی پلکانی ۱۴۰۵ با ماشین‌حساب ماهانه household_tariff_1405 و جدول باندها؛ بالای الگو هشدار فاز 5c و بدون برون‌یابی |
| وب/برابری JS | webapp: householdTariff1405 با باندهای دقیق پایتون + پریست تأمین + انتخاب شهر (فقط مختصات ASSUMED؛ EPW در مرورگر بارگذاری نمی‌شود و پروفایل سینوسی سنتیک می‌ماند — صادقانه در صفحه ذکر شد)؛ تست parity نود: مجموع ۶ حالت با پایتون تا 1e-6 نسبی و پرتاب خطا بالای الگو |
| Pages | scripts/build_pages.py با قالب جدید موفق (خروجی ~4.8MB با Plotly درون‌خطی؛ فایل ساخته‌شده commit نمی‌شود، CI بازتولید می‌کند) |
| تست‌های جدید | tests/test_dashboard_ui_r9.py (۵ تست واحد) + تست parity خانگی در test_pages_build.py + تست AppTest سلکتورهای آزمایشگاه در test_dashboard_apptest.py |

## مرحله R10 — فریم‌ور ESP32 ‏(PlatformIO) و ‏KELON168 (2026-12-13)

| مورد | نتیجه |
|----|-------|
| کامپایل محلی PlatformIO ‏6.2.0 | **موفق — هر دو env**: ‏`dht22` ‏SUCCESS (‏9:08) و `sht31` ‏SUCCESS (‏9:42)؛ پلتفرم `espressif32 @ ~9.0.0`، اسکچ در ‏`firmware/esp32_ac_node/src/ac_node.ino`. خطاهای واقعی کامپایل در مسیر اصلاح شدند: نام ‏`sendCarrierAC64` (مقدار ۶۴ بیتی BE)، ‏`sendMidea` (مقدار ۴۸ بیتی BE)، و ternary ‏float/nullptr در تله‌متری. فایل‌های ‏`.pio/build/*/firmware.bin` تولید شدند (در گیت ایگنور شده‌اند) |
| CI | جاب ‏`firmware` در ‏`.github/workflows/ci.yml` ‏(ubuntu + کش ‏`~/.platformio` + ‏`pio run` هر دو env) |
| سریالایزر KELON168 | ‏`acsim/ir/kelon.py` ‏(serialize-only): فریم ۲۱ بایتی با دو چک‌سام جمعی (Sum1 روی بایت‌های ۲..۱۲، Sum2 روی ۱۴..۱۹)؛ بردار دقیق ‏cool/25/auto در تست قفل شد؛ دمای هدف مجاز 16..31°C و خطای صریح خارج بازه |
| دیتابیس دستگاه | رکورد Kelon K24INKH: ‏`protocol: null → "KELON168"`؛ بقیه رکوردها دست‌نخورده |
| تست‌های جدید | ‏`tests/test_ir_kelon.py` ‏(۷ تست) + ‏`tests/test_r10_platformio.py` ‏(۳ تست: پین‌های ini، فرستنده واقعی بدون stub، سنسور دوگانه و گارد WDT) |
| شمارش کلی | **‏469 passed، ‏1 skipped ‏(باینری EnergyPlus روی ماشین نیست)، ‏11 subtests**؛ ruff check/format و pyright تمیز؛ ‏`main.py` بدون تغییر عددی اجرا شد |
| محدودیت صریح | کامپایل ≠ ارسال فیزیکی: ارسال واقعی IR و HIL ‏(R11b) نیازمند سخت‌افزار ESP32 است و ادعایی در این مورد مطرح نمی‌شود |

## دوقلوی مجازی سه‌بعدی ‏(V0–V8، تگ ‏`v1.0.0-software`) — پیش از R10

| مورد | نتیجه |
|----|-------|
| وب سه‌بعدی | صحنه Three.js مرورگری + مدل‌های GLB ‏CC0 وندور‌شده (بدون CDN در ران‌تایم)؛ فیزیک محیط در هر دو موتور JS و پایتون با تست parity ΔT کندانسور |

## اصلاح تایم‌زون EPW ‏(D-TZ-FIX، ۲۰۲۶-۱۲-۱۴) — پس از R10

| مورد | نتیجه |
|----|-------|
| باگ | timestamp رکوردهای EPW ‏(زمان محلی استاندارد) naive ساخته و در NOAA به‌عنوان UTC تفسیر می‌شد؛ خورشید به اندازه آفست شهر جابه‌جا بود (کاشان +3:30 ← ارتفاع نیمروز ژوئیه 44.5° به‌جای 77.3°) |
| رفع | پارسر EPW آفست `time_zone` هدر را روی هر رکورد می‌چسباند (`acsim/weather/epw_parser.py`)؛ قرارداد `solar_position` بدون تغییر (naive=UTC صریح) ماند |
| مرجع | pvlib SPA ‏(NREL) 0.16.1: ارتفاع/سمت مسیر tz-aware دقیقاً منطبق (77.26°/169.02°) |
| دروازه EnergyPlus 26.2.0 ‏(SHA-256 zip منطبق با رکورد قبلی) | کاشان 1R1C ‏MAE=2.409°C (دروازه جدید؛ قبل با خورشید غلط 2.338)؛ 2R2C ‏2.668؛ بندرعباس 2.260؛ مشهد سرد 6.236 (بهبود از 7.478)؛ تست دروازه با `ENERGYPLUS_BIN` سبز اجرا شد (دیگر skip نیست وقتی باینری حاضر باشد) |
| تست‌های جدید | ‏`test_records_carry_header_timezone`، ‏`test_missing_timezone_defaults_to_utc_aware`، ‏`test_solar_elevation_at_local_noon_kashan_summer` در ‏`tests/test_epw_parser.py` |
| اثر عددی | اعداد `main.py` عمداً تغییر کردند (قبل/بعد کامل در `docs/BENCHMARK_RESULTS.md`؛ انرژی +0.5..+2.5٪) |
