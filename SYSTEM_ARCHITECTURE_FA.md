# معماری سیستم AC Energy Management

**نسخه:** 0.1.0  
**تاریخ:** ۱۳ آذر ۱۴۰۳  
**وضعیت:** پیش‌نویس مهندسی - در حال توسعه

---

## ۱. نمای کلی معماری

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AC ENERGY MANAGEMENT PLATFORM                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │  SIMULATION  │  │  HARDWARE    │  │  EXPERIMENT  │  │  DASHBOARD   │   │
│  │   ENGINE     │◄─┤  INTERFACE   │──┤  MANAGER     │──┤   (Streamlit)│   │
│  │  (SIL)       │  │  (HIL/Real)  │  │              │  │              │   │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘   │
│         │                 │                 │                 │           │
│         ▼                 ▼                 ▼                 ▼           │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    CORE ENGINEERING LAYER                            │  │
│  ├──────────────┬──────────────┬──────────────┬────────────────────────┤  │
│  │ Thermal      │ AC Models    │ Controllers  │ Weather Engine         │  │
│  │ Engine       │ (Fixed/Inv)  │ (Smart/Rule) │ (EPW Parser)           │  │
│  └──────────────┴──────────────┴──────────────┴────────────────────────┘  │
│  ┌──────────────┬──────────────┬──────────────┬────────────────────────┐  │
│  │ Energy       │ Data         │ Validation   │ Safety & Fault         │  │
│  │ Engine       │ Manager      │ Framework    │ Management             │  │
│  └──────────────┴──────────────┴──────────────┴────────────────────────┘  │
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    DATA PERSISTENCE LAYER                            │  │
│  ├──────────────┬──────────────┬──────────────┬────────────────────────┤  │
│  │ CSV/JSON     │ SQLite       │ Config       │ Experiment Logs        │  │
│  │ Results      │ (Future)     │ (YAML/JSON)  │ & Metadata             │  │
│  └──────────────┴──────────────┴──────────────┴────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## ۲. لایه‌های معماری

### ۲.۱ لایه شبیه‌سازی (Simulation Layer) - SIL
**وضعیت:** ✅ پیاده‌سازی شده (نیاز به ارتقا)

**مولفه‌ها:**
- `acsim/models/thermal.py` - موتور حرارتی 1R1C
- `acsim/models/air_conditioner.py` - مدل‌های AC (Fixed/Inverter)
- `acsim/models/simulation.py` - حلقه شبیه‌سازی و خروجی
- `acsim/weather/epw_parser.py` - **پیش‌نویس: parser داده EPW واقعی**

**ورودی‌ها:**
- پیکربندی JSON/YAML
- فایل‌های EPW آب‌وهوایی
- پارامترهای اتاق و ساختمان

**خروجی‌ها:**
- CSV سری‌های زمانی (دما، توان، انرژی)
- JSON خلاصه نتایج
- نمودارهای PNG

### ۲.۲ لایه رابط سخت‌افزار (Hardware Interface Layer) - HIL/Real
**وضعیت:** ❌ پیاده‌سازی نشده - **طراحی در این سند**

**معماری پیشنهادی (Abstraction Layer):**

