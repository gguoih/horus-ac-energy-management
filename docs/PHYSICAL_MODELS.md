# PHYSICAL_MODELS — مدل‌های فیزیکی HORUS (Master Directive Phase 3)

تاریخ: 2026-12-12 | همه خروجی‌ها `SIMULATED`؛ پارامترهای بدون اندازه‌گیری `ASSUMED`.
مرجع انسان: `acsim/thermal/room_model.py`، `acsim/thermal/envelope.py`،
`acsim/air_conditioner/enhanced_ac.py`، `acsim/refrigerant.py`، `acsim/solar.py`.

## ۱. اتاق — گره هوا (1R1C) و جرم دیوار (2R2C opt-in)

- معادله گام زمانی (Forward Euler، ‏`EnhancedRoom.step`):
  `dT/dt = (Q_envelope + Q_solar + Q_infiltration + Q_internal − Q_cooling_sensible)/C`
  با `Q_envelope = UA·(T_out − T_in)` در 1R1C.
- رطوبت: PsychroLib (نقطه شبنم از `GetTDewPointFromHumRatio(t,w,p)`، اصلاح F3) با
  fallback تقریبی تست‌شده هنگام نبود کتابخانه؛ بار نهان جدا حساب می‌شود.
- نفوذ: `Q = ach·V·ρ·cp·(T_out − T_in)` — پارامتر `infiltration_ach` ‏`ASSUMED`.
- 2R2C (`use_2r2c`، پیش‌فرض خاموش): گره هوا + گره جرم دیوار؛ رسانایی‌های سری طوری
  تنظیم شده‌اند که در پایا دقیقاً UA کل باشند (تست هم‌ارزی F4). در کراس‌چک EnergyPlus
  هفته ژوئیه کاشان فعلاً بهتر از 1R1C نیست (MAE ‏2.591 در برابر 2.338 با زاویه تابش).

## ۲. پوسته — مشتق‌سازی ISO 6946 (opt-in)

`acsim/thermal/envelope.py`: ‏`U = 1/(R_si + Σd/λ + R_se)` با مقاومت‌های سطحی استاندارد
(دیوار 0.13/0.04؛ سقف 0.10/0.04؛ کف 0.17/0.04). فرمول `REFERENCE_DATA`؛ رسانایی مصالح و
هندسه `ASSUMED`. در `LabState` با `ua_derivation="iso6946"` قابل انتخاب است؛ پیش‌فرض
تاریخی `UA=180 W/K` مستقیم می‌ماند (D-F4-ISO).

## ۳. خورشید — زاویه تابش روی صفحه پنجره (Phase 3، دروازه EnergyPlus)

- قدیمی: `Q_dir = DNI · f_orientation · 0.8` (تقریب ثابت).
- جدید (`use_solar_incidence=True` پیش‌فرض): موقعیت خورشید NOAA در
  (`latitude_deg, longitude_deg` ‏ASSUMED کاشان) و
  `Q_beam = DNI · max(0, cosθ)` روی صفحه عمودی پنجره؛ پخش با ضریب دید ایزوتروپیک
  (0.5 عمودی، 1.0 سقفی). برای timestamp نامعتبر، fallback به تقریب قدیمی (تست‌شده).
- شاهد پذیرش: کراس‌چک EnergyPlus 26.2 هفته اول ژوئیه کاشان، 144 ساعت:
  MAE ‏5.605→**2.338 °C** (`docs/ENERGYPLUS_CROSSCHECK.md`). اختلاف باقی‌مانده عمدتاً
  از UA کل متفاوت (EP ≈136 در برابر 180) و کف زمین در EP است — `UNKNOWN` بیشتر نمی‌شود.
