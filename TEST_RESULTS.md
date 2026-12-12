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
