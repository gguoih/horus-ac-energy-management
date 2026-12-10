# راهنمای ایمنی AC Energy Management

**نسخه:** 0.1.0  
**تاریخ:** ۱۳ آذر ۱۴۰۳  
**وضعیت:** سند ایمنی الزامی - باید قبل از هر کار سخت‌افزاری مطالعه و امضا شود

---

## ۱. اصول بنیادین ایمنی

### ۱.۱ قاعده طلایی
> **هیچ‌گاه، تحت هیچ شرایطی، برق اصلی کولر (Mains Power) را برای منظور کنترل انرژی قطع و وصل نکنید.**

کنترل باید **فقط و فقط** از طریق:
1. فرستنده مادون قرمز (IR) - کنترل ترموستات/مد/فن
2. دکمه‌های فیزیکی روی بدنه کولر (در صورت دسترسی)

این اصل غیرقابل مذاکره است و نقض آن منجر به:
- از بین رفتن گارانتی کولر
- خطر آتش‌سوزی و ضربه برق
- آسیب به کمپرسور و بورد کنترلر کارخانه
- المسؤولیت حقوقی و جزری

### ۱.۲ چارچوب قانون و استاندارد
| استاندارد | حوزه | الزامیت |
|-----------|-------|---------|
| **IEC 60335-2-40** | ایمنی دستگاه‌های بخاری/یخچالی/کولر | مرجع طراحی کنترلر |
| **IEC 60730-1** | کنترل‌های اتوماتیک برای استفاده خانوادگی | مرجع کنترلر خارجی |
| **IEC 62304** | نرم‌افزار تجهیزات پزشکی (اصل برای Safety-critical) | مرجع توسعه نرم‌افزار |
| **ISIRI 60335-2-40** | استاندارد ملی ایران (مطابق IEC) | قانونی در ایران |
| **NFPA 70 (NEC)** / **IEC 60364** | سیم‌کشی الکتریکی ساختمان | الزامی برای هر اتصال برق |
| **IEC 61010-1** | ایمنی تجهیزات اندازه‌گیری/کنترل | برای ماژول پاور‌متر |

---

## ۲. ممنوعیت‌های مطلق (Hard Constraints)

### ۲.۱ کنترل مستقیم قدرت (Power Stage)
| ممنوعه | دلیل | جایگزین مجاز |
|---------|------|---------------|
| **رله/کنتاکتور روی فاز کولر** | سیکل‌های کوتاه، ضربه به کمپرسور، خطر قوس الکتریکی | کنترل IR |
| **تریاک/تیریستور (Phase Angle Control)** | هارمونیک، 노یز، عدم سازگاری با کمپرسور اینورتر | کنترل IR |
| **PWM روی درایو کمپرسور** | دور زدن حفاظت‌های IPM، خرابی IGBT | کنترل IR |
| **اتصال مستقیم به باس DC** | ولتاژ بالا (۳۰۰-۴۰۰V)، خطر مرگبار | هیچ جایگزین - ممنوع |
| **تغییر درایو/اینورتر کارخانه** | نیاز به طراحی تخصصی قدرت، مجوز ایمنی | هیچ جایگزین - ممنوع |
| **دور زدن سنسور دما/فشار کارخانه** | از بین رفتن حفاظت‌های حیاتی | مانیتورینگ موازی (Read-only) |

### ۲.۲ عملیات غیرمجاز
| عملیات | ممنوعه | توضیح |
|--------|--------|-------|
| لحیم کردن روی بورد کنترلر کارخانه | ✅ بله | هرگونه تغییر سخت‌افزاری داخلی کولر |
| برداشتن سنسورهای کارخانه | ✅ بله | فقط سنسورهای **اضافه** (External) مجاز |
| تغذیه کنترلر از بورد کارخانه | ⚠️ مشروط | فقط اگر بورد کارخانه خروجی ۵V/۳.۳V تخصصی با ایزوله داشته باشد |
| اتصال به UART/Modbus بورد کارخانه | ⚠️ مشروط | فقط Read-only، با ایزولاسیون آپتیکال |

---

## ۳. معماری ایمنی (Safety Architecture)

