# CODING_STYLE.md — دستور زبان کدنویسی HORUS

این سند استاندارد کدنویسی پروژه است (فاز ۲ حرفه‌ای‌سازی، تصمیم D-G در پلن
`\.kilo/plans\1796749856040-professionalization-final-roadmap-plan.md`).
اسناد کاربر فارسی‌اند؛ شناسه‌ها و docstringهای جدید فنی انگلیسی‌اند.

## ۱. منبع واحد حقیقت ابزار

- همه‌چیز در `pyproject.toml`: وابستگی‌ها، Ruff، pytest، coverage، pyright.
- `uv.lock` متعهدشده است؛ نصب تمیز فقط با `uv sync --locked`.
- `requirements*.txt` خروجی `uv export` از lockfile هستند و هرگز دستی ویرایش نمی‌شوند.
- حداقل نسخه‌ها: `requires-python>=3.12`، ruff target `py312` (دلیل: `scipy>=1.18`).

## ۲. Ruff

- `select = ["ALL"]` با فهرست ignore مستند در `pyproject.toml`.
- هر کد ignore باید علت داشته باشد؛ هدف هر فاز کاهش فهرست است، نه افزودن به آن.
- کدهای ANN (حاشیه‌نویسی نوع) فعلاً برای کل مخزن ignore هستند، اما برای ماژول‌های
  الگو (`acsim/ir/` و `acsim/solar.py`) در CI با دستور isolated اجباری‌اند:

  ```powershell
  uv run ruff check --isolated --select ANN001,ANN201,ANN202,ANN204,ANN206,ANN401 acsim/ir acsim/solar.py
  ```

  ماژول‌های جدید در `acsim/ir` الگوی حاشیه‌نویسی کامل را رعایت می‌کنند.

## ۳. تایپ‌چک (pyright)

- حالت `basic` روی `acsim/`؛ خطای تایپ = خطای CI.
- `reportMissingImports = "none"`: چون PsychroLib وابستگی اختیاری (extra پژوهشی)
  است و نبودنش با تست `tests/test_psychrolib_optional.py` پوشش داده می‌شود.

## ۴. نام‌گذاری و واحدها

- شناسه‌ها انگلیسی؛ متغیرهای فیزیکی پسوند واحد دارند: `_c` (سانتی‌گراد)، `_w`،
  `_kwh`، `_pa`، `_pct`، `_hours`.
- ثابت‌های فرضی با برچسب شواهد (`ASSUMED`) در کامنت/docstring مشخص می‌شوند.

## ۵. کامنت و متن

- کامنت فقط «چرا» را توضیح می‌دهد، نه «چه چیزی» را (کد خودش می‌گوید).
- نویسه‌های بیگانه (خط‌های کره‌ای/چینی/روسی/تای…) در کامنت و docstring ممنوع‌اند؛
  استثنای مجاز: نمادهای SI مانند `Ω` و `°`.
- docstring جدید API عمومی: انگلیسی فنی یک‌خطی + پارامتر/برگرداننده.

## ۶. مدیریت خطا و `# noqa`

- `except Exception` فقط در مرزهای تعریف‌شده با `# noqa: BLE001` مستند:
  fallback اختیاری PsychroLib، مرز import در `app.py`، بارگذاری داده‌های کاربر.
- موجودی فعلی `# noqa`ها (۲۰۲۶-۱۲-۱۱): `BLE001` ×۲۳ (مرزهای بالا)، `S101` ×۱۱
  (assert در تست‌ها)، `S311` ×۸ (random برای شبیه‌سازی)، `S110` ×۳
  (try-except-pass در مرز UI)، `S603` ×۲ و `S310` ×۱ (subprocess و بازکردن URL در تست).
  افزودن noqa جدید بدون علت کنار خط ممنوع است.

## ۷. قطعیت

- همه مسیرهای تصادفی (Monte Carlo و…) با seed صریح؛ `random` فقط برای شبیه‌سازی، هرگز امنیتی.

## ۸. تست

- هر رفتار جدید = تست در همان کامیت؛ property-test برای نامتغیرها (کران خروجی کنترلر، چک‌سام IR، پایستگی انرژی).
- تست کند (EnergyPlus/BOPTEST) علامت `slow` می‌گیرد و جدا از PR gate اجراست.

## ۹. اسناد و شواهد

- هر تغییر مهم همان فاز: به‌روزرسانی `TEST_RESULTS.md`، `IMPLEMENTATION_ROADMAP.md`،
  `AGENTS.md`، `docs/PRODUCT_ARCHITECTURE.md` و یک سطر در `activity_log.jsonl`.
- تصمیم معماری پس از تأیید کاربر در `DECISION_LOG.md` ثبت می‌شود.
- هیچ خروجی‌ای سطح شواهد `acsim/canonical.py` را ارتقا نمی‌دهد؛ برچسب‌ها در UI/PDF/گزارش حفظ شوند.

## ۱۰. کامیت

- هر فاز چند کامیت کوچک با پیام `Phase N: ...; N tests passed`.
- کامیت «فقط فرمت/فقط یونیکد» جدا از کامیت منطق.
- پیش از هر فاز تغییررفتار: تگ یا برنچ موقت؛ پوشه بکاپ دستی ساخته نمی‌شود (فقط git).
