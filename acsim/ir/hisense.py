"""آداپتور پروتکل IR هایسنس AUD (HISENSE_AUD) — بر اساس مشخصات رفتاری
کتابخانه ToniA/arduino-heatpumpir (HisenseHeatpumpIR، GPLv2؛ فقط واقعیت‌های
پروتکل، بدون کپی کد منبع) برای ریموت‌های Y-H1-01/Y-H1-02(E)/Y-J1/Y-E4-07.

فریم ۱۴ بایتی. چیدمان بیت‌ها:

  Byte0:  ثابت 0x87
  Byte1:  ثابت 0x06
  Byte2:  Fan(2) | Power <<2   (روشن=0x00، خاموش=0x04؛ Fan: Auto=0،
          FAN1/low=3، FAN2/medium=2، FAN3/high=1)
  Byte3:  Mode(4) | (Temp-18) <<4   (Heat=0x00، Cool=0x02، Dry=0x03،
          Auto/Fan=0x04 — مقدار Auto و Fan یکسان است و از هم قابل
          تفکیک نیستند؛ در parse مقدار 0x04 به‌صورت FAN برگردانده می‌شود)
  Byte4-9: صفر
  Byte10: ثابت 0x0C
  Byte11-12: صفر
  Byte13: چک‌سام، XOR بایت‌های ۲ تا ۱۲

قواعد کتابخانه مرجع: دمای معتبر ۱۸ تا ۳۲ درجه است و در غیر این صورت
21 درجه پیش‌فرض به کار می‌رود؛ در حالت‌های AUTO و DRY سرعت فن همیشه
AUTO است؛ در حالت FAN اگر فن AUTO خواسته شود، FAN1 و دمای ثابت ۲۵
درجه اعمال می‌شود. Swing در این پروتکل پشتیبانی نمی‌شود و نادیده
گرفته می‌شود (serialize-only؛ ارسال واقعی نیازمند ESP32 و تأیید HIL است).
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed

HISENSE_AUD_MODES = {
    AcMode.OFF: 0x04,
    AcMode.COOL: 0x02,
    AcMode.DRY: 0x03,
    AcMode.FAN: 0x04,
    AcMode.HEAT: 0x00,
}
HISENSE_AUD_MODE_NAMES = {
    0x00: AcMode.HEAT,
    0x02: AcMode.COOL,
    0x03: AcMode.DRY,
    0x04: AcMode.FAN,
}
HISENSE_AUD_FANS = {"auto": 0x00, "low": 0x03, "medium": 0x02, "high": 0x01}
HISENSE_AUD_FAN_NAMES = {0x00: "auto", 0x03: "low", 0x02: "medium", 0x01: "high"}
HISENSE_AUD_MIN_TEMP_C = 18
HISENSE_AUD_MAX_TEMP_C = 32
HISENSE_AUD_DEFAULT_TEMP_C = 21
HISENSE_AUD_FAN_TEMP_C = 25
HISENSE_AUD_POWER_ON = 0x00
HISENSE_AUD_POWER_OFF = 0x04
HISENSE_AUD_STATE_BYTES = 14
HISENSE_AUD_RESET_STATE = bytes(
    [0x87, 0x06, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x00, 0x00, 0x00]
)


def hisense_aud_calc_checksum(data: bytes) -> int:
    """چک‌سام HISENSE_AUD: XOR بایت‌های ۲ تا ۱۲."""
    total = 0
    for byte in data[2:13]:
        total ^= byte
    return total


def hisense_aud_valid_checksum(data: bytes) -> bool:
    if len(data) != HISENSE_AUD_STATE_BYTES:
        return False
    return data[13] == hisense_aud_calc_checksum(data)


class HisenseAudAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۱۴ بایتی HISENSE_AUD."""

    protocol_name = "HISENSE_AUD"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        state = bytearray(HISENSE_AUD_RESET_STATE)
        is_auto = command.mode == AcMode.OFF and command.power
        power_on = bool(command.power and (command.mode != AcMode.OFF or is_auto))

        requested_temp = round(command.temperature_c)
        if HISENSE_AUD_MIN_TEMP_C <= requested_temp <= HISENSE_AUD_MAX_TEMP_C:
            safe_temp = requested_temp
        else:
            safe_temp = HISENSE_AUD_DEFAULT_TEMP_C

        if is_auto:
            mode_value = HISENSE_AUD_MODES[AcMode.OFF]
            fan_value = HISENSE_AUD_FANS["auto"]
        elif not power_on:
            mode_value = HISENSE_AUD_MODES[AcMode.HEAT]
            fan_value = map_fan_speed(command.fan_speed, HISENSE_AUD_FANS)
        else:
            mode_value = HISENSE_AUD_MODES.get(
                command.mode, HISENSE_AUD_MODES[AcMode.HEAT]
            )
            fan_value = map_fan_speed(command.fan_speed, HISENSE_AUD_FANS)
            if command.mode == AcMode.DRY:
                fan_value = HISENSE_AUD_FANS["auto"]
            elif command.mode == AcMode.FAN and command.fan_speed == "auto":
                fan_value = HISENSE_AUD_FANS["low"]
                safe_temp = HISENSE_AUD_FAN_TEMP_C

        power_value = HISENSE_AUD_POWER_ON if power_on else HISENSE_AUD_POWER_OFF
        state[2] = (fan_value & 0x03) | power_value
        state[3] = ((safe_temp - HISENSE_AUD_MIN_TEMP_C) << 4) | (mode_value & 0x0F)
        state[13] = hisense_aud_calc_checksum(bytes(state))
        return IRFrame(
            protocol=self.protocol_name,
            data=bytes(state),
            bits=HISENSE_AUD_STATE_BYTES * 8,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != HISENSE_AUD_STATE_BYTES:
            raise ValueError(
                f"HISENSE_AUD frame must be {HISENSE_AUD_STATE_BYTES} bytes"
            )
        return {
            "valid_checksum": hisense_aud_valid_checksum(data),
            "valid_header": data[0] == 0x87 and data[1] == 0x06 and data[10] == 0x0C,
            "power": (data[2] & HISENSE_AUD_POWER_OFF) == 0,
            "mode": HISENSE_AUD_MODE_NAMES.get(data[3] & 0x0F, AcMode.HEAT),
            "fan_speed": HISENSE_AUD_FAN_NAMES.get(data[2] & 0x03, "auto"),
            "temperature_c": HISENSE_AUD_MIN_TEMP_C + ((data[3] >> 4) & 0x0F),
            "swing": False,
        }
