# ENERGYPLUS_CROSSCHECK.md — کراس‌چک مستقل مدل اتاق با EnergyPlus

## وضعیت فاز ۳ (۲۰۲۶-۱۲-۱۱)

- هارنس کامل آماده است: مدل IDF تک‌ناحیه شناور (`scripts/energyplus_kashan_zone.idf`)
  + اسکریپت مقایسه (`scripts/energyplus_crosscheck.py`) + تست محافظت‌شده با
  skip (`tests/test_crosscheck` → `tests/test_energyplus_crosscheck.py`).
- باینری EnergyPlus هنوز روی این ماشین نصب نشده است (دانلود نسخه پایدار
  v26.2.0 از GitHub در جریان است؛ شبکه کند است). تا نصب و اجرای واقعی،
  هیچ عدد MAE منتشر نمی‌شود و این سند صریحاً «در انتظار اجرا» است.
- هنگام اجرا، اسکریپت این فایل را با MAE/RMSE/بیشینه خطای ساعتی
  (پس از ۲۴ ساعت اول، هفته اول ژوئیه، EPW کاشان) بازنویسی می‌کند.

## دستور اجرا پس از نصب

```powershell
uv run python scripts/energyplus_crosscheck.py
uv run python -m pytest tests/test_energyplus_crosscheck.py -q
```

## سطح شواهد

خروجی EnergyPlus = `REFERENCE_DATA` (مدل مرجع مستقل)؛ خروجی HORUS = `SIMULATED`.
مقایسه دو مدل، اعتبارسنجی میدانی نیست و سطح شواهد مدل HORUS را ارتقا نمی‌دهد.