### ۳.۱ لایه‌های دفاع (Defense in Depth)
```
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 0: PHYSICAL                            │
│  • فیوز 1A تاخیر‌دار روی تغذیه کنترلر                          │
│  • MOV / Varistor 275VAC روی ورودی مان                         │
│  • Common Mode Choke برای حذف نویز                              │
│  • ایزولاسیون گالوانی (PSU ایزوله HLK-PM03)                    │
│  • جداسازی فیزیکی سیم‌های مان از سیگنال‌های پایین‌ولتاژ         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 1: HARDWARE                            │
│  • Watchdog سخت‌افزاری ESP32 (HW WDT - 30s)                    │
│  • Brown-out Detector (BOD) روی ESP32                          │
│  • GPIOهای حیاتی در حالت Pull-up/down پیش‌فرض امن              │
│  • IR LED با ترانزیستور (نه مستقیم از GPIO)                    │
│  • محافظت ESD روی تمام GPIOهای خارجی                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 2: FIRMWARE                            │
│  • Task Watchdog (TWDT) - ریست اگر Task مسدود شود             │
│  • Interrupt Watchdog - ریست اگر ISR قفل شود                  │
│  • Fail-safe State Machine (siehe زیر)                        │
│  • Safe Defaults: در Boot، تمام خروجیها OFF                    │
│  • CRC بر فریم‌ور (OTA verification)                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 3: APPLICATION (CONTROLLER)            │
│  • Compressor Protection: Min ON/OFF time, Max cycles/hr      │
│  • Sensor Validation: Range check, Rate-of-change, Timeout     │
│  • Communication Monitor: Host heartbeat, Auto-failover        │
│  • Safety Interlocks: Over-temp, Over-current, PF limit        │
│  • Audit Trail: تمام تصمیم‌ها با Reasoning لاگ می‌شوند          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 4: OPERATIONAL                         │
│  •절차 lançado پیش از تست (Pre-test Checklist)                 │
•   • مانیتورینگ انسانی در حین تست (Human-in-the-loop)           │
│  • دکمه Emergency Stop فیزیکی روی کنترلر                        │
│  • ریموت کارخانه همیشه در دسترس برای Override                 │
│  • اسناد ایمنی و процедуرهای اضطراری                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## ۴. ماشین حالت Fail-Safe (Fail-Safe State Machine)

### ۴.۱ حالت‌های کنترلر
```c
typedef enum {
    STATE_INIT         = 0,  // khởi động، چک‌های خودآزمایی
    STATE_IDLE         = 1,  // منتظر، کولر OFF، مانیتورینگ فعال
    STATE_ACTIVE_COOL  = 2,  // کنترل فعال، کولر ON، محافظت‌ها فعال
    STATE_COOLDOWN     = 3,  // Min OFF time enforcement
    STATE_STARTUP      = 4,  // Min ON time enforcement
    STATE_HOLD         = 5,  // در انتظار شرط (مثلاً دمای مناسب)
    STATE_FAIL_SAFE    = 6,  // 🔴 حالت ایمن - کنترل کارخانه فعال
    STATE_ERROR        = 7,  // خطای غیرقابل بازیابی، نیاز به ریست دستی
    STATE_OTA_UPDATE   = 8   // در حال آپدیت فریم‌ور
} controller_state_t;
```

### ۴.۲ شروط انتقال به FAIL_SAFE (Priority 1 - Highest)
| شرط | عمل | اولویت |
|------|-----|--------|
| **Watchdog Reset** (HW/TWDT) | بلافاصله به FAIL_SAFE | 1 |
| **Brown-out Detect** (VCC < 2.7V) | بلافاصله به FAIL_SAFE | 1 |
| **Stack Overflow / Heap Exhaustion** | بلافاصله به FAIL_SAFE | 1 |
| **Sensor Timeout** (> 60s بدون داده) | به FAIL_SAFE بعد از ۳ تلاش | 2 |
| **Communication Loss** (> 30s بدون Host heartbeat) | به FAIL_SAFE | 2 |
| **Invalid Sensor Reading** (Out of range > 5x) | به FAIL_SAFE | 2 |
| **Compressor Protection Violation** (Min ON/OFF breach) | принудиاً STATE_COOLDOWN/STARTUP | 3 |
| **Over-temperature Indoor** (> 35°C) | ارسال POWER OFF به کولر، FAIL_SAFE | 1 |
| **Over-current/Power** (> 150% rated) | ارسال POWER OFF، FAIL_SAFE | 1 |
| **Power Factor < 0.7** (persistent) | WARNING، مانیتورینگ | 4 |

### ۴.۳ رفتار در FAIL_SAFE
```c
void enter_fail_safe(fail_reason_t reason) {
    // 1. قطع فوری کنترل IR
    ir_transmitter_send(IR_CMD_POWER_OFF);  // اطمینان از خاموش کولر
    
    // 2. غیرفعال کردن تمام کنترل‌های هوشمند
    controller_enable = false;
    
    // 3. تنظیم خروجی‌های GPIO به حالت امن
    gpio_set_level(PIN_IR_TX, 0);
    gpio_set_level(PIN_LED_ERROR, 1);  // LED قرمز روشن
    
    // 4. لاگ کردن دلیل
    log_event(EVENT_FAIL_SAFE, reason, timestamp);
    
    // 5. ارسال هشدار به Host (اگر ارتباط برقرار است)
    send_telemetry_alert(reason);
    
    // 6. در این حالت: فقط مانیتورینگ سنسورها، بدون کنترل
    // کنترل کارخانه کولر (ترموستات داخلی) کاملاً مستقل و فعال است
}
```

### ۴.۴ خروج از FAIL_SAFE
- **فقط با ریست دستی** (دکمه فیزیکی روی کنترلر یا Power Cycle)
- **شرط:** همه شرایط ایمنی برطرف شده باشند
- **لاگ:** دلیل FAIL_SAFE و زمان باقی ماندن در آن ثبت شود

---

## ۵. حفاظت‌های کمپرسور (Compressor Protection)

### ۵.۱ محدودیت‌های سخت‌افزاری (Hardware-enforced)
| پارامتر | مقدار پیشنهادی | منبع | قابل تنظیم |
|---------|----------------|------|------------|
| **Min ON Time** | 180 ثانیه (۳ دقیقه) | دیتاشیت کمپرسور Rotary | ❌ Hard-coded در Firmware |
| **Min OFF Time** | 300 ثانیه (۵ دقیقه) | دیتاشیت کمپرسور Rotary | ❌ Hard-coded در Firmware |
| **Max Cycles/Hour** | 6 سیکل | IEC 60335-2-40 / سازنده | ❌ Hard-coded |

### ۵.۲ پیاده‌سازی در State Machine
```c
// در هر چرخه کنترل (Control Loop - 1Hz):
bool compressor_protection_check(bool desired_on) {
    static uint32_t last_on_time = 0;
    static uint32_t last_off_time = 0;
    static uint8_t cycles_this_hour = 0;
    static uint32_t hour_start = 0;
    
    uint32_t now = millis();
    
    // Reset hourly counter
    if (now - hour_start > 3600000) {
        cycles_this_hour = 0;
        hour_start = now;
    }
    
    // Max cycles check
    if (desired_on && cycles_this_hour >= MAX_CYCLES_PER_HOUR) {
        log_warning("MAX_CYCLES_EXCEEDED");
        return false;  // Force OFF
    }
    
    if (desired_on) {  // Want to turn ON
        if (last_off_time > 0 && (now - last_off_time) < MIN_OFF_TIME_MS) {
            return false;  // Still in cooldown
        }
        // OK to start
        last_on_time = now;
        cycles_this_hour++;
        return true;
    } else {  // Want to turn OFF
        if (last_on_time > 0 && (now - last_on_time) < MIN_ON_TIME_MS) {
            return true;  // Force stay ON (min on time)
        }
        // OK to stop
        last_off_time = now;
        return false;
    }
}
```

### ۵.۳ تست‌های الزامی حفاظت
| تست | سناریو | انتظار |
|-----|---------|--------|
| **TC_PROT_01** | درخواست OFF بلافاصله بعد از ON | کولر برای ۱۸۰ث بماند ON |
| **TC_PROT_02** | درخواست ON بلافاصله بعد از OFF | کولر برای ۳۰۰ث بماند OFF |
| **TC_PROT_03** | ۷ درخواست ON/OFF در کمتر از ۱ ساعت | ۶ امین.accept، ۷ امین.reject |
| **TC_PROT_04** | ریست کنترلر در حین Min ON | بعد از بوت، Min ON تکمیل شود |
| **TC_PROT_05** | Watchdog reset در حین Min OFF | بعد از بوت، Min OFF تکمیل شود |

---

## ۶. اعتبارسنجی سنسورها (Sensor Validation)

### ۶.۱ محدوده‌های مجاز (Sanity Checks)
| سنسور | Min | Max | Rate Max | Timeout |
|--------|-----|-----|----------|---------|
| Indoor Temp (°C) | -10 | 60 | 5°C/min | 60s |
| Indoor RH (%) | 0 | 100 | 20%/min | 60s |
| Outdoor Temp (°C) | -20 | 60 | 3°C/min | 60s |
| Supply Air Temp (°C) | -10 | 60 | 10°C/min | 60s |
| Voltage (V) | 180 | 260 | 50V/s | 10s |
| Current (A) | 0 | 20 | 10A/s | 10s |
| Power (W) | 0 | 5000 | 2000W/s | 10s |
| Energy (kWh) | 0 | 1000 | monotonic | 60s |
| Frequency (Hz) | 47 | 52 | 1Hz/s | 10s |
| Power Factor | 0.5 | 1.0 | 0.2/s | 10s |

### ۶.۲ الگوریتم اعتبارسنجی
```python
def validate_sensor_reading(
    sensor_id: str, value: float, timestamp: float
) -> ValidationResult:
    spec = SENSOR_SPECS[sensor_id]

    # 1. Range check
    if not (spec.min <= value <= spec.max):
        return ValidationResult.OUT_OF_RANGE

    # 2. Rate of change check (if previous reading exists)
    prev = get_last_reading(sensor_id)
    if prev:
        dt = timestamp - prev.timestamp
        if dt > 0:
            rate = abs(value - prev.value) / dt * 60  # per minute
            if rate > spec.rate_max:
                return ValidationResult.RATE_EXCEEDED

    # 3. Stuck sensor check (same value for too long)
    if is_stuck(sensor_id, value, timestamp, max_duration=300):
        return ValidationResult.STUCK

    # 4. Cross-validation (if redundant sensors)
    if has_redundant(sensor_id):
        redundant_val = get_redundant_reading(sensor_id)
        if abs(value - redundant_val) > spec.cross_tolerance:
            return ValidationResult.CROSS_VALIDATION_FAILED

    return ValidationResult.OK