- دامنه (به‌روزرسانی R6، 2026-12-13): مسیر `simulation.py` اکنون DNI/DHI و
  timestamp واقعی رکوردهای EPW را به `EnhancedRoom` می‌رساند و اعداد
  `main.py` عمداً تغییر کردند (جدول قبل/بعد: `docs/BENCHMARK_RESULTS.md`،
  تصمیم D-R6-SOLAR). رکوردهای فقط-GHI مسیر legacy را حفظ می‌کنند. محدودیت
  منطقه زمانی timestampهای EPW در DECISION_LOG (D-R6-TZ) ثبت است.

## ۴. کولر — دورثابت و اینورتر با نقشه عملکرد

- ثابت‌دور (`EnhancedFixedSpeedAC`): استارت/توقف با deadband، توان راه‌اندازی گذرا،
  افت cycling؛ خروجی کسری MPC میانگین duty-cycle درون گام است، نه مدولاسیون واقعی.
- اینورتر (`EnhancedInverterAC`): کسر بار پیوسته + منحنی COP در برابر PLR + کف توان 200W.
- نقشه عملکرد سه مسیر (فاز ۴، فقط مسیر سوم جدید است):
  1. legacy: derating خطی دما (`ASSUMED` اختصاصی هرچه موجود است)؛
  2. DOE-2 biquadratic: ‏`F = c0+c1ΔTo+c2ΔTo²+c3ΔTi+c4ΔTi²+c5ΔToΔTi` (ضرایب یا دستی
     داده‌برگ یا برازش کمترین مربعات `fit_biquadratic_coefficients`)؛
  3. datasheet دوخطی روی شبکه نقاط (‏T_out,T_in‏) با clamp در لبه‌ها.
  ضرایب/نقاط پیش‌فرض `ASSUMED`اند و فقط با دیتاشیت واقعی Phase 2 (`docs/REAL_DATA_DATABASE.md`)
  جایگزین معتبر می‌گیرند — هنوز هیچ‌کدام از رکوردهای دستگاه به نقشه عملکرد موتور وصل نیستند.
- SHR از سایکرومتریک (PsychroLib با fallback)؛ فن داخلی جدا با `fan_power_w` (پیش‌فرض ۰).

## ۵. مبرد — CoolProp پشت فلگ (بدون اثر انرژی)

`acsim/refrigerant.py`: چگالی اشباع (مایع/بخار) از CoolProp 8.1 در صورت نصب؛ نبودن آن
`None` می‌دهد و هیچ مسیر انرژی به آن وابسته نیست (`use_coolprop` پیش‌فرض خاموش).
چرخه ترمودینامیکی کامل کمپرسور/کندانسور/اواپراتور/شیر انبساط **مدل نشده** و جزو دامنه
اعداد فعلی نیست — نقشه عملکرد داده‌برگ جایگزین تجربی آن است (NOT VERIFIED، صریح).

## ۶. اجزای خارج از دامنه فیزیکی فعلی

| جزء Directive Phase 3 | وضعیت |
|-----------------------|-------|
| کمپرسور (مدل داخلی) | نقشه تجربی داده‌برگ (`ASSUMED`) — مدل قطعه‌ای NOT VERIFIED |
| کندانسور/اواپراتور/Expansion | مدل جداگانه ندارند؛ در نقشه تجمیعی‌اند |
| فن داخلی/خارجی | فن داخلی: `fan_power_w` ثابت؛ فن خارجی: جزو توان ورودی نقشه |
| حفاظت الکتریکی/خازن/رله | ← Phase 4 (`docs/ELECTRICAL_MODELS.md`) |
| برد کنترل/ترموستات | ترموستات در کنترلرها؛ برد سخت‌افزاری ← Phase 10 (IR-only) |

## ۷. دروازه‌های این فاز

- تست هم‌ارزی پایای 1R1C≡2R2C سبز (`tests/test_phase4_physics.py`).
- کراس‌چک EnergyPlus با MAE ثبت‌شده قبل/بعد (بالا) — بدون این شاهد، پیش‌فرض برنمی‌گشت.
- سوئیت کامل و `main.py` بدون تغییر عددی سایلنت (مسیر production دست‌نخورده ماند).
