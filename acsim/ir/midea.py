"""آداپتور پروتکل IR مدیا (MIDEA) — بر اساس IRremoteESP8266 ir_Midea.

فریم ۴۸ بیتی (uint64، ارسال MSB اول؛ هر بایت همراه مکمل معکوس آن فرستاده می‌شود):
  Byte0 (bits 0-7): Sum — چک‌سام با بیت‌های معکوس‌شده
  Byte1: SensorTemp(7) | disableSensor <<7 (غیرفعال = 0xFF)
  Byte2: 1 | OffTimer(6) <<1 | BeepDisable <<7 (غیرفعال تایمر = 0xFF)
  Byte3: Temp(5) | useFahrenheit <<5 (Celsius: temp-17، بازه ۱۷ تا ۳۰)
  Byte4: Mode(3) | Fan(2) <<3 | Sleep <<6 | Power <<7
  Byte5: Type(3) | Header(5) <<3 — فرمان عادی: Type=1, Header=0b10100 → 0xA1

حالت‌ها: Cool=0, Dry=1, Auto=2, Heat=3, Fan=4
فن: Auto=0, Low=1, Medium=2, High=3

حالت پایه کتابخانه: 0xA1826FFFFF62 (روشن، Auto، فن Auto، ۲۵C)
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed, reverse_bits

MIDEA_RESET_RAW = 0xA1826FFFFF62
MIDEA_MODES = {
    AcMode.COOL: 0,
    AcMode.DRY: 1,
    AcMode.OFF: 2,
    AcMode.HEAT: 3,
    AcMode.FAN: 4,
}
MIDEA_MODE_NAMES = {value: key for key, value in MIDEA_MODES.items()}
MIDEA_FANS = {"auto": 0, "low": 1, "medium": 2, "high": 3}
MIDEA_FAN_NAMES = {0: "auto", 1: "low", 2: "medium", 3: "high"}
MIDEA_MIN_TEMP_C = 17
MIDEA_MAX_TEMP_C = 30
MIDEA_TYPE_COMMAND = 0b001
MIDEA_HEADER = 0b10100


def midea_calc_checksum(state: int) -> int:
    total = 0
    temp_state = state
    for _ in range(5):
        temp_state >>= 8
        total += reverse_bits(temp_state & 0xFF, 8)
    total = 256 - (total & 0xFF)
    return reverse_bits(total & 0xFF, 8)


def midea_valid_checksum(state: int) -> bool:
    return (state & 0xFF) == midea_calc_checksum(state)


class MideaAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۴۸ بیتی MIDEA."""

    protocol_name = "MIDEA"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        raw = MIDEA_RESET_RAW
        power_on = bool(command.power and command.mode != AcMode.OFF)
        mode_value = MIDEA_MODES.get(command.mode, MIDEA_MODES[AcMode.OFF])
        fan_value = map_fan_speed(command.fan_speed, MIDEA_FANS)
        temp_value = round(command.temperature_c)
        safe_temp = max(MIDEA_MIN_TEMP_C, min(MIDEA_MAX_TEMP_C, temp_value))

        byte4 = (raw >> 32) & 0xFF
        byte4 &= ~(0x07 | (0x03 << 3) | (1 << 7))
        byte4 |= (mode_value & 0x07) | ((fan_value & 0x03) << 3)
        if power_on:
            byte4 |= 1 << 7
        raw = (raw & ~(0xFF << 32)) | (byte4 << 32)

        temp_field = safe_temp - MIDEA_MIN_TEMP_C
        raw &= ~(0x1F << 24)
        raw |= temp_field << 24

        byte5 = (MIDEA_HEADER << 3) | MIDEA_TYPE_COMMAND
        raw &= ~(0xFF << 40)
        raw |= byte5 << 40

        checksum = midea_calc_checksum(raw)
        raw &= ~0xFF
        raw |= checksum

        return IRFrame(
            protocol=self.protocol_name,
            data=raw.to_bytes(6, "big"),
            bits=48,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != 6:
            raise ValueError("MIDEA frame must be 6 bytes")
        raw = int.from_bytes(data, "big")
        byte4 = (raw >> 32) & 0xFF
        return {
            "valid_checksum": midea_valid_checksum(raw),
            "power": bool(byte4 & (1 << 7)),
            "mode": MIDEA_MODE_NAMES.get(byte4 & 0x07, AcMode.OFF),
            "fan_speed": MIDEA_FAN_NAMES.get((byte4 >> 3) & 0x03, "auto"),
            "temperature_c": MIDEA_MIN_TEMP_C + ((raw >> 24) & 0x1F),
            "raw": raw,
        }
