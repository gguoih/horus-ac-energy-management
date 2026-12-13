# VIRTUAL_TWIN_REFERENCES.md — رفرنس‌های دوقلوی مجازی سه‌بعدی (V0)

تاریخ قفل منابع: ۲۰۲۶-۱۲-۱۳ · اصل: هیچ کد خارجی کپی نمی‌شود مگر لایسنس سازگار و حجم تأییدشده.

## دارایی‌های وندورشده در `webapp/assets/` (زمان اجرا دانلود نمی‌شود)

| فایل | منبع | لایسنس | حجم | توضیح |
|---|---|---|---|---|
| `ac_indoor.glb` | 3dassets.dev ‏(`assets/14142/v1/model.glb`) | CC0 1.0 | 49,396 B | یونیت داخلی اسپلیت 840mm، 936 tris، گره پره `vane` · **AI-generated (سهم تولیدکننده) → بازبینی بصری در V7** |
| `ac_outdoor.glb` | 3dassets.dev ‏(`assets/14144/v1/model.glb`) | CC0 1.0 | 113,732 B | یونیت خارجی 800mm، 2,316 tris، فن محوری + پایه |
| `three.module.min.js` | three.js 0.160.0 ‏(unpkg) | MIT | 670,681 B | رندرر WebGL پین‌شده |
| `addons/OrbitControls.js` | three.js 0.160.0 examples/jsm | MIT | 29,868 B | کنترل دوربین |
| `addons/GLTFLoader.js` | three.js 0.160.0 examples/jsm | MIT | 108,522 B | لود GLB |
| `LICENSES-3D.txt` | این ریپو | — | — | ارجاع لایسنس‌ها کنار دارایی |

جایگزین ردشده: Poly Haven `exterior_aircon_unit` ‏(CC0 ولی ۷٫۳–۲۴MB و 19K tris — سنگین‌تر از بودجه ۱MB)؛ فقط مرجع ظاهری. نامزد پشتیبان: tevy.dev ‏`ac-unit-on-ground-blocks` ‏(CC0، LOD1 ‏181KB) هنگام نیاز.

## الگوها (بدون کپی کد)

- `SeanWong17/building-sunlight-simulator` ‏(MIT): سایه خورشیدی سه‌بعدی و رابط زمان/مکان.
- مثال‌های خورشید/سکای three.js ‏(MIT): `DirectionalLight` + `PCFSoftShadowMap`.
- SunCalc ‏(`mourner/suncalc`, BSD-2): موقعیت خورشید JS — **در V3 به‌جای آن NOAA موجود پروژه (`acsim/solar.py`) به JS پورت و با تست تطبیق داده می‌شود تا منبع واحد بماند.** اگر پورت دقیق نشد، SunCalc جایگزین است (BSD-2 مجاز).
- `hvac-sim-app` ‏(MIT): الگوی وب‌حسابگر بار/هزینه.

## ردشده‌ها (مرجع خواندن فقط)

- EGSim ‏(CC BY-NC-ND): کپی/تغییر ممنوع — فقط الگوی نقشه کمپرسور.
- NREL OCHRE / BOPTEST-Modelica: سنگین و ناسازگار با این استک — فقط الگوی KPI/بنچمارک (که در R6/R8 پیاده شده).

## فیزیک محیطی (مرجع عددی)

- FSEC-PF-302-96 «Measured Impacts of Air Conditioner Condenser Shading»: بهبود راندمان ≈ ‏۱٫۲٪ به‌ازای هر ‏°F کاهش دمای هوای ورودی کندانسور؛ بهترین سایت ~۳٪ صرفه‌جویی روزانه؛ انسداد گردش هوا می‌تواند اثر را منفی کند.
- Applied Energy 2010 (doi:10.1016/j.apenergy.2010.04.010): افزایش COP ایده‌آل سایه ≤ ‏۲٫۵٪، واقعی ≤ ‏۱٪.
- در مدل پروژه: ΔT هوای ورودی کندانسور از این بازه‌ها می‌آید و از derating موجود `ACPerformanceMap` عبور می‌کند؛ همه ضرایب `ASSUMED`.

## دروازه دارایی

حجم کل GLB ≤ ‏۱MB ✅ (۱۶۳KB) · بدون CDN زمان اجرا ✅ (importmap به `./assets/`) · لایسنس کنار فایل ✅ · Fallback رویه‌ای در JS هنگام خطای لود GLB (اجباری در V3/V4).
