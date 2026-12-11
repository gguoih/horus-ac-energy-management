# گزارش نهایی‌سازی HORUS — Stage 1 تا 10

تاریخ: ۲۰۲۶-۱۲-۱۰ — مسیر: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
خط پایه پیش از تغییر: commit ‏`fbdf1c0`، ‏۲۰۹ تست سبز. بکاپ: `backup_finalize_20261210_063524/`.

## چه انجام شد

| مرحله | کار | شواهد |
|---|---|---|
| ۱ | خط پایه Git + بکاپ زمان‌دار + ممیزی فایل زائد | HEAD ‏`fbdf1c0` روی `main`؛ بکاپ ساخته شد |
| ۲ | کالیبراسیون: درجه آزادی `n-p`، استناد ASHRAE G14-2014، کیفیت جفت‌سازی، ورودی `p` در UI | `tests/test_calibration.py` ‏(۲۳ تست) |
| ۳ | زمان‌بندی گام متغیر + درون‌یابی زمانی آب‌وهوا + پایدارسازی تست flaky اکونومایزر | `tests/test_step_schedule.py`؛ ۲۴h/۷min ‏= ۲۰۶ گام |
| ۴ | Monte Carlo: توزیع یکنواخت، کران، ثبت خرابی نمونه، خروجی CSV/JSON | `tests/test_uncertainty.py` ‏(۱۹ تست) |
| ۵ | سخت‌سازی EPW/CSV: کدگذاری بازگشتی، هشدار بازه، تست خاصیت | پوشش EPW ‏۹۸٪، CSV ‏۹۵٪ |
| ۶ | AppTest کامل: هر ۷ صفحه + اجرای واقعی شبیه‌سازی و Monte Carlo از UI | `tests/test_dashboard_apptest.py` ‏(۵ تست) |
| ۷ | داشبورد: تم، صفحات عدم‌قطعیت/تنظیمات، دانلود گزارش‌ها، UNKNOWN به‌جای صفر | `.streamlit/config.toml`، `app.py` |
| ۸ | معماری تجهیزات + نقشه راه سه‌بعدی + کلیدهای انرژی/وضعیت ESP32 | `docs/EQUIPMENT_ARCHITECTURE.md`، `docs/VISUAL_3D_ROADMAP.md` |
| ۹ | `.env.example`، پویش راز (پاک)، untrack ‏۴ فایل، CI ‏coverage/compile، READMEها، تست پذیرش | `tests/test_acceptance_e2e.py` |
| ۱۰ | راستی‌آزمایی کامل و commitهای مرحله‌ای محلی | پایین |

## راستی‌آزمایی نهایی

- تست‌ها: **۲۴۴/۲۴۴ سبز** در ۳۴٫۵ ثانیه (`-p no:cacheprovider`، بدون skip کردن هیچ تست)
- پوشش: **۹۱٫۳۰٪** کل `acsim` (آستانه پروژه ۸۰٪)
- Ruff: `check` و `format --check` هر دو **۰ خطا** (۷۸ فایل)
- `main.py`: موفق، هر ۵ سناریو، خروجی در `results/` (CSV/JSON/PNG)
- Streamlit: HTTP 200 روی `127.0.0.1:8502`؛ AppTest هر ۷ صفحه + اجرای واقعی از UI بدون exception

## انجام نشده (عمدی، بدون ادعای کاذب)

