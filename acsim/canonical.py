"""مدل داده کانونیکال پروژه — Canonical data model.

یک ساختار داده واحد و اعتبارسنجی‌شده برای Device، Room، SensorMeasurement،
SimulationScenario و ControlCommand که توسط UI، موتور شبیه‌سازی، بهینه‌ساز و
توابع خروجی استفاده می‌شود.

سطح مدرک (EvidenceLevel) برای هر داده مشخص می‌کند که داده از کجا آمده است:
REAL_MEASURED (اندازه‌گیری واقعی)، REFERENCE_DATA (داده مرجع سازنده)،
USER_PROVIDED (ورودی کاربر)، SIMULATED (خروجی شبیه‌سازی)، SYNTHETIC (ساخته‌شده)،
ESTIMATED (تخمین)، INFERRED (استنتاج‌شده).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import TypeGuard

from .core import AcCommand, AcStatus, AcType, RoomConfiguration


class EvidenceLevel(str, Enum):
    REAL_MEASURED = "REAL_MEASURED"
    REFERENCE_DATA = "REFERENCE_DATA"
    USER_PROVIDED = "USER_PROVIDED"
    SIMULATED = "SIMULATED"
    SYNTHETIC = "SYNTHETIC"
    ESTIMATED = "ESTIMATED"
    INFERRED = "INFERRED"


class DataConfidence(str, Enum):
    CONFIRMED = "CONFIRMED"
    PROTOCOL_VERIFIED = "PROTOCOL_VERIFIED"
    ASSUMED = "ASSUMED"
    UNKNOWN = "UNKNOWN"
    REJECTED = "REJECTED"


class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    PENDING = "PENDING"


BTU_PER_WATT = 3.41214


def _is_number(value: object) -> TypeGuard[float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


@dataclass
class DeviceRecord:
    """رکورد کانونیکال یک کولر گازی با شناسه دقیق مدل و منشأ داده."""

    manufacturer: str
    exact_model: str
    ac_type: AcType = AcType.FIXED_SPEED
    rated_cooling_capacity_w: float | None = None
    rated_input_power_w: float | None = None
    capacity_btu_h: float | None = None
    rated_voltage_v: float = 220.0
    rated_frequency_hz: float = 50.0
    min_outdoor_temp_c: float | None = None
    max_outdoor_temp_c: float | None = None
    eer_btu_per_wh: float | None = None
    energy_class: str | None = None
    refrigerant: str | None = None
    protocol: str | None = None
    pcb_id: str | None = None
    compressor_type: str | None = None
    evidence_level: EvidenceLevel = EvidenceLevel.USER_PROVIDED
    confidence: DataConfidence = DataConfidence.ASSUMED
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_url: str | None = None
    source_identity: str | None = None
    access_date: str | None = None
    origin: str = "user_entry"
    created_at: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.ac_type, str):
            self.ac_type = AcType(self.ac_type)
        if isinstance(self.evidence_level, str):
            self.evidence_level = EvidenceLevel(self.evidence_level)
        if isinstance(self.confidence, str):
            self.confidence = DataConfidence(self.confidence)
        if isinstance(self.verification_status, str):
            self.verification_status = VerificationStatus(self.verification_status)
        self._validate()

    def _validate(self) -> None:
        if not self.manufacturer or not str(self.manufacturer).strip():
            raise ValueError("manufacturer must be a non-empty string")
        if not self.exact_model or not str(self.exact_model).strip():
            raise ValueError("exact_model must be a non-empty string")
        if self.rated_cooling_capacity_w is not None and (
            not _is_number(self.rated_cooling_capacity_w)
            or self.rated_cooling_capacity_w <= 0
        ):
            raise ValueError("rated_cooling_capacity_w must be positive")
        if self.rated_input_power_w is not None and (
            not _is_number(self.rated_input_power_w) or self.rated_input_power_w <= 0
        ):
            raise ValueError("rated_input_power_w must be positive")
        if (
            self.rated_cooling_capacity_w is not None
            and self.rated_input_power_w is not None
            and self.rated_input_power_w >= self.rated_cooling_capacity_w
        ):
            raise ValueError(
                "rated_input_power_w must be below rated_cooling_capacity_w (COP must exceed 1)"
            )
        if self.capacity_btu_h is not None and (
            not _is_number(self.capacity_btu_h) or self.capacity_btu_h <= 0
        ):
            raise ValueError("capacity_btu_h must be positive")
        if not (90.0 <= self.rated_voltage_v <= 260.0):
            raise ValueError("rated_voltage_v must be within 90-260 V")
        if not (45.0 <= self.rated_frequency_hz <= 65.0):
            raise ValueError("rated_frequency_hz must be within 45-65 Hz")
        if (
            self.min_outdoor_temp_c is not None
            and self.max_outdoor_temp_c is not None
            and self.min_outdoor_temp_c > self.max_outdoor_temp_c
        ):
            raise ValueError("min_outdoor_temp_c must not exceed max_outdoor_temp_c")
        if self.eer_btu_per_wh is not None and self.eer_btu_per_wh <= 0:
            raise ValueError("eer_btu_per_wh must be positive")

    @property
    def dedup_key(self) -> tuple[str, str]:
        return (
            str(self.manufacturer).strip().lower(),
            str(self.exact_model).strip().lower(),
        )

    @property
    def cop(self) -> float | None:
        if self.rated_cooling_capacity_w and self.rated_input_power_w:
            return self.rated_cooling_capacity_w / self.rated_input_power_w
        return None

    def derived_capacity_btu_h(self) -> float | None:
        if self.capacity_btu_h is not None:
            return self.capacity_btu_h
        if self.rated_cooling_capacity_w is not None:
            return self.rated_cooling_capacity_w * BTU_PER_WATT
        return None

    def derived_capacity_w(self) -> float | None:
        if self.rated_cooling_capacity_w is not None:
            return self.rated_cooling_capacity_w
        if self.capacity_btu_h is not None:
            return self.capacity_btu_h / BTU_PER_WATT
        return None

    def to_dict(self) -> dict:
        return {
            "manufacturer": self.manufacturer,
            "model": self.exact_model,
            "exact_model": self.exact_model,
            "ac_type": self.ac_type.value,
            "rated_cooling_capacity_w": self.rated_cooling_capacity_w,
            "rated_input_power_w": self.rated_input_power_w,
            "capacity_btu": self.capacity_btu_h,
            "voltage_v": self.rated_voltage_v,
            "frequency_hz": self.rated_frequency_hz,
            "min_outdoor_temp_c": self.min_outdoor_temp_c,
            "max_outdoor_temp_c": self.max_outdoor_temp_c,
            "eer_btu_per_wh": self.eer_btu_per_wh,
            "energy_class": self.energy_class,
            "refrigerant": self.refrigerant,
            "protocol": self.protocol,
            "pcb_id": self.pcb_id,
            "compressor_type": self.compressor_type,
            "evidence_level": self.evidence_level.value,
            "confidence": self.confidence.value,
            "verification_status": self.verification_status.value,
            "source_url": self.source_url,
            "source_identity": self.source_identity,
            "access_date": self.access_date,
            "origin": self.origin,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DeviceRecord":
        if not isinstance(data, dict):
            raise TypeError("device record must be a mapping")
        model = data.get("exact_model") or data.get("model") or ""
        capacity_btu = data.get("capacity_btu_h", data.get("capacity_btu"))
        return cls(
            manufacturer=str(data.get("manufacturer", "")),
            exact_model=str(model),
            ac_type=AcType(data.get("ac_type", "fixed_speed")),
            rated_cooling_capacity_w=data.get("rated_cooling_capacity_w"),
            rated_input_power_w=data.get("rated_input_power_w"),
            capacity_btu_h=capacity_btu,
            rated_voltage_v=float(
                data.get("voltage_v", data.get("rated_voltage_v", 220.0)) or 220.0
            ),
            rated_frequency_hz=float(
                data.get("frequency_hz", data.get("rated_frequency_hz", 50.0)) or 50.0
            ),
            min_outdoor_temp_c=data.get("min_outdoor_temp_c"),
            max_outdoor_temp_c=data.get("max_outdoor_temp_c"),
            eer_btu_per_wh=data.get("eer_btu_per_wh"),
            energy_class=data.get("energy_class"),
            refrigerant=data.get("refrigerant"),
            protocol=data.get("protocol"),
            pcb_id=data.get("pcb_id"),
            compressor_type=data.get("compressor_type"),
            evidence_level=EvidenceLevel(data.get("evidence_level", "USER_PROVIDED")),
            confidence=DataConfidence(data.get("confidence", "ASSUMED")),
            verification_status=VerificationStatus(
                data.get("verification_status", "UNVERIFIED")
            ),
            source_url=data.get("source_url") or data.get("evidence_source"),
            source_identity=data.get("source_identity"),
            access_date=data.get("access_date"),
            origin=str(data.get("origin", "user_entry")),
            created_at=str(data.get("created_at", "")),
        )


def validate_device_dict(data: dict) -> list[str]:
    """اعتبارسنجی دیکشنری دستگاه و برگرداندن خطاهای فارسی برای نمایش در UI."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["اطلاعات دستگاه معتبر نیست."]

    manufacturer = str(data.get("manufacturer", "")).strip()
    model = str(data.get("exact_model") or data.get("model") or "").strip()
    if not manufacturer:
        errors.append("برند (سازنده) الزامی است.")
    if not model:
        errors.append("شناسه دقیق مدل الزامی است.")

    ac_type = data.get("ac_type", "fixed_speed")
    if ac_type not in ("fixed_speed", "inverter"):
        errors.append("نوع کولر باید دورثابت یا اینورتر باشد.")

    cooling_w = data.get("rated_cooling_capacity_w")
    input_w = data.get("rated_input_power_w")
    capacity_btu = data.get("capacity_btu_h", data.get("capacity_btu"))
    if cooling_w is not None and (not _is_number(cooling_w) or cooling_w <= 0):
        errors.append("ظرفیت سرمایش باید عددی مثبت باشد.")
    if input_w is not None and (not _is_number(input_w) or input_w <= 0):
        errors.append("قدرت ورودی باید عددی مثبت باشد.")
    if capacity_btu is not None and (not _is_number(capacity_btu) or capacity_btu <= 0):
        errors.append("ظرفیت BTU باید عددی مثبت باشد.")
    if (
        _is_number(cooling_w)
        and _is_number(input_w)
        and cooling_w > 0
        and input_w >= cooling_w
    ):
        errors.append(
            "قدرت ورودی باید کمتر از ظرفیت سرمایش باشد (COP باید بزرگ‌تر از ۱ باشد)."
        )

    voltage = data.get("voltage_v", data.get("rated_voltage_v", 220.0))
    if not _is_number(voltage) or not (90.0 <= float(voltage) <= 260.0):
        errors.append("ولتاژ نامی باید بین ۹۰ تا ۲۶۰ ولت باشد.")
    frequency = data.get("frequency_hz", data.get("rated_frequency_hz", 50.0))
    if not _is_number(frequency) or not (45.0 <= float(frequency) <= 65.0):
        errors.append("فرکانس نامی باید بین ۴۵ تا ۶۵ هرتز باشد.")

    min_out = data.get("min_outdoor_temp_c")
    max_out = data.get("max_outdoor_temp_c")
    if _is_number(min_out) and _is_number(max_out) and min_out > max_out:
        errors.append("حداقل دمای خارجی نمی‌تواند بزرگ‌تر از حداکثر آن باشد.")

    try:
        DeviceRecord.from_dict(data)
    except (ValueError, TypeError) as exc:
        message = str(exc)
        if message not in errors:
            errors.append(f"مشخصات دستگاه نامعتبر است: {message}")

    return errors


