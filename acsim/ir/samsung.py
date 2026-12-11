"""آداپتور پروتکل IR سامسونگ (SAMSUNG_AC) — بر اساس IRremoteESP8266 ir_Samsung.

فریم وضعیت عادی ۱۴ بایتی در دو سکشن ۷ بایتی (LSB first). چیدمان بیت‌ها:

  Byte0:   ثابت 0x02
  Byte1:   نیم‌بایت پایین خالی | Sum1Lower (نیم‌بایت بالا، چک‌سام سکشن ۱)
  Byte2:   Sum1Upper (نیم‌بایت پایین) | خالی
  Byte3-4: ثابت 0x00
  Byte5:   خالی(4) | Sleep(1) | Quiet(1) | خالی(2)
  Byte6:   خالی(4) | Power1(2) | خالی(2)    (روشن=0b11، خاموش=0b00)
  Byte7:   ثابت 0x01
  Byte8:   خالی(4) | Sum2Lower (نیم‌بایت بالا، چک‌سام سکشن ۲)
  Byte9:   Sum2Upper(4) | Swing(3) | خالی(1) (روشن عمودی=0b010، خاموش=0b111)
  Byte10:  خالی(1) | FanSpecial(3) | Display(1) | خالی(2) | Clean(1)
  Byte11:  Ion(1) | Clean(1) | خالی(2) | Temp(4)   (Temp = دما - ۱۶)
  Byte12:  خالی(1) | Fan(3) | Mode(3) | خالی(1)    (Auto=0, Cool=1, Dry=2, Fan=3, Heat=4)
  Byte13:  خالی(2) | Beep(1) | خالی(1) | Power2(2) | خالی(2)

چک‌سام هر سکشن (calcSectionChecksum در کتابخانه): جمع بیت‌های ست‌شده
بایت اول + نیم‌بایت پایین بایت دوم + نیم‌بایت بالای بایت سوم + چهار بایت
بعدی، سپس XOR با 0xFF؛ نتیجه در دو نیم‌بایت Sum ذخیره می‌شود.

نکته کتابخانه: تغییر وضعیت روشن/خاموش در ارسال واقعی از پیام توسعه‌یافته
۲۱ بایتی استفاده می‌کند؛ این آداپتور فقط فریم وضعیت عادی ۱۴ بایتی را
سریال می‌کند (serialize-only؛ ارسال واقعی نیازمند ESP32 و تأیید HIL است).
مقادیر پیش‌فرض بایت‌های ثابت از stateReset کتابخانه گرفته شده‌اند.
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed

SAMSUNG_AC_MODES = {
    AcMode.OFF: 0,
    AcMode.COOL: 1,
    AcMode.DRY: 2,
    AcMode.FAN: 3,
    AcMode.HEAT: 4,
}
SAMSUNG_AC_MODE_NAMES = {value: key for key, value in SAMSUNG_AC_MODES.items()}
SAMSUNG_AC_FANS = {"auto": 0, "low": 2, "medium": 4, "high": 5, "lowest": 2, "max": 7}
SAMSUNG_AC_FAN_NAMES = {
    0: "auto",
    2: "low",
    4: "medium",
    5: "high",
    6: "auto",
    7: "high",
}
SAMSUNG_AC_MIN_TEMP_C = 16
SAMSUNG_AC_MAX_TEMP_C = 30
SAMSUNG_AC_SECTION_LENGTH = 7
SAMSUNG_AC_STATE_BYTES = 14
SAMSUNG_AC_SWING_ON = 0b010
SAMSUNG_AC_SWING_OFF = 0b111
SAMSUNG_AC_FAN_AUTO_SPECIAL = 6
SAMSUNG_AC_RESET_STATE = bytes(
    [
        0x02,
        0x92,
        0x0F,
        0x00,
        0x00,
        0x00,
        0xF0,
        0x01,
        0x02,
        0xAE,
        0x71,
        0x00,
        0x15,
        0xF0,
    ]
)


def samsung_calc_section_checksum(section: bytes) -> int:
    """چک‌سام یک سکشن ۷ بایتی طبق calcSectionChecksum کتابخانه مرجع."""
    total = section[0].bit_count()
    total += (section[1] & 0x0F).bit_count()
    total += ((section[2] >> 4) & 0x0F).bit_count()
    total += sum(byte.bit_count() for byte in section[3:SAMSUNG_AC_SECTION_LENGTH])
    return (total ^ 0xFF) & 0xFF


def samsung_get_section_checksum(section: bytes) -> int:
    """مقدار چک‌سام ذخیره‌شده در دو نیم‌بایت Sum یک سکشن."""
    return ((section[2] & 0x0F) << 4) | (section[1] >> 4)


def samsung_valid_checksum(data: bytes) -> bool:
    """بررسی چک‌سام همه سکشن‌های کامل فریم (هر ۷ بایت)."""
    if len(data) < SAMSUNG_AC_SECTION_LENGTH:
        return False
    offset = 0
    while offset + SAMSUNG_AC_SECTION_LENGTH <= len(data):
        section = data[offset : offset + SAMSUNG_AC_SECTION_LENGTH]
        if samsung_get_section_checksum(section) != samsung_calc_section_checksum(
            section
        ):
            return False
        offset += SAMSUNG_AC_SECTION_LENGTH
    return True


def _apply_section_checksum(state: bytearray, offset: int) -> None:
    checksum = samsung_calc_section_checksum(bytes(state[offset : offset + 7]))
    state[offset + 1] = (state[offset + 1] & 0x0F) | ((checksum & 0x0F) << 4)
    state[offset + 2] = (state[offset + 2] & 0xF0) | (checksum >> 4)


class SamsungAcAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم وضعیت عادی ۱۴ بایتی SAMSUNG_AC."""

    protocol_name = "SAMSUNG_AC"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        state = bytearray(SAMSUNG_AC_RESET_STATE)
        mode_value = SAMSUNG_AC_MODES.get(command.mode, SAMSUNG_AC_MODES[AcMode.OFF])
        if mode_value == SAMSUNG_AC_MODES[AcMode.OFF]:
            fan_value = SAMSUNG_AC_FAN_AUTO_SPECIAL
        else:
            fan_value = map_fan_speed(command.fan_speed, SAMSUNG_AC_FANS)
        requested_temp = round(command.temperature_c)
        safe_temp = max(
            SAMSUNG_AC_MIN_TEMP_C, min(SAMSUNG_AC_MAX_TEMP_C, requested_temp)
        )
        power_bits = 0x30 if command.power else 0x00
        state[6] = (state[6] & 0xCF) | power_bits
        state[13] = (state[13] & 0xCF) | power_bits
        swing_value = SAMSUNG_AC_SWING_ON if command.swing else SAMSUNG_AC_SWING_OFF
        state[9] = (state[9] & 0x8F) | (swing_value << 4)
        state[11] = (state[11] & 0x0F) | (
            ((safe_temp - SAMSUNG_AC_MIN_TEMP_C) & 0x0F) << 4
        )
        state[12] = (
            (state[12] & 0x81) | ((fan_value & 0x07) << 1) | ((mode_value & 0x07) << 4)
        )
        _apply_section_checksum(state, 0)
        _apply_section_checksum(state, SAMSUNG_AC_SECTION_LENGTH)
        return IRFrame(
            protocol=self.protocol_name,
            data=bytes(state),
            bits=SAMSUNG_AC_STATE_BYTES * 8,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != SAMSUNG_AC_STATE_BYTES:
            raise ValueError(f"SAMSUNG_AC frame must be {SAMSUNG_AC_STATE_BYTES} bytes")
        swing_bits = (data[9] >> 4) & 0x07
        return {
            "valid_checksum": samsung_valid_checksum(data),
            "valid_header": data[0] == SAMSUNG_AC_RESET_STATE[0],
            "power": ((data[6] >> 4) & 0x03) == 0x03
            and ((data[13] >> 4) & 0x03) == 0x03,
            "mode": SAMSUNG_AC_MODE_NAMES.get((data[12] >> 4) & 0x07, AcMode.OFF),
            "fan_speed": SAMSUNG_AC_FAN_NAMES.get((data[12] >> 1) & 0x07, "auto"),
            "temperature_c": SAMSUNG_AC_MIN_TEMP_C + ((data[11] >> 4) & 0x0F),
            "swing": swing_bits == SAMSUNG_AC_SWING_ON,
        }
