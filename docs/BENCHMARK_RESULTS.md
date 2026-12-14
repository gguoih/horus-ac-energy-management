# BENCHMARK_RESULTS.md — نتایج بنچمارک (R6)

همه اعداد این گزارش `SIMULATED` هستند؛ هیچ ادعای اندازه‌گیری واقعی یا صرفه‌جویی میدانی مطرح نیست. KPIها هم‌راستا با تعاریف BOPTEST/IBPSA (انرژی، ناآسایش °C·h، پیک ۱۵دقیقه‌ای، استارت کمپرسور) محاسبه شده‌اند.

- مدت هر سناریو: 168.0 ساعت، گام 15.0 دقیقه، seed ثابت 20261212
- هفته گرم هر پروفایل: پنجره ۱۶۸ ساعته با بیشترین میانگین دمای خشک در همان EPW؛ هفته کانونیکال کاشان از اندیس 4704 (لنگر main.py).
- هزینه تأمین: انرژی × 13256 ریال/kWh ابلاغیه 1404/110406/100 (`REFERENCE_DATA`)؛ هزینه خانگی با جدول «زیر الگوی» منطقه عادی به‌صورت یکدست و با برچسب `ASSUMED` برای مقایسه‌پذیری؛ بالاتر از حد جدول (۳۰۰) تهی می‌ماند (جداول پرمصرف فاز 5c).
- مبنای اتاق: LabState پیش‌فرض (پنجره ۲m² جنوبی، UA180 W/K، ظرفیت 4500 Wh/K؛ همه `ASSUMED`) با latitude/longitude هدر EPW هر شهر.

## تغییر عددی main.py در R6 (سیم‌کشی DNI/DHI)

قبل = مسیر قدیمی GHI تجمیعی با timestamp مصنوعی؛ بعد = DNI/DHI/timestamp واقعی EPW با پروجکشن زاویه تابش (`use_solar_incidence`)، بدون هیچ کالیبراسیون جدید.

| سناریو | دستگاه | استراتژی | قبل (kWh) | بعد (kWh) | دلتا |
|---|---|---|---:|---:|---:|
| Legacy | fixed_speed | baseline | 22.480 | 22.471 | -0.009 |
| Legacy | fixed_speed | scheduled | 22.034 | 21.492 | -0.542 |
| Legacy | inverter | baseline | 24.930 | 25.158 | 0.228 |
| Legacy | inverter | scheduled | 23.472 | 23.680 | 0.208 |
| PID | fixed_speed | baseline | 23.731 | 23.927 | 0.196 |
| PID | fixed_speed | scheduled | 22.926 | 23.123 | 0.197 |
| PID | inverter | baseline | 33.366 | 33.646 | 0.280 |
| PID | inverter | scheduled | 32.067 | 32.482 | 0.415 |
| MPC | fixed_speed | baseline | 22.201 | 22.367 | 0.166 |
| MPC | fixed_speed | scheduled | 21.029 | 21.204 | 0.175 |
| MPC | inverter | baseline | 31.386 | 31.576 | 0.190 |
| MPC | inverter | scheduled | 29.821 | 30.000 | 0.179 |
| Legacy+Eco | fixed_speed | baseline | 22.480 | 22.471 | -0.009 |
| Legacy+Eco | fixed_speed | scheduled | 22.034 | 21.492 | -0.542 |
| Legacy+Eco | inverter | baseline | 24.930 | 25.158 | 0.228 |
| Legacy+Eco | inverter | scheduled | 23.472 | 23.680 | 0.208 |
| PID+Eco | fixed_speed | baseline | 23.731 | 23.927 | 0.196 |
| PID+Eco | fixed_speed | scheduled | 22.926 | 23.123 | 0.197 |
| PID+Eco | inverter | baseline | 33.366 | 33.646 | 0.280 |
| PID+Eco | inverter | scheduled | 32.067 | 32.482 | 0.415 |

## ماتریس اقلیم × کنترلر × نوع کولر