```python
# hardware/interfaces/__init__.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class SensorType(Enum):
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    POWER = "power"
    ENERGY = "energy"
    IR_STATUS = "ir_status"


class SensorStatus(Enum):
    OK = "ok"
    ERROR = "error"
    DISCONNECTED = "disconnected"
    CALIBRATION_NEEDED = "calibration_needed"


@dataclass
class SensorReading:
    timestamp: float  # Unix timestamp
    device_id: str  # Unique device identifier
    sensor_id: str  # Unique sensor identifier
    sensor_type: SensorType
    value: float
    unit: str  # SI unit (C, %, W, kWh, etc.)
    status: SensorStatus
    error_code: Optional[int] = None
    metadata: Optional[dict] = None


class TemperatureSensor(ABC):
    @abstractmethod
    def read(self) -> SensorReading: ...

    @abstractmethod
    def calibrate(self, reference_value: float) -> bool: ...

    @abstractmethod
    def get_info(self) -> dict: ...


class HumiditySensor(ABC):
    @abstractmethod
    def read(self) -> SensorReading: ...


class PowerMeter(ABC):
    @abstractmethod
    def read_power(self) -> SensorReading: ...  # Active power (W)
    @abstractmethod
    def read_energy(self) -> SensorReading: ...  # Energy (kWh)
    @abstractmethod
    def read_voltage_current(self) -> tuple[SensorReading, SensorReading]: ...
    @abstractmethod
    def read_power_factor(self) -> SensorReading: ...


class IRTransmitter(ABC):
    @abstractmethod
    def send_command(self, command: IRCommand) -> bool: ...

    @abstractmethod
    def learn_command(self, timeout_sec: float) -> Optional[IRCommand]: ...


class IRReceiver(ABC):
    @abstractmethod
    def start_listening(self, callback): ...
    @abstractmethod
    def stop_listening(self): ...


@dataclass
class IRCommand:
    protocol: str  # NEC, Mitsubishi, LG, etc.
    data: bytes
    frequency_khz: float = 38.0
    repeat_count: int = 1


class HardwareInterface(ABC):
    """رابط اصلی کنترلر سخت‌افزاری"""

    @abstractmethod
    def connect(self) -> bool: ...

    @abstractmethod
    def disconnect(self): ...

    @abstractmethod
    def get_temperature_sensor(self) -> TemperatureSensor: ...

    @abstractmethod
    def get_humidity_sensor(self) -> HumiditySensor: ...

    @abstractmethod
    def get_power_meter(self) -> PowerMeter: ...

    @abstractmethod
    def get_ir_transmitter(self) -> IRTransmitter: ...

    @abstractmethod
    def get_ir_receiver(self) -> IRReceiver: ...

    @abstractmethod
    def get_system_info(self) -> dict: ...

    @abstractmethod
    def enter_bootloader(self) -> bool: ...  # برای آپدیت فریم‌ور
```

**پیاده‌سازی‌های پیشنهادی:**
| Interface | Mock (SIL) | ESP32 Serial | ESP32 WiFi | USB-HID |
|-----------|------------|--------------|------------|---------|
| TemperatureSensor | ✅ | ✅ | ✅ | - |
| HumiditySensor | ✅ | ✅ | ✅ | - |
| PowerMeter | ✅ | ✅ (Modbus) | ✅ (Modbus) | - |
| IRTransmitter | ✅ | ✅ (RMT) | ✅ (RMT) | - |
| IRReceiver | ✅ | ✅ (RMT) | ✅ (RMT) | - |

### ۲.۳ لایه کنترلر هوشمند (Intelligent Controller Layer)
**وضعیت:** ⚠️ پایه پیاده‌سازی شده - **نیاز به State Machine کامل**

**معماری پیشنهادی:**