def find_duplicate_devices(data_list: list[dict]) -> list[tuple[str, str]]:
    """یافتن کلیدهای تکراری (سازنده، مدل) در فهرست دستگاه‌ها."""
    seen: set[tuple[str, str]] = set()
    duplicates: list[tuple[str, str]] = []
    for data in data_list:
        try:
            record = DeviceRecord.from_dict(data)
        except (ValueError, TypeError):
            continue
        key = record.dedup_key
        if key in seen:
            duplicates.append(key)
        else:
            seen.add(key)
    return duplicates


@dataclass
class SensorMeasurement:
    """اندازه‌گیری حسگر در یک لحظه مشخص."""

    timestamp: str
    indoor_temp_c: float | None = None
    indoor_rh_pct: float | None = None
    outdoor_temp_c: float | None = None
    outdoor_rh_pct: float | None = None
    active_power_w: float | None = None
    interval_energy_wh: float | None = None
    cumulative_energy_kwh: float | None = None
    evidence_level: EvidenceLevel = EvidenceLevel.REAL_MEASURED
    device_id: str | None = None
    ac_on: bool | None = None
    connection_status: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.evidence_level, str):
            self.evidence_level = EvidenceLevel(self.evidence_level)
        self._validate()

    def _validate(self) -> None:
        if not self.timestamp or not str(self.timestamp).strip():
            raise ValueError("timestamp must be a non-empty ISO string")
        for name, value in (
            ("indoor_temp_c", self.indoor_temp_c),
            ("outdoor_temp_c", self.outdoor_temp_c),
        ):
            if value is not None and not (-60.0 <= value <= 80.0):
                raise ValueError(f"{name} must be within -60 to 80 degC")
        for name, value in (
            ("indoor_rh_pct", self.indoor_rh_pct),
            ("outdoor_rh_pct", self.outdoor_rh_pct),
        ):
            if value is not None and not (0.0 <= value <= 100.0):
                raise ValueError(f"{name} must be within 0-100 percent")
        for name, value in (
            ("active_power_w", self.active_power_w),
            ("interval_energy_wh", self.interval_energy_wh),
            ("cumulative_energy_kwh", self.cumulative_energy_kwh),
        ):
            if value is not None and value < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.device_id is not None and (
            not isinstance(self.device_id, str) or not self.device_id.strip()
        ):
            raise ValueError("device_id must be a non-empty string")
        if self.connection_status is not None and (
            not isinstance(self.connection_status, str)
            or not self.connection_status.strip()
        ):
            raise ValueError("connection_status must be a non-empty string")
        if self.ac_on is not None and not isinstance(self.ac_on, bool):
            raise ValueError("ac_on must be a bool")