| سناریو | پروفایل | شروع هفته | میانگین بیرون (°C) | کنترلر | دستگاه | انرژی (kWh) | kWh/m² | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت | هزینه تأمین (ریال) |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| hottest_week | ahvaz | 2012-07-20T13:30:00 | 41.203 | legacy | fixed_speed | 204.695 | 14.621 | 0.412 | 1.810 | 40 | 2,713,436.033 |
| hottest_week | ahvaz | 2012-07-20T13:30:00 | 41.203 | legacy | inverter | 181.159 | 12.940 | 108.628 | 1.789 | 1 | 2,401,442.599 |
| hottest_week | ahvaz | 2012-07-20T13:30:00 | 41.203 | pid | fixed_speed | 204.281 | 14.592 | 8.709 | 1.778 | 1 | 2,707,949.551 |
| hottest_week | ahvaz | 2012-07-20T13:30:00 | 41.203 | pid | inverter | 208.526 | 14.895 | 8.709 | 1.806 | 1 | 2,764,221.805 |
| hottest_week | bandar_abbas | 2016-07-08T08:30:00 | 35.144 | legacy | fixed_speed | 127.667 | 9.119 | 0.000 | 1.737 | 57 | 1,692,348.441 |
| hottest_week | bandar_abbas | 2016-07-08T08:30:00 | 35.144 | legacy | inverter | 122.795 | 8.771 | 60.489 | 1.670 | 1 | 1,627,769.524 |
| hottest_week | bandar_abbas | 2016-07-08T08:30:00 | 35.144 | pid | fixed_speed | 132.200 | 9.443 | 0.000 | 1.576 | 1 | 1,752,439.621 |
| hottest_week | bandar_abbas | 2016-07-08T08:30:00 | 35.144 | pid | inverter | 138.807 | 9.915 | 0.000 | 1.590 | 1 | 1,840,029.286 |
| hottest_week | kashan | 2014-07-16T09:30:00 | 35.985 | legacy | fixed_speed | 140.697 | 10.050 | 0.000 | 1.784 | 52 | 1,865,074.062 |
| hottest_week | kashan | 2014-07-16T09:30:00 | 35.985 | legacy | inverter | 132.779 | 9.484 | 68.479 | 1.665 | 1 | 1,760,123.668 |
| hottest_week | kashan | 2014-07-16T09:30:00 | 35.985 | pid | fixed_speed | 145.114 | 10.365 | 2.610 | 1.647 | 1 | 1,923,634.825 |
| hottest_week | kashan | 2014-07-16T09:30:00 | 35.985 | pid | inverter | 150.525 | 10.752 | 4.587 | 1.666 | 3 | 1,995,358.515 |
| hottest_week | mashhad | 2023-07-11T06:30:00 | 30.801 | legacy | fixed_speed | 83.194 | 5.942 | 0.000 | 1.737 | 46 | 1,102,813.743 |
| hottest_week | mashhad | 2023-07-11T06:30:00 | 30.801 | legacy | inverter | 84.877 | 6.063 | 24.623 | 1.612 | 7 | 1,125,123.953 |
| hottest_week | mashhad | 2023-07-11T06:30:00 | 30.801 | pid | fixed_speed | 88.746 | 6.339 | 1.140 | 1.388 | 5 | 1,176,415.833 |
| hottest_week | mashhad | 2023-07-11T06:30:00 | 30.801 | pid | inverter | 94.137 | 6.724 | 2.436 | 1.344 | 10 | 1,247,879.894 |
| hottest_week | rasht | 2015-08-14T08:30:00 | 28.647 | legacy | fixed_speed | 61.979 | 4.427 | 0.000 | 1.695 | 37 | 821,597.079 |
| hottest_week | rasht | 2015-08-14T08:30:00 | 28.647 | legacy | inverter | 64.476 | 4.605 | 2.793 | 1.639 | 12 | 854,694.188 |
| hottest_week | rasht | 2015-08-14T08:30:00 | 28.647 | pid | fixed_speed | 67.180 | 4.799 | 0.632 | 1.423 | 4 | 890,543.096 |
| hottest_week | rasht | 2015-08-14T08:30:00 | 28.647 | pid | inverter | 71.547 | 5.111 | 1.460 | 1.400 | 11 | 948,428.508 |
| hottest_week | tehran | 2021-07-21T16:30:00 | 34.135 | legacy | fixed_speed | 118.542 | 8.467 | 0.000 | 1.737 | 56 | 1,571,390.246 |
| hottest_week | tehran | 2021-07-21T16:30:00 | 34.135 | legacy | inverter | 114.982 | 8.213 | 28.825 | 1.694 | 1 | 1,524,207.991 |
| hottest_week | tehran | 2021-07-21T16:30:00 | 34.135 | pid | fixed_speed | 122.529 | 8.752 | 0.398 | 1.570 | 1 | 1,624,241.106 |
| hottest_week | tehran | 2021-07-21T16:30:00 | 34.135 | pid | inverter | 129.320 | 9.237 | 0.480 | 1.584 | 1 | 1,714,267.883 |
| canonical_kashan | kashan | 2014-07-16T00:30:00 | 35.917 | legacy | fixed_speed | 140.240 | 10.017 | 0.000 | 1.781 | 50 | 1,859,022.151 |
| canonical_kashan | kashan | 2014-07-16T00:30:00 | 35.917 | legacy | inverter | 131.245 | 9.375 | 101.024 | 1.643 | 2 | 1,739,790.271 |
| canonical_kashan | kashan | 2014-07-16T00:30:00 | 35.917 | pid | fixed_speed | 144.010 | 10.286 | 4.309 | 1.567 | 1 | 1,909,000.258 |
| canonical_kashan | kashan | 2014-07-16T00:30:00 | 35.917 | pid | inverter | 148.323 | 10.594 | 6.877 | 1.575 | 3 | 1,966,167.699 |