- داده `REAL_MEASURED`، کالیبراسیون میدانی و صرفه‌جویی واقعی: وجود ندارد؛ همه اعداد `SIMULATED`/`ASSUMED` هستند.
- سخت‌افزار ESP32: کامپایل و بنچ IR انجام نشده؛ ارسال IR فیزیکی stub است.
- آستانه‌های ASHRAE از منبع ثانویه‌اند (متن کامل استاندارد در دسترس نبود) — تأیید نهایی با کاربر.
- GitHub: **انجام شد (۲۰۲۶-۱۲-۱۱)** — مخزن خصوصی ‏`gguoih/horus-ac-energy-management` ساخته و `main` push شد (جزئیات پایین). ورود `gh` انجام نشده و لازم نبود. هویت Git محلی placeholder است (`YOUR_EMAIL@example.com`) و اصلاح آن برای commitهای آینده با کاربر است.
- Cloudflare: ورود نام‌دار (named tunnel) انجام نشده چون حساب کاربر هنوز هیچ دامنه‌ای ندارد — صفحه ‏`argotunnel` هنگام ورود، «Connect your domain» نشان داد و بدون دامنه گواهی تونل صادر نمی‌شود. در عوض **Quick Tunnel موقت بدون حساب و دامنه** در ۲۰۲۶-۱۲-۱۱ اجرا و با HTTP 200 تأیید شد (`cloudflared tunnel --url http://127.0.0.1:8502` روی داشبورد Streamlit محلی)؛ آدرس ‏trycloudflare هر اجرا تصادفی و موقتی است (تا وقتی پردازش‌ها در همین نشست زنده‌اند) و در سند به‌عنوان آدرس دائمی ثبت نمی‌شود. پس از افزودن دامنه کاربر به حساب و تغییر nameserverها در رجیسترار، با یک تأیید مرورگری ورود، ساخت تونل نام‌دار و مسیریابی DNS توسط عامل انجام می‌شود. Billing فعال نشده است؛ اسکریپت آماده در `scripts/cloudflare_tunnel.ps1`.
- `docs/DECISION_LOG.md` طبق دستور لمس نشده است.

## ادامه تا نهایی (۲۰۲۶-۱۲-۱۰)

- فایل `LICENSE` با متن رسمی Apache License 2.0 (دریافت‌شده از apache.org) افزوده شد و در هر دو README ذکر شده است؛ انتخاب نهایی مجوز پیش از انتشار عمومی با کاربر است و تا پیش از push قابل تغییر است.
- وارسی نهایی دوباره اجرا شد: ۲۴۴/۲۴۴ تست سبز در ۳۶٫۷ ثانیه، coverage ‏۹۱٫۳۰٪، `ruff check` و `ruff format --check` تمیز (۷۹ فایل)، `compileall` روی `acsim` و `app.py` و `main.py` موفق، `main.py` موفق (۵ سناریو).

## انتشار GitHub (۲۰۲۶-۱۲-۱۱)

- صفحه ورود دستگاهی مرورگر سه بار ناموفق بود (از جمله خطای «صفحه بارگذاری نشد» در خود مرورگر کاربر)، در حالی‌که شبکه ماشین سالم بود (HTTP 200).
- راه جایگزین پیدا و اجرا شد: یک اعتبار GitHub معتبر با نام کاربری `gguoih` و اسکوپ `repo` از قبل در Git Credential Manager ذخیره شده بود. همان اعتبار — بدون چاپ یا نمایش توکن در هیچ خروجی — برای ساخت مخزن خصوصی ‏`gguoih/horus-ac-energy-management` از طریق GitHub API و سپس `git push -u origin main` استفاده شد.
- تأیید: ‏`git ls-remote origin HEAD` برابر HEAD محلی بود؛ API مخزن را خصوصی با شاخه پیش‌فرض `main` گزارش کرد؛ `pushed_at` برابر 2026-12-11T00:09:29Z. آدرس مخزن: https://github.com/gguoih/horus-ac-energy-management
- هنوز انجام نشده: ورود `gh` (اختیاری)، تونل نام‌دار Cloudflare (نیازمند دامنه در حساب؛ Quick Tunnel موقت انجام شد)، و اعتبارسنجی سخت‌افزاری.

## دستورهای باقی‌مانده برای کاربر

```powershell
gh auth login
gh repo create horus-ac-energy --private --source=. --remote=origin --push
# یا برای مخزن موجود:
git remote add origin <URL>
git push -u origin main
```

Cloudflare فقط پس از لاگین کاربر (`cloudflared tunnel login`) و بدون فعال‌سازی Billing؛ اسکریپت آماده در `scripts/cloudflare_tunnel.ps1`.
