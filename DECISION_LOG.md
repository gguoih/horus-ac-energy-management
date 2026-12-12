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