## خانواده‌های دستگاهی فاز ۲ (اقلیم کانونیکال کاشان)

| مدل | نوع | انرژی (kWh) | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت | شواهد انرژی |
|---|---|---:|---:|---:|---:|---|
| K24INKH | inverter | 178.895 | 125.325 | 2.038 | 1 | SIMULATED |
| AXGS18FHTB-M | fixed_speed | 203.628 | 0.000 | 1.921 | 30 | SIMULATED |
| GWH24ACE-K6DNA1I | inverter | 161.012 | 99.146 | 2.047 | 3 | SIMULATED |
| GWH24AAE-D3NNA1A | fixed_speed | 195.225 | 0.000 | 2.466 | 50 | SIMULATED |
| S4-Q24KE3A2 | inverter | 179.144 | 115.700 | 2.123 | 1 | SIMULATED |
| AR24TRHGAWK | fixed_speed | 203.093 | 0.000 | 2.350 | 44 | SIMULATED |
| AR24BXECNWKNSA | inverter | 170.958 | 106.189 | 2.103 | 2 | SIMULATED |
| EZ-24RD6-I | inverter | 172.056 | 101.836 | 2.163 | 2 | SIMULATED |
| LNG-24000 | fixed_speed | UNKNOWN | 0.000 | UNKNOWN | 50 | UNKNOWN |

ردیف TEKNOKIT توان ورودی شناخته‌شده ندارد؛ انرژی آن عمداً `UNKNOWN` است و فقط ردیف حرارتی (ناآسایش/دما) گزارش می‌شود.

محدودیت زمان خورشیدی در D-TZ-FIX (انتهای سند) رفع شد.

## مقایسه R7 — MPC شبکه‌ای (پیش‌فرض) در برابر SLSQP

هفته کانونیکال کاشان؛ SLSQP با قیود صریح نرخ تغییر (40.0٪/گام)، min-on/min-off (2 گام) و قیمت نهایی 13256.0 ریال/kWh (ASSUMED marginal price (1405 supply-cost base)). کف ایمنی اتاق داغ در هر دو مسیر فعال بود.

| دستگاه | مسیر | انرژی (kWh) | ناآسایش (°C·h) | پیک۱۵ (kW) | استارت |
|---|---|---:|---:|---:|---:|
| fixed_speed | mpc_grid | 139.860 | 0.000 | 1.661 | 1 |
| fixed_speed | mpc_slsqp | 143.619 | 0.000 | 1.741 | 1 |
| inverter | mpc_grid | 145.314 | 0.000 | 1.643 | 10 |
| inverter | mpc_slsqp | 149.513 | 0.000 | 1.768 | 2 |

## اصلاح تایم‌زون EPW ‏(2026-12-14، ‏D-TZ-FIX)

رکوردهای EPW اکنون آفست `time_zone` هدر را حمل می‌کنند (قبلاً naive و به‌عنوان UTC تفسیر می‌شدند و خورشید به اندازه آفست شهر جابه‌جا بود). اثر بر انرژی `main.py` (هفته کانونیکال کاشان، شروع رکورد 4704): انرژی‌ها عمدتاً ‎+0.5 تا +2.5٪ شدند چون تابش خورشیدی اکنون در ساعت درست روز روی پنجره می‌تابد. مقادیر «قبل» دقیقاً با اعداد ثبت‌شده R6/R7 منطبق‌اند (روش: اجرای موازی با آفست اجباری UTC):

| سناریو | دستگاه | استراتژی | قبل (kWh) | بعد (kWh) | تغییر |
|---|---|---|---:|---:|---:|
| Legacy | fixed_speed | baseline | 22.471 | 23.033 | +2.50% |
| Legacy | fixed_speed | scheduled | 21.492 | 21.634 | +0.66% |
| Legacy | inverter | baseline | 25.158 | 25.299 | +0.56% |
| Legacy | inverter | scheduled | 23.680 | 23.831 | +0.64% |
| PID | fixed_speed | baseline | 23.927 | 24.169 | +1.01% |
| PID | fixed_speed | scheduled | 23.123 | 23.364 | +1.05% |
| PID | inverter | baseline | 33.646 | 34.011 | +1.08% |
| PID | inverter | scheduled | 32.482 | 32.349 | −0.41% |
| MPC | fixed_speed | baseline | 22.367 | 22.537 | +0.76% |
| MPC | fixed_speed | scheduled | 21.204 | 21.365 | +0.76% |
| MPC | inverter | baseline | 31.576 | 31.844 | +0.85% |
| MPC | inverter | scheduled | 30.000 | 30.204 | +0.68% |

(ردیف‌های Legacy+Eco و PID+Eco در انرژی با ردیف‌های پایه متناظر یکسان‌اند.) کراس‌چک EnergyPlus با فیزیک اصلاح‌شده: کاشان 1R1C ‏MAE=2.409°C (دروازه جدید)، مشهد سرد 6.236°C — جزئیات در `ENERGYPLUS_CROSSCHECK.md`.