```python
# acsim/controllers/intelligent_controller.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Callable
import time


class ControllerMode(Enum):
    OFF = "off"
    COOL = "cool"
    DRY = "dry"
    FAN = "fan"
    AUTO = "auto"


class ControllerState(Enum):
    INITIALIZING = "initializing"
    IDLE = "idle"
    ACTIVE_COOLING = "active_cooling"
    COOLDOWN = "cooldown"  # انتظار min_off_time
    STARTUP_DELAY = "startup_delay"  # انتظار min_on_time
    ERROR = "error"
    FAIL_SAFE = "fail_safe"  # حالت ایمن - کنترل کارخانه فعال


@dataclass
class ControllerConfig:
    # محدودیت‌های کمپرسور (ایمنی)
    min_on_time_sec: float = 180.0  # حداقل زمان روشن ماندن
    min_off_time_sec: float = 300.0  # حداقل زمان خاموش ماندن
    max_cycles_per_hour: int = 6  # حداکثر سیکل در ساعت

    # محدوده آسایش
    comfort_temp_min_c: float = 22.0
    comfort_temp_max_c: float = 26.0
    comfort_humidity_max_pct: float = 65.0

    # استراتژی کنترل
    use_predictive: bool = False
    occupancy_schedule: Optional[dict] = None

    # ایمنی
    max_indoor_temp_c: float = 35.0  # دماي خطرناک داخلی
    sensor_timeout_sec: float = 60.0  # Timeout حسگر
    comm_timeout_sec: float = 30.0  # Timeout ارتباط سخت‌افزار


@dataclass
class ControllerInputs:
    indoor_temp_c: float
    indoor_humidity_pct: float
    outdoor_temp_c: float
    occupancy: bool
    timestamp: float
    ac_power_w: float = 0.0
    ac_status: str = "unknown"  # on, off, error


@dataclass
class ControllerOutputs:
    target_mode: ControllerMode
    target_temp_c: Optional[float]
    fan_speed: str  # auto, low, medium, high
    ir_command: Optional[IRCommand]
    reasoning: str  # دلیل تصمیم‌گیری برای لاگ/دیباگ
    safety_flags: list[str]


class IntelligentController(ABC):
    """کنترلر هوشمند با مدیریت حالت و ایمنی"""

    def __init__(self, config: ControllerConfig):
        self.config = config
        self.state = ControllerState.INITIALIZING
        self.last_transition_time = time.time()
        self.cycle_count = 0
        self.last_hour = int(time.time() // 3600)
        self.fault_flags = []

    @abstractmethod
    def compute(self, inputs: ControllerInputs) -> ControllerOutputs: ...

    def _check_safety(self, inputs: ControllerInputs) -> list[str]:
        """بررسی شرایط ایمنی - اولویت ۱"""
        flags = []

        # دمای خطرناک داخلی
        if inputs.indoor_temp_c > self.config.max_indoor_temp_c:
            flags.append("OVERTEMP_INDOOR")

        # Timeout حسگر
        # (نیاز به timestamp آخرین خوانده شدن حسگر)

        # Timeout ارتباط
        # (نیاز به timestamp آخرین ارتباط موفق)

        # تعداد سیکل بالا
        current_hour = int(inputs.timestamp // 3600)
        if current_hour != self.last_hour:
            self.cycle_count = 0
            self.last_hour = current_hour
        if self.cycle_count >= self.config.max_cycles_per_hour:
            flags.append("MAX_CYCLES_EXCEEDED")

        return flags

    def _enforce_compressor_protection(
        self, desired_on: bool, current_state: ControllerState
    ) -> tuple[bool, ControllerState]:
        """اجرا کردن محدودیت‌های کمپرسور (anti-short-cycle)"""
        now = time.time()
        time_in_state = now - self.last_transition_time

        if current_state == ControllerState.ACTIVE_COOLING:
            if not desired_on:
                if time_in_state < self.config.min_on_time_sec:
                    return True, ControllerState.ACTIVE_COOLING  # اجبار به ماندن روشن
                else:
                    return False, ControllerState.COOLDOWN

        elif current_state == ControllerState.COOLDOWN:
            if desired_on:
                if time_in_state < self.config.min_off_time_sec:
                    return False, ControllerState.COOLDOWN  # اجبار به ماندن خاموش
                else:
                    return True, ControllerState.STARTUP_DELAY

        elif current_state == ControllerState.STARTUP_DELAY:
            if time_in_state >= 10.0:  # زمان استارت‌آپ
                return True, ControllerState.ACTIVE_COOLING

        return desired_on, current_state
```

### ۲.۴ لایه موتور آب‌هوایی (Weather Engine)
**وضعیت:** ❌ پیاده‌سازی نشده - **طراحی در این سند**