@dataclass
class SimulationScenario:
    """سناریوی قابل بازتولید شبیه‌سازی: پیکربندی کامل ذخیره‌شده همراه فراداده."""

    name: str
    config: dict = field(default_factory=dict)
    device_key: tuple[str, str] | None = None
    description: str = ""
    evidence_level: EvidenceLevel = EvidenceLevel.SIMULATED
    created_at: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.evidence_level, str):
            self.evidence_level = EvidenceLevel(self.evidence_level)
        if self.device_key is not None:
            self.device_key = (str(self.device_key[0]), str(self.device_key[1]))

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "device_key": list(self.device_key) if self.device_key else None,
            "evidence_level": self.evidence_level.value,
            "created_at": self.created_at,
            "config": self.config,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SimulationScenario":
        device_key = data.get("device_key")
        return cls(
            name=str(data.get("name", "")),
            config=dict(data.get("config", {})),
            device_key=tuple(device_key) if device_key else None,
            description=str(data.get("description", "")),
            evidence_level=EvidenceLevel(data.get("evidence_level", "SIMULATED")),
            created_at=str(data.get("created_at", "")),
        )


@dataclass
class ControlCommandRecord:
    """ثبت فرمان کنترلی با تفکیک حالت خواسته‌شده، ارسال‌شده، فرض‌شده و اندازه‌گیری‌شده.

    ارسال فرمان IR به‌تنهایی تأییدی بر اجرای فیزیکی توسط کولر نیست؛
    `measured_state` فقط وقتی پر می‌شود که اندازه‌گیری مستقلی وجود داشته باشد.
    """

    timestamp: str
    protocol: str | None = None
    requested: AcCommand | None = None
    transmitted_hex: str | None = None
    assumed_state: AcStatus | None = None
    measured_state: AcStatus | None = None
    transmission_ok: bool = False
    error: str | None = None
    evidence_level: EvidenceLevel = EvidenceLevel.ESTIMATED

    def __post_init__(self) -> None:
        if isinstance(self.evidence_level, str):
            self.evidence_level = EvidenceLevel(self.evidence_level)

    @property
    def physically_confirmed(self) -> bool:
        return self.measured_state is not None