```

### ۶.۳ اقدامات در صورت خطا
| سطح خطا | عمل |
|---------|------|
| **OUT_OF_RANGE** | بعد از ۳ بار متوالی → FAIL_SAFE |
| **RATE_EXCEEDED** | بعد از ۵ بار در ۱۰ دقیقه → WARNING، استفاده از مقدار قبلی |
| **STUCK** | بعد از ۵ دقیقه ثابت → FAIL_SAFE |
| **CROSS_VALIDATION_FAILED** | WARNING، استفاده از میانگین، اگر > ۳ بار → FAIL_SAFE |
| **TIMEOUT** (بدون داده) | بعد از ۶۰ ثانیه → FAIL_SAFE |

---

## ۷. ایمنی ارتباطات (Communication Safety)

### ۷.۱ پروتکل Host ↔ ESP32
| مکانیزم | پارامتر | مقدار |
|---------|---------|-------|
| **Heartbeat** | Host → ESP32 | هر ۵ ثانیه (Command: `{"cmd":"heartbeat"}`) |
| **Watchdog Comm** | ESP32 | Timeout ۳۰ ثانیه → FAIL_SAFE |
| **Sequence Numbers** | هر دستور | الزامی، برای تشخیص تکرار/از دست رفتن |
| **ACK/NACK** | برای دستورات حیاتی | الزامی برای IR commands |
| **CRC32** | برای فریم‌های بزرگ (IR Learn, OTA) | الزامی |

### ۷.۲ سناریوهای قطع ارتباط
| سناریو | رفتار ESP32 | رفتار Host |
|---------|-------------|-------------|
| **USB Cable Unplugged** | ۳۰ث صبر → FAIL_SAFE → کنترل کارخانه | تشخیص قطع → هشدار بصری/صوتی، ذخیره لاک |
| **Host Crash** | همان بالا | N/A |
| **Buffer Overflow** | فلش کردن بافر، درخواست Retry | Retry با 백‌اوف exponentiel |
| **CRC Error** | NACK، درخواست Retry | Retry حداکثر ۳ بار |

---

## ۸. ایمنی آپدیت فریم‌ور (OTA Safety)

### ۸.۱ پارتیشن‌بندی پیشنهادی
```
Flash Map (4MB):
┌─────────────────────────────────────┐
│ Bootloader (64KB)                   │  به‌روزرسانی نمی‌شود
├─────────────────────────────────────┤
│ Partition Table (4KB)               │
├─────────────────────────────────────┤
│ NVS (Keys, Config, IR Codes) 256KB  │  Preserved across OTA
├─────────────────────────────────────┤
│ Factory App (1MB)                   │  Fallback - Golden Image
├─────────────────────────────────────┤
│ OTA_0 App (1MB)                     │  Active App
├─────────────────────────────────────┤
│ OTA_1 App (1MB)                     │  Next Update Target
├─────────────────────────────────────┤
│ phy_init (4KB)                      │
└─────────────────────────────────────┘
```

### ۸.۲ Quy trình OTA ایمن
1. **Host:** ارسال `ota_start` با size, CRC32, version
2. **ESP32:** چک فضای خالی، نسخه (anti-rollback)، CRC
3. **ESP32:** ورود STATE_OTA_UPDATE، غیرفعال کردن کنترل، LED نارنجی Blink
4. **Host:** ارسال chunkها (4KB هر کدام) با CRC16
5. **ESP32:** Verify هر chunk، Write به partition خالی
6. **ESP32:** پس از کامل، Verify کامل image (SHA256/CRC32)
7. **ESP32:** Set boot partition، reboot
8. **Boot:** Self-test (RAM, Flash, Sensors) → OK → STATE_INIT
9. **Host:** Verify boot موفق، تأیید نسخه جدید

### ۸.۳ Rollback خودکار
- اگر Self-test در Boot fail شود → Auto rollback به Factory/OTA_0 قبلی
- حداکثر ۳ بار تلاش → قفل در Factory، نیاز به برنامه‌ریزی سریال

---

## ۹. تست‌های ایمنی الزامی (Safety Test Suite)

### ۹.۱ تست‌های واحد (Unit Tests - Firmware)
```c
// tests/safety/test_compressor_protection.c
TEST(test_min_on_time_enforced)
TEST(test_min_off_time_enforced)
TEST(test_max_cycles_per_hour_enforced)
TEST(test_protection_survives_reset)

