"""آداپتور پروتکل IR کریر ۶۴ بیتی (CARRIER_AC) — بر اساس IRremoteESP8266 ir_Carrier.

فریم ۶۴ بیتی (uint64، ارسال از بیت پرارزش):
  bits 16-19: Sum (چک‌سام جمع نیم‌بایت‌های بالای بیت ۲۰، پیمانه ۱۶)
  bits 20-21: Mode (Heat=1, Cool=2, Fan=3)
  bits 22-23: Fan (Auto=0, Low=1, Medium=2, High=3)
  bits 24-27: Temp (temp-16، بازه ۱۶ تا ۳۰ درجه)
  bit 29: SwingV
  bit 36: Power
  bit 37: OffTimerEnable
  bit 38: OnTimerEnable
  bit 39: Sleep
  bits 52-55: OnTimer (ساعت)
  bits 60-63: OffTimer (ساعت)

حالت پایه (stateReset) در کتابخانه: 0x109000002C2A5584
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed

CARRIER_RESET_RAW = 0x109000002C2A5584
CARRIER_MODES = {
    AcMode.HEAT: 1,
    AcMode.COOL: 2,
    AcMode.FAN: 3,
}
CARRIER_MODE_NAMES = {value: key for key, value in CARRIER_MODES.items()}
CARRIER_FANS = {"auto": 0, "low": 1, "medium": 2, "high": 3}
CARRIER_FAN_NAMES = {0: "auto", 1: "low", 2: "medium", 3: "high"}
CARRIER_MIN_TEMP_C = 16
CARRIER_MAX_TEMP_C = 30
CARRIER_DEFAULT_MODE = CARRIER_MODES[AcMode.COOL]


def carrier_calc_checksum(raw: int) -> int:
    data = raw >> 20
    total = 0
    while data:
        total += data & 0xF
        data >>= 4
    return total & 0xF


def carrier_valid_checksum(raw: int) -> bool:
    stored = (raw >> 16) & 0xF
    return stored == carrier_calc_checksum(raw)


class CarrierAc64Adapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۶۴ بیتی CARRIER_AC."""

    protocol_name = "CARRIER_AC"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        raw = CARRIER_RESET_RAW
        power_on = bool(command.power and command.mode != AcMode.OFF)
        mode_value = CARRIER_MODES.get(command.mode, CARRIER_DEFAULT_MODE)
        fan_value = map_fan_speed(command.fan_speed, CARRIER_FANS)
        temp_value = round(command.temperature_c)
        safe_temp = max(CARRIER_MIN_TEMP_C, min(CARRIER_MAX_TEMP_C, temp_value))

        raw &= ~(1 << 36)
        if power_on:
            raw |= 1 << 36
        raw &= ~(0x3 << 20)
        raw |= (mode_value & 0x3) << 20
        raw &= ~(0x3 << 22)
        raw |= (fan_value & 0x3) << 22
        raw &= ~(0xF << 24)
        raw |= (safe_temp - CARRIER_MIN_TEMP_C) << 24
        raw &= ~(1 << 29)
        if command.swing:
            raw |= 1 << 29

        checksum = carrier_calc_checksum(raw)
        raw &= ~(0xF << 16)
        raw |= checksum << 16
        return IRFrame(
            protocol=self.protocol_name,
            data=raw.to_bytes(8, "big"),
            bits=64,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != 8:
            raise ValueError("CARRIER_AC frame must be 8 bytes")
        raw = int.from_bytes(data, "big")
        mode = CARRIER_MODE_NAMES.get((raw >> 20) & 0x3, AcMode.COOL)
        return {
            "valid_checksum": carrier_valid_checksum(raw),
            "power": bool(raw & (1 << 36)),
            "mode": mode,
            "fan_speed": CARRIER_FAN_NAMES.get((raw >> 22) & 0x3, "auto"),
            "swing": bool(raw & (1 << 29)),
            "temperature_c": CARRIER_MIN_TEMP_C + ((raw >> 24) & 0xF),
            "raw": raw,
        }