```python
# acsim/weather/epw_parser.py
from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path
import pandas as pd


@dataclass
class EPWRecord:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    dry_bulb_c: float  # دمای خشک
    wet_bulb_c: float  # دمای مرطوب
    dew_point_c: float  # نقطه شبنم
    relative_humidity_pct: float
    pressure_pa: float
    dni_wh_m2: float  # Direct Normal Irradiance
    dhi_wh_m2: float  # Diffuse Horizontal Irradiance
    ghi_wh_m2: float  # Global Horizontal Irradiance
    wind_direction_deg: float
    wind_speed_ms: float
    total_sky_cover: int  # 0-10
    opaque_sky_cover: int
    visibility_km: float
    ceiling_height_m: float
    present_weather_obs: int
    present_weather_codes: List[int]
    precip_water_mm: float
    aerosol_optical_depth: float
    snow_depth_cm: float
    days_since_last_snow: int
    albedo: float
    liquid_precip_depth_mm: float
    liquid_precip_rate: float


@dataclass
class WeatherScenario:
    name: str
    description: str
    start_date: str  # YYYY-MM-DD
    end_date: str
    records: List[EPWRecord]
    statistics: dict  # min/max/mean temp, humidity, solar, etc.


class EPWParser:
    """پارسر فایل EPW استاندارد EnergyPlus"""

    def __init__(self, filepath: Path):
        self.filepath = filepath
        self.header = {}
        self.records: List[EPWRecord] = []

    def parse(self) -> List[EPWRecord]:
        """پارس کامل فایل EPW"""
        with open(self.filepath, "r", encoding="latin-1") as f:
            lines = f.readlines()

        # پارس هدر (۸ خط اول)
        self._parse_header(lines[:8])

        # پارس داده‌ها
        self.records = self._parse_data(lines[8:])
        return self.records

    def _parse_header(self, lines: List[str]):
        # Location, Design Conditions, Typical/Extreme Periods,
        # Ground Temperatures, Holidays, Comments, Data Periods
        pass

    def _parse_data(self, lines: List[str]) -> List[EPWRecord]:
        records = []
        for line in lines:
            parts = line.strip().split(",")
            if len(parts) >= 35:
                records.append(
                    EPWRecord(
                        year=int(parts[0]),
                        month=int(parts[1]),
                        day=int(parts[2]),
                        hour=int(parts[3]),
                        minute=int(parts[4]),
                        dry_bulb_c=float(parts[6]),
                        wet_bulb_c=float(parts[7]),
                        dew_point_c=float(parts[8]),
                        relative_humidity_pct=float(parts[9]),
                        pressure_pa=float(parts[10]),
                        dni_wh_m2=float(parts[13]),
                        dhi_wh_m2=float(parts[14]),
                        ghi_wh_m2=float(parts[15]),
                        wind_direction_deg=float(parts[20]),
                        wind_speed_ms=float(parts[21]),
                        total_sky_cover=int(parts[22]),
                        opaque_sky_cover=int(parts[23]),
                        visibility_km=float(parts[24]),
                        ceiling_height_m=float(parts[25]),
                        present_weather_obs=int(parts[26]),
                        present_weather_codes=[int(x) for x in parts[27:36]],
                        precip_water_mm=float(parts[36]),
                        aerosol_optical_depth=float(parts[37]),
                        snow_depth_cm=float(parts[38]),
                        days_since_last_snow=int(parts[39]),
                        albedo=float(parts[40]),
                        liquid_precip_depth_mm=float(parts[41]),
                        liquid_precip_rate=float(parts[42]),
                    )
                )
        return records

    def get_hottest_day(self) -> WeatherScenario:
        """استخراج روز داغ‌ترین سال"""
        # گروه‌بندی بر اساس روز و محاسبه میانگین دمای خشک
        pass

    def get_design_day(self, percentile: float = 0.4) -> WeatherScenario:
        """روز طراحی بر اساس percentile (ASHARE 0.4%, 1%, 2%)"""
        pass

    def get_weekly_scenarios(self) -> List[WeatherScenario]:
        """تقسیم به سناریوهای هفتگی برای شبیه‌سازی طولانی"""
        pass

    def to_simulation_format(self, records: List[EPWRecord]) -> pd.DataFrame:
        """تبدیل به فرمت قابل استفاده در موتور شبیه‌سازی"""
        df = pd.DataFrame(
            [
                {
                    "timestamp": pd.Timestamp(
                        year=r.year,
                        month=r.month,
                        day=r.day,
                        hour=r.hour,
                        minute=r.minute,
                    ),
                    "outdoor_dry_bulb_c": r.dry_bulb_c,
                    "outdoor_wet_bulb_c": r.wet_bulb_c,
                    "outdoor_dew_point_c": r.dew_point_c,
                    "outdoor_rh_pct": r.relative_humidity_pct,
                    "pressure_pa": r.pressure_pa,
                    "dni_wh_m2": r.dni_wh_m2,
                    "dhi_wh_m2": r.dhi_wh_m2,
                    "ghi_wh_m2": r.ghi_wh_m2,
                    "wind_speed_ms": r.wind_speed_ms,
                    "wind_direction_deg": r.wind_direction_deg,
                }
                for r in records
            ]
        )
        df.set_index("timestamp", inplace=True)
        return df
```