// tests/safety/test_sensor_validation.c
TEST(test_range_check_rejects_out_of_bounds)
TEST(test_rate_limit_rejects_spikes)
TEST(test_timeout_triggers_fail_safe)
TEST(test_cross_validation_detects_drift)

// tests/safety/test_fail_safe.c
TEST(test_watchdog_reset_enters_fail_safe)
TEST(test_brown_out_enters_fail_safe)
TEST(test_comm_loss_enters_fail_safe)
TEST(test_over_temp_enters_fail_safe)
TEST(test_fail_safe_sends_power_off)
TEST(test_fail_safe_requires_manual_reset)

// tests/safety/test_ir_safety.c
TEST(test_ir_only_sends_valid_protocols)
TEST(test_ir_power_off_always_works)
TEST(test_ir_no_spurious_transmission_on_boot)
```

### ۹.۲ تست‌های یکپارچگی (Integration Tests - HIL)
| تست | توضیح | Pass Criteria |
|-----|---------|---------------|
| **INT_SAF_01** | قطع کابل USB در حین کنترل فعال | < ۳۰ث → FAIL_SAFE → IR POWER OFF ارسال شود |
| **INT_SAF_02** | سنسور دما قطع شود (سیم بریده) | < ۶۰ث → FAIL_SAFE |
| **INT_SAF_03** | PZEM خوانده نمی‌شود (Modbus timeout) | WARNING، کنترل با'ultimo known value ادامه، بعد FAIL_SAFE |
| **INT_SAF_04** | درخواست تغییر سریع ست‌پوینت (هر ۱۰ ثانیه) | Anti-short-cycle فعال، Min ON/OFF رعایت شود |
| **INT_SAF_05** | دمای داخلی به ۳۶°C برسد (Heat gun test) | بلافاصله IR POWER OFF، FAIL_SAFE |
| **INT_SAF_06** | جریان از ۱۵A تجاوز کند (Simulated) | IR POWER OFF، FAIL_SAFE |
| **INT_SAF_07** | Brown-out شبیه‌سازی (VCC = 2.5V) | HW Reset → FAIL_SAFE |
| **INT_SAF_08** | OTA Update در حین کنترل | کنترل غیرفعال، بعد از Boot_self_test فعال |

### ۹.۳ تست‌های سیستم (System Tests - Real AC)
| تست | توضیح | Pass Criteria |
|-----|---------|---------------|
| **SYS_SAF_01** | تست کامل ۲۴ ساعته با Fail-safe injection | هیچ کنترل ناپایداری، کولر سالم |
| **SYS_SAF_02** | تست قطع برق شهر (Grid outage) | کنترلر از UPS کار کند، داده از دست نردد |
| **SYS_SAF_03** | تست Override دستی (ریموت کارخانه) | ریموت کارخانه همیشه اولویت داشته باشد |

---

## ۱۰. مدار ایمنی پیشنهادی (Safety Circuit Schematic)

```
                    AC MAINS (220V)
                          │
                    ┌─────┴─────┐
                    │  FUSE 1A  │  ◄── Slow-blow (T1A)
                    │  (T1A)    │
                    └─────┬─────┘
                          │
                    ┌─────┴─────┐
                    │   MOV     │  ◄── 275VAC, 10kA (10D471K)
                    │  10D471K  │
                    └─────┬─────┘
                          │
                    ┌─────┴─────┐
                    │  CM CHOKE │  ◄── ≥ 10mH, ≥ 1A
                    │  (Common  │
                    │   Mode)   │
                    └─────┬─────┘
                          │
              ┌───────────┼───────────┐
              ▼           ▼           ▼
        ┌─────────┐ ┌─────────┐ ┌─────────┐
        │  PZEM   │ │  HLK-   │ │  (Spare)│
        │ 004T    │ │ PM03    │ │         │
        │ (CT on  │ │ 3.3V    │ │         │
        │  Phase) │ │ 900mA   │ │         │
        └────┬────┘ └────┬────┘ └─────────┘
             │           │
             │      ┌────┴────┐
             │      │         │
             ▼      ▼         ▼
        ┌─────────────────────────┐
        │        ESP32            │
        │  ┌─────────────────┐    │
        │  │ 3.3V Rail       │    │
        │  │ (TVS SMAJ3.3A)  │    │
        │  └─────────────────┘    │
        │           │             │
        │  ┌────────┼────────┐    │
        │  ▼        ▼        ▼    │
        │ GPIO25  GPIO26  GPIO27  │
        │ IR_TX   IR_RX   1-Wire  │
        │ (RMT)   (RMT)   DS18B20 │
        │  via    via          │   │
        │  2N2222            │   │
        └─────────────────────────┘
             │
      ┌──────┼──────┐
      ▼      ▼      ▼
   LED_OK LED_ERR LED_COMM
   (Grn)  (Red)   (Blu)
