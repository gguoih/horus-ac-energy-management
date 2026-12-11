# CONTRIBUTING.md — راهنمای مشارکت در HORUS

## راه‌اندازی محیط

پیش‌نیازها: Python 3.12 یا 3.13 و [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/gguoih/horus-ac-energy-management.git
cd ac_energy_management_v0_1
uv sync --locked
```

## ماتریس تأیید پیش از کامیت

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pyright acsim
uv run python -m pytest tests/ -q -p no:cacheprovider
uv run python -m pytest tests/ --cov=acsim --cov-report=term
uv run python main.py
```

همه باید سبز باشند: ۰ خطای lint/format/type، همه تست‌ها پاس، `main.py` پنج سناریو.

## هوک‌های پیش از کامیت

```powershell
uv run pre-commit install
uv run pre-commit run --all-files
```

## قواعد کار

- استاندارد کد: `docs/CODING_STYLE.md` (منبع واحد وابستگی `pyproject.toml` + `uv.lock`).
- فایل‌های `requirements*.txt` دستی ویرایش نمی‌شوند؛ پس از تغییر وابستگی:
  `uv lock` و در صورت نیاز بازتولید با `uv export` (دستور در سربرگ هر فایل).
- هر رفتار جدید تست هم‌زمان می‌خواهد؛ تست‌های کند با مارک `slow`.
- پارامترهای فرضی با برچسب `ASSUMED`؛ هیچ خروجی‌ای بدون داده واقعی `REAL_MEASURED` نمی‌شود
  (`acsim/canonical.py`).
- کامیت‌ها: الگوی `Phase N: ...; N tests passed`؛ کامیت قالب‌بندی/یونیکد جدا از منطق.
- هر تغییر مهم: به‌روزرسانی `TEST_RESULTS.md` و سطر `activity_log.jsonl` در همان فاز.

## نصب اختیاری‌ها

```powershell
uv sync --locked --extra research   # numpy/scipy/CoolProp/PsychroLib
uv sync --locked --extra hardware   # pyserial/pymodbus/esptool
uv sync --locked --extra notebook   # jupyterlab
```

## سخت‌افزار (فاز HIL)

ارسال فیزیکی IR و کالیبراسیون واقعی نیازمند ESP32 + گیرنده IR + حسگر + توان‌سنج کالیبره
است (فاز ۱۱، مسدود بر خرید کاربر). تا پیش از آن همه خروجی‌ها `SIMULATED` هستند و
ادعای صرفه‌جویی واقعی ممنوع است. اتصال به مدار قدرت کولر تحت هیچ شرایطی مجاز نیست (فقط IR).
