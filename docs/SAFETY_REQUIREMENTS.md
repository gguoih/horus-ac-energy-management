# SAFETY REQUIREMENTS — AC Control Node

Status: REQUIREMENTS + current implementation state. Items marked
`NOT IMPLEMENTED` are gaps, not claims. Evidence levels are stated per row.

## 1. Core principles

1. The node never interrupts mains power and never opens the AC casing.
2. The AC unit's own protections (compressor overload, defrost, fan
   interlocks) always remain active; the node only sends remote-style
   commands.
3. On any doubt (bad sensor data, comm loss, invalid command) the node
   stops sending commands. It never invents a state change.
4. Setpoint and mode are clamped to the AC's remote-supported range
   (16–30 °C in the current Python adapters).

## 2. Requirements vs implementation

| # | Requirement | Where enforced | State |
|---|---|---|---|
| S1 | Indoor temp sanity band 10–45 °C; outside → safe mode, no commands | `SafetyManager` (`acsim/core`) defaults; firmware `readEnvironment` | IMPLEMENTED (both sides) |
| S2 | Compressor minimum ON time | Firmware `MIN_ON_SEC`; Python core `ACPerformanceMap.min_on_time_h` (config `min_on_time_h`) | IMPLEMENTED (ASSUMED 180 s = 0.05 h؛ با دفترچه کولر تأیید شود) |
| S3 | Compressor minimum OFF time | Firmware `MIN_OFF_SEC`; Python core `ACPerformanceMap.min_off_time_h` (config `min_off_time_h`) | IMPLEMENTED (ASSUMED 180 s = 0.05 h؛ با دفترچه کولر تأیید شود) |
| S4 | Setpoint clamp 16–30 °C (protocol dependent: Midea 17–30 °C) | `acsim/ir` adapters | IMPLEMENTED |
| S5 | Dry-mode fan lock, auto-mode fan/temperature locks | `acsim/ir` adapters | IMPLEMENTED (protocol rules) |
| S6 | Fail-safe on sensor read failure (NaN) | Firmware sketch; Python `MPC.compute` non-finite guard | IMPLEMENTED |
| S7 | Watchdog resets a hung node | Firmware `esp_task_wdt` | REFERENCE ONLY (not compiled/tested) |
| S8 | Host reports `transmission_ok=False` until hardware confirms | `acsim/ir/base.build_command_record` | IMPLEMENTED |
| S9 | No savings/compatibility claim without measured data | Dataset evidence levels (`acsim/canonical`) | IMPLEMENTED (process) |

## ۳. یادداشت تایمرهای محافظ کمپرسور در هسته پایتون

تایمرها در هر دو مدل `EnhancedFixedSpeedAC` و `EnhancedInverterAC` با
`apply_compressor_protection` اعمال می‌شوند و از config خوانده می‌شوند
(پیش‌فرض مدل ۰ = غیرفعال؛ مقادیر ASSUMED در `config.json` برابر ۰.۰۵
ساعت). caveat: با گام زمانی پیش‌فرض ۵ دقیقه، مقدار ۱۸۰ ثانیه زیر یک
گام است و عملاً فقط وقتی اثر می‌گذارد که dt کوچک‌تر از زمان محافظت
باشد. تست‌های `test_fixed_speed_min_on_blocks_stop`،
`test_fixed_speed_min_off_blocks_restart` و
`test_inverter_min_on_keeps_min_load` این رفتار را با dt=۰.۱ ساعت
راستی‌آزمایی می‌کنند.

توان فن داخلی نیز جدا مدل می‌شود (`fan_power_w` در نقطه کارکرد،
`fan_energy_kwh` در خلاصه شبیه‌سازی)؛ مقادیر config با برچسب ASSUMED
هستند (دورثابت ۴۵ وات، اینورتر ۳۵ وات).

## 4. Electrical and physical safety (hardware phase)

- Node powered by isolated 5 V USB supply only; never from AC internal rails.
- IR LED stage is low-voltage DC; no user-accessible mains parts.
- Power-meter module (if fitted) measures at the plug/socket by a qualified
  electrician; the project team does not splice compressor wiring.
- Keep the node and sensor away from condensate drip paths.
- First hardware power-up: verify transmission with a camera/phone IR check
  and a second ESP32 receiver before any closed-loop run against a live AC.

## 5. Validation owed before any real-home deployment

1. Compile firmware with a pinned IRremoteESP8266 version; record version.
2. Bench-verify each protocol frame against the original remote.
3. Measure minimum on/off behavior on the target AC (does the unit itself
   enforce delays?).
4. Run ≥1 week A/B (baseline vs optimized) with power-meter data before
   publishing any savings figure.