---

## ۳. جریان داده (Data Flow)

### ۳.۱ حالت SIL (Software-in-the-Loop)
```
Config + EPW Weather
        │
        ▼
┌───────────────┐
│ Weather Engine│──► Outdoor conditions (temp, humidity, solar, wind)
└───────────────┘
        │
        ▼
┌───────────────┐
│ Thermal Engine│◄── Room params (UA, C, volume, windows, orientation)
└───────────────┘
        │
        ▼
┌───────────────┐     ┌───────────────┐
│  Controller   │────►│   AC Model    │──► Cooling capacity, Power input
│ (Intelligent) │     │ (Fixed/Inv)   │
└───────────────┘     └───────────────┘
        │                     │
        ▼                     ▼
┌─────────────────────────────────────┐
│         Simulation Loop             │
│  (dt = 5 min, 24h/weekly/annual)   │
└─────────────────────────────────────┘
        │
        ▼
┌───────────────┐
│ Energy Engine │──► kWh, kW, comfort metrics, compressor cycles
└───────────────┘
        │
        ▼
┌───────────────┐
│ Data Manager  │──► CSV + JSON + Plots
└───────────────┘
```

### ۳.۲ حالت HIL (Hardware-in-the-Loop)
```
┌──────────────────┐         Serial/USB          ┌──────────────────┐
│   PC Host        │◄────────────────────────────►│   ESP32 MCU      │
│   (Python)       │   SensorReadings + Commands │   (Firmware)     │
└────────┬─────────┘                               └────────┬─────────┘
         │                                                  │
         ▼                                                  ▼
┌──────────────────┐                              ┌──────────────────┐
│ SIL Simulation   │                              │ Real Sensors:    │
│ (Thermal Model)  │                              │ - SHT3x (T/RH)   │
│                  │                              │ - DS18B20 (T_out)│
└──────────────────┘                              │ - PZEM/ATM90E32  │
         │                                        │   (Power/Energy) │
         ▼                                        │ - IR LED (TX)    │
┌──────────────────┐                              │ - IR RX (opt.)   │
│ Controller       │                              └──────────────────┘
│ (State Machine)  │
└──────────────────┘
```

### ۳.۳ حالت Real AC Test
```
┌──────────────────┐         Serial/USB          ┌──────────────────┐
│   PC Host        │◄────────────────────────────►│   ESP32 MCU      │
│   (Dashboard)    │   Telemetry + Commands      │   (Firmware)     │
└────────┬─────────┘                               └────────┬─────────┘
         │                                                  │
         ▼                                                  ▼
┌──────────────────┐                              ┌──────────────────┐
│ Data Logger      │                              │ Real Sensors     │
│ (CSV + SQLite)   │                              │ (same as HIL)    │
└──────────────────┘                              └────────┬─────────┘
         │                                                  │
         ▼                                                  ▼
┌──────────────────┐                              ┌──────────────────┐
│ Analysis &       │                              │   SPLIT AC       │
│ Reporting        │                              │   (GPlus 24000)  │
└──────────────────┘                              │   IR Control ◄───┘
                                                   └──────────────────┘
```

---

## ۴. فرمت‌های داده استاندارد

### ۴.۱ Schema خروجی شبیه‌سازی (CSV)
```csv
# simulation_results.csv
timestamp,ac_kind,strategy,data_source,model_version,config_hash,
outdoor_dry_bulb_c,outdoor_wet_bulb_c,outdoor_rh_pct,
indoor_dry_bulb_c,indoor_rh_pct,
setpoint_c,occupied,
cooling_capacity_w,input_power_w,compressor_on,
energy_kwh_cumulative,
comfort_overtemp_degree_h,comfort_undertemp_degree_h,
compressor_starts,compressor_stops,compressor_runtime_h
```

