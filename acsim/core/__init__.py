"""هسته مشترک پروژه AC-ECO (Universal Core).

پذیرش ورودی‌های حسگر، محاسبه آسایش، تصمیم‌سازی درباره setpoint و زمان‌بندی،
مدیریت هوشمند فرمان‌ها، ثبت داده‌ها، مدیریت خطا و حالت ایمن،
و اندازه‌گیری و تحلیل مصرف انرژی.

تمام ماژول‌ها با برچسب ASSUMED در صورت عدم تأیید مشخص می‌شوند.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import cast


class ComfortStatus(str, Enum):
    COMFORT = "comfort"
    OVERHEAT = "overheat"
    UNDERCOOL = "undercool"


class AcMode(str, Enum):
    OFF = "off"
    COOL = "cool"
    HEAT = "heat"
    FAN = "fan"
    DRY = "dry"


class AcType(str, Enum):
    FIXED_SPEED = "fixed_speed"
    INVERTER = "inverter"


@dataclass
class RoomConfiguration:
    """تنظیمات فیزیکی اتاق — تمام مقادیر ASSUMED تا وقتی که با داده واقعی تایید نشوند."""

    length_m: float = 4.0
    width_m: float = 3.5
    height_m: float = 2.7
    wall_material: str = "brick"
    wall_thickness_cm: float = 20.0
    ceiling_material: str = "concrete"
    floor_material: str = "tile"
    window_count: int = 1
    window_area_m2: float = 2.0
    window_orientation: str = "south"
    window_glass_type: str = "single"
    shading_coefficient: float = 0.7
    infiltration_ach: float = 0.5
    occupants: int = 2
    equipment_gain_w: float = 150.0
    lighting_gain_w: float = 100.0
    doors_open: bool = False
    ventilation_on: bool = False


@dataclass
class OutdoorConditions:
    """شرایط محیطی بیرون."""

    dry_bulb_c: float = 35.0
    relative_humidity_pct: float = 40.0
    solar_ghi_wh_m2: float = 0.0
    wind_speed_ms: float = 1.0
    timestamp: str = ""


@dataclass
class IndoorConditions:
    """شرایط محیطی داخل."""

    dry_bulb_c: float = 29.0
    relative_humidity_pct: float = 50.0


@dataclass
class ComfortResult:
    """نتیجه محاسبه آسایش حرارتی."""

    status: ComfortStatus
    pmv: float  # Predicted Mean Vote (تخمینی)
    ppd: float  # Predicted Percentage Dissatisfied (تخمینی)
    comfort_degree_hours: float = 0.0


@dataclass
class AcCommand:
    """فرمان ارسالی به کولر."""

    mode: AcMode = AcMode.OFF
    temperature_c: float = 25.0
    fan_speed: str = "auto"
    swing: bool = False
    power: bool = False


@dataclass
class AcStatus:
    """وضعیت فعلی کولر (اگر قابل دریافت باشد)."""

    power_on: bool = False
    mode: AcMode = AcMode.OFF
    setpoint_c: float = 25.0
    indoor_temp_c: float | None = None
    error_code: str | None = None


@dataclass
class EnergySnapshot:
    """خلاصه‌لحظه‌ای مصرف انرژی."""

    timestamp: str
    indoor_temp_c: float
    outdoor_temp_c: float
    setpoint_c: float
    ac_power_w: float
    ac_mode: AcMode
    comfort_status: ComfortStatus
    cumulative_kwh: float = 0.0


@dataclass
class UniversalCoreState:
    """حالت هسته مشترک."""

    room_config: RoomConfiguration = field(default_factory=RoomConfiguration)
    indoor: IndoorConditions = field(default_factory=IndoorConditions)
    outdoor: OutdoorConditions = field(default_factory=OutdoorConditions)
    comfort: ComfortResult = field(
        default_factory=lambda: ComfortResult(
            status=ComfortStatus.COMFORT, pmv=0.0, ppd=0.0
        )
    )
    ac_command: AcCommand = field(default_factory=AcCommand)
    ac_status: AcStatus = field(default_factory=AcStatus)
    energy_history: list[EnergySnapshot] = field(default_factory=list)
    total_energy_kwh: float = 0.0
    last_error: str | None = None
    safe_mode: bool = False


class ComfortCalculator:
    """محاسبه شاخص آسایش حرارتی (PMV/PPD بر مبنای Fanger / ASHRAE 55).

    مسیر اصلی: pythermalcomfort (optional، در extra پژوهشی) با دمای تابشی
    میانگین برابر دمای هوای داخل (ASSUMED: mrt = tdb). اگر کتابخانه نصب
    نباشد، تخمین خطی ساده قبلی به‌عنوان fallback استفاده می‌شود.
    """

    @staticmethod
    def calculate(
        indoor_temp_c: float,
        indoor_rh_pct: float,
        outdoor_temp_c: float,
        metabolic_rate: float = 1.2,
        clothing_clo: float = 0.5,
        air_speed_ms: float = 0.1,
    ) -> ComfortResult:
        pmv_ppd = _pythermalcomfort_pmv_ppd(
            indoor_temp_c, indoor_rh_pct, metabolic_rate, clothing_clo, air_speed_ms
        )
        if pmv_ppd is not None:
            pmv, ppd = pmv_ppd
        else:
            temp_diff = indoor_temp_c - 24.0  # دما استراحت presumed ۲۴°C
            rh_factor = (indoor_rh_pct - 50.0) / 100.0
            pmv = temp_diff * 0.25 + rh_factor * 0.5
            pmv = max(-3.0, min(3.0, pmv))
            # تخمین PPD از PMV
            ppd = 100.0 - 95.0 * __import__("math").exp(
                -0.03353 * pmv**4 - 0.2179 * pmv**2
            )
        ppd = max(0.0, min(100.0, ppd))

        if pmv > 0.5:
            status = ComfortStatus.OVERHEAT
        elif pmv < -0.5:
            status = ComfortStatus.UNDERCOOL
        else:
            status = ComfortStatus.COMFORT

        return ComfortResult(
            status=status,
            pmv=round(pmv, 3),
            ppd=round(ppd, 3),
        )


def _pythermalcomfort_pmv_ppd(
    tdb_c: float,
    rh_pct: float,
    metabolic_rate: float,
    clothing_clo: float,
    air_speed_ms: float,
) -> tuple[float, float] | None:
    """PMV/PPD via pythermalcomfort if importable; None means use fallback."""
    try:
        from pythermalcomfort.models import pmv_ppd_ashrae
    except ImportError:
        return None
    result = pmv_ppd_ashrae(
        tdb_c, tdb_c, air_speed_ms, rh_pct, metabolic_rate, clothing_clo
    )
    if isinstance(result, dict):
        return float(result["pmv"]), float(result["ppd"])
    return float(cast("float", result.pmv)), float(cast("float", result.ppd))


class EnergyTracker:
    """ردیاب مصرف انرژی."""

    def __init__(self):
        self.total_kwh: float = 0.0
        self.history: list[EnergySnapshot] = []

    def add(
        self,
        timestamp: str,
        indoor_temp_c: float,
        outdoor_temp_c: float,
        setpoint_c: float,
        ac_power_w: float,
        ac_mode: AcMode,
        comfort_status: ComfortStatus,
        dt_hours: float,
    ) -> EnergySnapshot:
        energy_kwh = ac_power_w * dt_hours / 1000.0
        self.total_kwh += energy_kwh
        snapshot = EnergySnapshot(
            timestamp=timestamp,
            indoor_temp_c=indoor_temp_c,
            outdoor_temp_c=outdoor_temp_c,
            setpoint_c=setpoint_c,
            ac_power_w=ac_power_w,
            ac_mode=ac_mode,
            comfort_status=comfort_status,
            cumulative_kwh=self.total_kwh,
        )
        self.history.append(snapshot)
        return snapshot


class SafetyManager:
    """مدیریت خطا و حالت ایمن.

    هرگز به برد یا مدار قدرت کولر دست نمی‌زند.
    """

    def __init__(
        self, max_indoor_temp_c: float = 45.0, min_indoor_temp_c: float = 10.0
    ):
        self.max_indoor_temp_c = max_indoor_temp_c
        self.min_indoor_temp_c = min_indoor_temp_c
        self.fault_flags: list[str] = []
        self.safe_mode = False

    def check_safety(
        self,
        indoor_temp_c: float,
        ac_status: AcStatus,
        error_code: str | None = None,
    ) -> list[str]:
        self.fault_flags = []
        if error_code:
            self.fault_flags.append(f"AC_ERROR:{error_code}")
        if indoor_temp_c > self.max_indoor_temp_c:
            self.fault_flags.append("OVERTEMP_INDOOR")
        if indoor_temp_c < self.min_indoor_temp_c:
            self.fault_flags.append("UNDERCOOL_INDOOR")
        if ac_status.error_code:
            self.fault_flags.append(f"AC_FAULT:{ac_status.error_code}")
        self.safe_mode = len(self.fault_flags) > 0
        return self.fault_flags

    def enforce_safe_command(self, command: AcCommand) -> AcCommand:
        """اگر حالت ایمن فعال است، کولر را خاموش می‌کند."""
        if self.safe_mode:
            return AcCommand(power=False, mode=AcMode.OFF)
        return command


class UniversalCore:
    """هسته مشترک پروژه AC-ECO.

    مسئولیت‌ها:
    - دریافت داده‌های حسگر محیطی
    - محاسبه وضعیت آسایش حرارتی
    - تصمیم‌گیری درباره setpoint و زمان‌بندی
    - مدیریت هوشمند فرمان‌ها
    - ثبت داده‌ها
    - مدیریت خطا و حالت ایمن
    - اندازه‌گیری و تحلیل مصرف انرژی
    """

    def __init__(self, room_config: RoomConfiguration | None = None):
        self.state = UniversalCoreState(room_config=room_config or RoomConfiguration())
        self.comfort_calc = ComfortCalculator()
        self.energy_tracker = EnergyTracker()
        self.safety = SafetyManager()

    def update_environment(
        self,
        indoor_temp_c: float,
        indoor_rh_pct: float,
        outdoor_temp_c: float,
        outdoor_rh_pct: float,
        solar_ghi_wh_m2: float,
        timestamp: str,
    ) -> None:
        self.state.indoor = IndoorConditions(
            dry_bulb_c=indoor_temp_c,
            relative_humidity_pct=indoor_rh_pct,
        )
        self.state.outdoor = OutdoorConditions(
            dry_bulb_c=outdoor_temp_c,
            relative_humidity_pct=outdoor_rh_pct,
            solar_ghi_wh_m2=solar_ghi_wh_m2,
            timestamp=timestamp,
        )

    def compute_comfort(self) -> ComfortResult:
        self.state.comfort = self.comfort_calc.calculate(
            self.state.indoor.dry_bulb_c,
            self.state.indoor.relative_humidity_pct,
            self.state.outdoor.dry_bulb_c,
        )
        return self.state.comfort

    def update_safety(
        self, ac_status: AcStatus, error_code: str | None = None
    ) -> list[str]:
        return self.safety.check_safety(
            self.state.indoor.dry_bulb_c, ac_status, error_code
        )

    def record_energy(
        self,
        timestamp: str,
        ac_power_w: float,
        ac_mode: AcMode,
        dt_hours: float,
    ) -> EnergySnapshot:
        return self.energy_tracker.add(
            timestamp=timestamp,
            indoor_temp_c=self.state.indoor.dry_bulb_c,
            outdoor_temp_c=self.state.outdoor.dry_bulb_c,
            setpoint_c=self.state.ac_command.temperature_c,
            ac_power_w=ac_power_w,
            ac_mode=ac_mode,
            comfort_status=self.state.comfort.status,
            dt_hours=dt_hours,
        )

    def get_summary(self) -> dict:
        return {
            "total_energy_kwh": round(self.energy_tracker.total_kwh, 4),
            "comfort_status": self.state.comfort.status.value,
            "pmv": self.state.comfort.pmv,
            "ppd": self.state.comfort.ppd,
            "indoor_temp_c": self.state.indoor.dry_bulb_c,
            "outdoor_temp_c": self.state.outdoor.dry_bulb_c,
            "setpoint_c": self.state.ac_command.temperature_c,
            "ac_power_w": 0.0,
            "safe_mode": self.safety.safe_mode,
            "fault_flags": self.safety.fault_flags,
            "snapshots_count": len(self.energy_tracker.history),
        }
