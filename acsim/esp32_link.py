"""پل ارتباطی میزبان با نود ESP32 (قرارداد docs/ESP32_PROTOCOL.md).

این ماژول فقط JSONهای خطی سریال را به رکوردهای کانونیکال تبدیل می‌کند
و بالعکس؛ هیچ ارتباط سخت‌افزاری در این محیط برقرار نمی‌شود. زمان
ثبت‌شده، زمان دریافت در میزبان است (نود ساعت همگام فرض نمی‌شود).
سطح شواهد پیش‌فرض REAL_MEASURED است و برای داده‌های آزمایشی باید
صریحاً SYNTHETIC داده شود.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import UTC, datetime

from .canonical import EvidenceLevel, SensorMeasurement
from .core import AcCommand
from .ir import IRFrame, serialize_command

TELEMETRY_KEYS = ("temp_c", "rh_pct", "power_w", "compressor_on", "safe_mode")


def _optional_float(value: object, field_name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"مقدار «{field_name}» باید عدد یا null باشد.")
    return float(value)


def _optional_str(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise TypeError(f"مقدار «{field_name}» باید رشتهٔ غیرخالی یا null باشد.")
    return value


def _optional_bool(value: object, field_name: str) -> bool | None:
    if value is None:
        return None
    if not isinstance(value, bool):
        raise TypeError(f"مقدار «{field_name}» باید bool یا null باشد.")
    return value


def parse_telemetry_line(
    line: str,
    timestamp: str | None = None,
    evidence_level: EvidenceLevel = EvidenceLevel.REAL_MEASURED,
) -> SensorMeasurement | None:
    """پارس یک خط JSON نود؛ خطوط ack/error/خالی None برمی‌گردانند."""
    text = line.strip()
    if not text:
        return None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"خط JSON نامعتبر است: {exc}") from exc
    if not isinstance(payload, dict):
        raise TypeError("پیام نود باید یک شیء JSON باشد.")
    if "ok" in payload or "error" in payload:
        return None
    if not any(key in payload for key in TELEMETRY_KEYS):
        raise ValueError(
            "پیام نود نه ack/error است و نه تله‌متری "
            f"(کلیدهای مورد انتظار: {', '.join(TELEMETRY_KEYS)})."
        )
    # Firmware telemetry uses compressor_on/safe_mode (ac_node.ino
    # sendTelemetry); ac_on/status are the power-meter node variants.
    ac_on = _optional_bool(payload.get("ac_on", payload.get("compressor_on")), "ac_on")
    status_raw: object = payload.get("status")
    if status_raw is None and "safe_mode" in payload:
        safe_mode = _optional_bool(payload.get("safe_mode"), "safe_mode")
        status_raw = "safe_mode" if safe_mode else "ok" if safe_mode is False else None
    return SensorMeasurement(
        timestamp=timestamp or datetime.now(UTC).isoformat(),
        indoor_temp_c=_optional_float(payload.get("temp_c"), "temp_c"),
        indoor_rh_pct=_optional_float(payload.get("rh_pct"), "rh_pct"),
        active_power_w=_optional_float(payload.get("power_w"), "power_w"),
        interval_energy_wh=_optional_float(payload.get("energy_wh"), "energy_wh"),
        cumulative_energy_kwh=_optional_float(payload.get("energy_kwh"), "energy_kwh"),
        evidence_level=evidence_level,
        device_id=_optional_str(payload.get("device_id"), "device_id"),
        ac_on=ac_on,
        connection_status=_optional_str(status_raw, "status"),
    )


def parse_telemetry_stream(
    lines: Iterable[str],
    evidence_level: EvidenceLevel = EvidenceLevel.REAL_MEASURED,
) -> tuple[list[SensorMeasurement], list[str]]:
    """پارس جریانی خطوط؛ خطاهای هر خط جداگانه گزارش می‌شوند."""
    measurements: list[SensorMeasurement] = []
    errors: list[str] = []
    for number, line in enumerate(lines, start=1):
        try:
            measurement = parse_telemetry_line(line, evidence_level=evidence_level)
        except (TypeError, ValueError) as exc:
            errors.append(f"خط {number}: {exc}")
            continue
        if measurement is not None:
            measurements.append(measurement)
    return measurements, errors


def build_ir_command_payload(
    frame: IRFrame,
    *,
    power: bool,
    mode: str,
    setpoint_c: int,
    fan: str,
) -> dict:
    """ساخت JSON فرمان ارسال IR برای نود (raw_hex از سریالایزر می‌آید)."""
    if not 16 <= int(setpoint_c) <= 30:
        raise ValueError("setpoint_c باید بین ۱۶ و ۳۰ باشد.")
    return {
        "cmd": "send_ir",
        "protocol": frame.protocol,
        "power": bool(power),
        "mode": str(mode).upper(),
        "setpoint_c": int(setpoint_c),
        "fan": str(fan).upper(),
        "carrier_khz": frame.carrier_khz,
        "raw_hex": frame.hex,
    }


def serialize_link_command(protocol_name: str, command: AcCommand) -> dict:
    """سریال‌سازی فرمان AcCommand به پروتکل IR و سپس JSON نود."""
    frame = serialize_command(protocol_name, command)
    mode_value = getattr(command.mode, "value", command.mode)
    return build_ir_command_payload(
        frame,
        power=bool(command.power),
        mode=str(mode_value),
        setpoint_c=round(command.temperature_c),
        fan=str(command.fan_speed),
    )