```

---

## ۱۱. مدیریت ریسک (Risk Assessment Matrix)

| خطر | احتمال (1-5) | شدت (1-5) | RPN | اقدامات کاهش | وضعیت |
|-----|--------------|-----------|-----|--------------|-------|
| ضربه برق به کاربر | 2 | 5 | 10 | ایزولاسیون گالوانی، محفظه IP20، keine accessible conductors | ✅ کنترل شده |
| آتش‌سوزی به دلیل корот مدار | 2 | 5 | 10 | فیوز، MOV، تشیه کردن PCB، مواد UL94-V0 | ✅ کنترل شده |
| خرابی کمپرسور به دلیل سیکل کوتاه | 3 | 4 | 12 | Min ON/OFF در HW/SW، Max cycles/hr | ✅ کنترل شده |
| کنترلر Crash در حین کار | 3 | 3 | 9 | Watchdog، Fail-safe، Manual reset | ✅ کنترل شده |
| داده نادرست از سنسور | 3 | 3 | 9 | Validation، Cross-check، Timeout | ✅ کنترل شده |
| فرمان IR نادرست ارسال شود | 2 | 3 | 6 | Protocol validation، Learn verification | ✅ کنترل شده |
| قطع ارتباط Host | 4 | 2 | 8 | Heartbeat، Auto Fail-safe | ✅ کنترل شده |
| OTA Update خراب شود | 2 | 4 | 8 | Dual partition، Rollback، CRC verify | ✅ کنترل شده |
| محفظه باز/دسترسی به بخش زنده | 2 | 5 | 10 | سcrew محفظه، برچسب هشدار، IP20 | ✅ کنترل شده |

---

## ۱۲. اسناد و سوابق (Documentation & Records)

### ۱۲.۱ اسناد الزامی در پروژه
| سند | محل | به‌روزرسانی |
|-----|------|-------------|
| **SAFETY_GUIDE_FA.md** (این سند) | Root/docs/safety/ | هر تغییر معماری |
| **HARDWARE_REQUIREMENTS_FA.md** | Root/docs/hardware/ | هر تغییر بوم |
| **REAL_TEST_GUIDE_FA.md** | Root/docs/testing/ | هر تست جدید |
| **CHANGELOG.md** | Root/ | هر کامیت |
| **Test Reports** | validation/hardware_tests/ | هر تست |
| **Calibration Records** | validation/calibration/ | هر ۶ ماه |
| **Incident Log** | validation/incidents/ | بلافاصله پس از رویداد |

### ۱۲.۲ فرم‌های امضای ایمنی
قبل از هر فاز سخت‌افزاری، فرم زیر باید تکمیل و امضا شود:

```
SAFETY SIGN-OFF FORM
====================
Phase: [HIL Setup / Real AC Test / PCB Prototype / Production]
Date: _______________
Engineer: _______________  Signature: _______________
Supervisor: _______________  Signature: _______________

