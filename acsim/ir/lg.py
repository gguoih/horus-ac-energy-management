"""آداپتور پروتکل IR ال‌جی (LG) — بر اساس IRremoteESP8266 ir_LG (LGPL-2.1).

فریم ۲۸ بیتی LG A/C، انتقال بیت‌به‌بیت از کم‌ارزش‌ترین بیت (LSB first).
لایه داده به‌صورت int بیست‌وهشت‌بیتی little-endian در ۴ بایت نگهداری می‌شود:

  bits 0-3   Sum      چک‌سام: جمع نیم‌بایت‌های بیت‌های ۴ تا ۱۹، پیمانه ۱۶
  bits 4-7   Fan      سرعت فن
  bits 8-11  Temp     دمای تنظیم منهای ۱۵ (kLgAcTempAdjust)
  bits 12-14 Mode     ۰=Cool، ۱=Dry، ۲=Fan، ۳=Auto، ۴=Heat
  bits 15-17 (خالی)
  bits 18-19 Power    ۰=روشن، ۳=خاموش
  bits 20-27 Sign     امضا = 0x88

رفتار مطابق کتابخانه مرجع: در حالت خاموش، فرمان ویژه Off با مقدار
0x88C0051 ارسال می‌شود، نه فریم وضعیت عادی. تنظیم Swing در این پروتکل
فریم‌های ویژه جدا دارد و بخشی از فریم وضعیت عادی نیست؛ در این آداپتور
فقط فریم وضعیت اصلی سریال می‌شود (serialize-only؛ ارسال واقعی نیازمند ESP32).
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed

LG_MODES = {
    AcMode.OFF: 3,
    AcMode.COOL: 0,
    AcMode.DRY: 1,
    AcMode.FAN: 2,
    AcMode.HEAT: 4,
}
LG_MODE_NAMES = {value: key for key, value in LG_MODES.items()}
LG_FANS = {"auto": 5, "low": 1, "medium": 2, "high": 4, "lowest": 0, "max": 4}
LG_FAN_NAMES = {0: "lowest", 1: "low", 2: "medium", 4: "high", 5: "auto"}
LG_MIN_TEMP_C = 16
LG_MAX_TEMP_C = 30
LG_TEMP_ADJUST = 15
LG_SIGNATURE = 0x88
LG_POWER_ON = 0
LG_POWER_OFF = 3
LG_OFF_COMMAND = 0x88C0051
LG_STATE_BITS = 28
LG_STATE_BYTES = 4


def lg_calc_checksum(raw: int) -> int:
    """چک‌سام LG: جمع نیم‌بایت‌های بیت‌های ۴ تا ۱۹ (معادل sumNibbles در کتابخانه)."""
    total = ((raw >> 4) & 0x0F) + ((raw >> 8) & 0x0F)
    total += ((raw >> 12) & 0x0F) + ((raw >> 16) & 0x0F)
    return total & 0x0F


def lg_valid_checksum(raw: int) -> bool:
    return (raw & 0x0F) == lg_calc_checksum(raw)


def lg_raw_to_bytes(raw: int) -> bytes:
    return (raw & 0xFFFFFFF).to_bytes(LG_STATE_BYTES, "little")


def lg_bytes_to_raw(data: bytes) -> int:
    if len(data) != LG_STATE_BYTES:
        raise ValueError(f"LG frame must be {LG_STATE_BYTES} bytes")
    return int.from_bytes(data, "little") & 0xFFFFFFF


class LgAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۲۸ بیتی LG."""

    protocol_name = "LG"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        is_auto = command.mode == AcMode.OFF and command.power
        power_on = bool(command.power and (command.mode != AcMode.OFF or is_auto))
        if not power_on:
            return IRFrame(
                protocol=self.protocol_name,
                data=lg_raw_to_bytes(LG_OFF_COMMAND),
                bits=LG_STATE_BITS,
                carrier_khz=self.carrier_khz,
            )
        mode_value = LG_MODES.get(command.mode, LG_MODES[AcMode.OFF])
        fan_value = map_fan_speed(command.fan_speed, LG_FANS)
        requested_temp = round(command.temperature_c)
        safe_temp = max(LG_MIN_TEMP_C, min(LG_MAX_TEMP_C, requested_temp))
        raw = (
            (LG_SIGNATURE << 20)
            | (LG_POWER_ON << 18)
            | ((mode_value & 0x07) << 12)
            | (((safe_temp - LG_TEMP_ADJUST) & 0x0F) << 8)
            | ((fan_value & 0x0F) << 4)
        )
        raw |= lg_calc_checksum(raw)
        return IRFrame(
            protocol=self.protocol_name,
            data=lg_raw_to_bytes(raw),
            bits=LG_STATE_BITS,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        raw = lg_bytes_to_raw(data)
        parsed: dict[str, object] = {
            "valid_checksum": lg_valid_checksum(raw),
            "valid_signature": ((raw >> 20) & 0xFF) == LG_SIGNATURE,
            "is_off_command": raw == LG_OFF_COMMAND,
        }
        if parsed["is_off_command"]:
            parsed.update(
                {
                    "power": False,
                    "mode": AcMode.OFF,
                    "fan_speed": "auto",
                    "temperature_c": None,
                }
            )
            return parsed
        parsed.update(
            {
                "power": ((raw >> 18) & 0x03) == LG_POWER_ON,
                "mode": LG_MODE_NAMES.get((raw >> 12) & 0x07, AcMode.OFF),
                "fan_speed": LG_FAN_NAMES.get((raw >> 4) & 0x0F, "auto"),
                "temperature_c": LG_TEMP_ADJUST + ((raw >> 8) & 0x0F),
            }
        )
        return parsed