def room_from_config(room_cfg: dict) -> RoomConfiguration:
    """ساخت RoomConfiguration کانونیکال از بخش room در config شبیه‌سازی."""
    return RoomConfiguration(
        length_m=float(room_cfg.get("length_m", 4.0)),
        width_m=float(room_cfg.get("width_m", 3.5)),
        height_m=float(room_cfg.get("height_m", 2.7)),
        wall_material=str(room_cfg.get("wall_material", "brick")),
        wall_thickness_cm=float(room_cfg.get("wall_thickness_cm", 20.0)),
        ceiling_material=str(room_cfg.get("ceiling_material", "concrete")),
        floor_material=str(room_cfg.get("floor_material", "tile")),
        window_count=int(room_cfg.get("window_count", 1)),
        window_area_m2=float(room_cfg.get("window_area_m2", 2.0)),
        window_orientation=str(room_cfg.get("window_orientation", "south")),
        window_glass_type=str(room_cfg.get("window_glass_type", "single")),
        shading_coefficient=float(room_cfg.get("shading_coefficient", 0.7)),
        infiltration_ach=float(room_cfg.get("infiltration_ach", 0.5)),
        occupants=int(room_cfg.get("occupants", 2)),
        equipment_gain_w=float(room_cfg.get("equipment_gain_w", 150.0)),
        lighting_gain_w=float(room_cfg.get("lighting_gain_w", 100.0)),
        doors_open=bool(room_cfg.get("doors_open", False)),
        ventilation_on=bool(room_cfg.get("ventilation_on", False)),
    )