### ۴.۲ Schema تلمتری سخت‌افزار (JSON Lines)
```json
{"timestamp": 1701964800.123, "device_id": "ESP32_AC_CTRL_001", 
 "sensor_id": "SHT3x_01", "sensor_type": "temperature", 
 "value": 24.56, "unit": "C", "status": "ok"}

{"timestamp": 1701964800.123, "device_id": "ESP32_AC_CTRL_001", 
 "sensor_id": "SHT3x_01", "sensor_type": "humidity", 
 "value": 48.2, "unit": "%", "status": "ok"}

{"timestamp": 1701964800.123, "device_id": "ESP32_AC_CTRL_001", 
 "sensor_id": "PZEM_01", "sensor_type": "power", 
 "value": 1842.5, "unit": "W", "status": "ok"}

{"timestamp": 1701964800.123, "device_id": "ESP32_AC_CTRL_001", 
 "sensor_id": "PZEM_01", "sensor_type": "energy", 
 "value": 12.345, "unit": "kWh", "status": "ok"}

{"timestamp": 1701964800.123, "device_id": "ESP32_AC_CTRL_001", 
 "sensor_id": "IR_TX_01", "sensor_type": "ir_command", 
 "value": "COOL_25C_AUTO", "unit": "enum", "status": "ok"}
```

### ۴.۳ پیکربندی (YAML) - جایگزین JSON برای خوانایی بهتر
```yaml
# config.yaml
simulation:
  duration_hours: 24
  dt_minutes: 5
  initial_indoor_c: 29.0
  
room:
  ua_w_per_k: 180.0
  thermal_capacity_wh_per_k: 4500.0
  volume_m3: 45.0
  window_area_m2: 4.0
  window_orientation: "south"
  window_shading_coeff: 0.7
  infiltration_ach: 0.5
  internal_gain_w_occupied: 350.0
  internal_gain_w_unoccupied: 80.0
  solar_gain_w_peak: 650.0
  
weather:
  epw_file: "weather/kashan_tmyx_2011_2025/IRN_ES_Kashan.407850_TMYx.2011-2025.epw"
  scenario: "hottest_day"  # or "design_day_0.4", "annual", "custom_week"
  
ac:
  fixed_speed:
    cooling_capacity_w: 7179      # از reference_unit_24000.json
    input_power_w: 2237           # برآورد از EER
    eer: 3.21
    cop: 3.21
    min_on_time_sec: 180
    min_off_time_sec: 300
    max_cycles_per_hour: 6
    
  inverter:
    max_cooling_capacity_w: 8000
    max_input_power_w: 2500
    min_fraction: 0.15
    
comfort:
  occupied_setpoint_c: 25.0
  unoccupied_setpoint_c: 27.0
  deadband_c: 0.6
  comfort_temp_min_c: 22.0
  comfort_temp_max_c: 26.0
  comfort_humidity_max_pct: 65.0
  
controller:
  type: "intelligent"  # baseline, scheduled, intelligent, mpc
  min_on_time_sec: 180
  min_off_time_sec: 300
  max_cycles_per_hour: 6
  max_indoor_temp_c: 35.0
  sensor_timeout_sec: 60.0
  comm_timeout_sec: 30.0
  
hardware:
  interface: "mock"  # mock, esp32_serial, esp32_wifi
  port: "COM3"
  baudrate: 115200
  
output:
  csv_enabled: true
  json_enabled: true
  plots_enabled: true
  data_source: "simulation"  # simulation, measurement, hil
  model_version: "v0.1.0"
```

---

## ۵. استراتژی تست و اعتبارسنجی

### ۵.۱ تست واحد (Unit Tests) - موجود
- `tests/test_models.py` - ۹ تست پاس شده