Checklist:
[ ] Electrical schematic reviewed against IEC 60364
[ ] Component datasheets verified for ratings
[ ] Isolation barriers confirmed (PSU, CT, Modbus)
[ ] Fuse/MOV/Choke installed and tested
[ ] Firmware safety tests passed (CI pipeline)
[ ] HIL safety tests passed (INT_SAF_01-08)
[ ] Fail-safe behavior demonstrated
[ ] Emergency stop procedure tested
[ ] Liability insurance confirmed
[ ] Qualified electrician available for mains work

Notes: _________________________________________________
        _________________________________________________
```

---

## ۱۳. تماس‌های اضطراری (Emergency Contacts)

| نقش | نام | تلفن | ایمیل |
|-----|-----|------|-------|
| **مهندس برق مسئول** | [نام] | [شماره] | [ایمیل] |
| **پزشک/اورژانس** | ۱۱۵ | - | - |
| **آتش‌نشانی** | ۱۲۵ | - | - |
| **پشتیبان پروژه** | [نام] | [شماره] | [ایمیل] |

---

## ۱۴. یادداشت‌های پایانی

1. **این سند الزامی است** - هر توسعه‌دهنده باید قبل از کار روی سخت‌افزار مطالعه و امضا کند
2. **تغییرات معماری ایمنی** نیازمند بازبینی و امضای مجدد است
3. **هر رویداد ایمنی** (Near-miss یا Incident) باید در Incident Log ثبت و بررسی شود
4. **آموزش دوره‌ای** - هر ۶ ماه یک جلسه مرور ایمنی با تیم
5. **بازبینی سالانه** - این سند سالانه بازبینی و به‌روزرسانی شود

> **"ایمنی گزینه‌ای نیست، پیش‌نیاز است. اگر مطمئن نیستید، متوقف شوید و بپرسید."**

---

*نسخه ۰.۱.۰ - ۱۳ آذر ۱۴۰۳ - پیش‌نویس مهندسی برای بررسی و تأیید*