### ۵.۲ تست یکپارچگی (Integration Tests) - **نیاز به پیاده‌سازی**
```python
# tests/integration/test_simulation_pipeline.py
def test_epw_to_simulation_pipeline():
    """تست کامل از خواندن EPW تا خروجی CSV"""


def test_controller_ac_model_integration():
    """تست تعامل کنترلر و مدل AC"""


def test_energy_calculation_accuracy():
    """اعتبارسنجی محاسبه انرژی با داده‌های مرجع"""
```

### ۵.۳ تست رگرسیون (Regression Tests) - **نیاز به پیاده‌سازی**
- Baseline نتایج عددی برای تشخیص تغییرات ناخواسته
- ذخیره در `tests/baselines/`

### ۵.۴ تست با Hypothesis (Property-based) - **نیاز به پیاده‌سازی**
```python
@given(st.floats(min_value=-10, max_value=50))
def test_thermal_model_conservation(outdoor_temp):
    """حفظ انرژی در مدل حرارتی"""


@given(st.floats(min_value=0, max_value=10000))
def test_ac_power_non_negative(cooling_capacity):
    """قدرت ورودی منفی نشود"""
```

---

## ۶. مدیریت تنظیمات و نسخه‌گذاری

### ۶.۱ Config Management
```
config/
├── base.yaml              # تنظیمات پایه
├── simulation.yaml        # تنظیمات شبیه‌سازی
├── hardware.yaml          # تنظیمات سخت‌افزار
├── ac_units/
│   ├── gplus_24000.yaml   # مشخصات واحد مرجع
│   └── custom.yaml
├── rooms/
│   ├── standard_bedroom.yaml
│   └── living_room.yaml
└── scenarios/
    ├── kashan_hottest_day.yaml
    ├── kashan_design_week.yaml
    └── kashan_annual.yaml
```

### ۶.۲ Version Tracking
```yaml
# هر خروجی باید شامل متاداتا باشد:
metadata:
  timestamp: "2024-12-07T10:30:00Z"
  git_commit: "a1b2c3d"
  model_version: "thermal_v0.2.1_ac_v0.1.5_ctrl_v0.3.0"
  config_hash: "sha256:abc123..."
  data_source: "simulation"  # simulation | hil | real_ac
  epw_file_hash: "sha256:..."
```

---

## ۷. مسیرهای توسعه (Roadmap)

| فاز | ماژول | اولویت | وضعیت |
|-----|-------|--------|-------|
| 0 | ممیزی و مستندسازی | 🔴 بحرانی | ✅ انجام شده |
| 1 | EPW Parser + Weather Engine | 🔴 بحرانی | 🔄 در طراحی |
| 2 | Thermal Model Enhancement (Humidity, Infiltration) | 🔴 بحرانی | ⏳ در انتظار |
| 3 | Intelligent Controller (State Machine + Safety) | 🔴 بحرانی | ⏳ در انتظار |
| 4 | Hardware Abstraction Layer | 🔴 بحرانی | 📐 طراحی شده |
| 5 | ESP32 Firmware Scaffold | 🟠 بالا | ⏳ در انتظار |
| 6 | Local Dashboard (Streamlit) | 🟠 بالا | ⏳ در انتظار |
| 7 | HIL Test Framework | 🟠 بالا | ⏳ در انتظار |
| 8 | Real AC Test Protocol | 🟡 متوسط | ⏳ در انتظار |
| 9 | Advanced Control (MPC, Predictive) | 🟢 پایین | ⏳ در انتظار |

---

## ۸. نکات مهم مهندسی

1. **تفکیک کامل داده:** هر رکورد خروجی باید `data_source` داشته باشد
2. **قابلیت بازتولید:** هر آزمایش با config hash و git commit قابل بازتولید باشد
3. **ایمنی اول:** کنترلر باید در هر حالت خطا به `FAIL_SAFE` برود
4. **مقیاس‌پذیری:** معماری باید از ۱ اتاق تا چند ناحیه (multi-zone) گسترش یابد
5. **استقلال پلتفرم:** کد پایتون باید روی Windows/Linux/macOS اجرا شود
6. **عدم وابستگی به اینترنت:** تمام عملکردها آفلاین کار کنند