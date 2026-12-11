"""آداپتور پروتکل IR تی‌سی‌ال (TCL112AC) — بر اساس IRremoteESP8266 ir_Tcl
(Apache-2.0؛ سریال‌سازی مجدد واقعیت‌های پروتکل).

فریم وضعیت عادی ۱۴ بایتی (112 بیت). چیدمان بیت‌ها:

  Byte0-2: ثابت 0x23, 0xCB, 0x26
  Byte3:   MsgType(2)              (Normal=0b01)
  Byte4:   0x00
  Byte5:   Power <<2               (روشن=0x04، خاموش=0x00؛ بقیه بیت‌ها از
                                    حالت known-good حفظ می‌شوند)
  Byte6:   Mode(4)                 (Heat=1، Dry=2، Cool=3، Fan=7، Auto=8)
  Byte7:   Temp(4) = 31 - temp_int (بازه ۱۶ تا ۳۱ درجه، گام ۰٫۵ درجه)
  Byte8:   Fan(3) | SwingV <<3     (Fan: Auto=0، Min/lowest=1، Low=2،
                                    Med=3، High=5؛ SwingV روشن=0b111)
  Byte9-11: صفر
  Byte12:  HalfDegree <<5 | isTcl <<7   (isTcl=1 => 0x80)
  Byte13:  Sum                     (چک‌سام)

چک‌سام پیام عادی: جمع بایت‌های ۰ تا ۱۲ پیمانه ۲۵۶. برای پیام ویژه
(MsgType=2، مثل quiet) طبق کتابخانه آفست 0x0F به جمع افزوده می‌شود؛
این آداپتور فقط پیام عادی سریال می‌کند و در parse هر دو حالت را
برای اعتبارسنجی چک‌سام در نظر می‌گیرد.
حالت known-good مبنا (Cool، ۲۴ درجه، Fan Auto، روشن) از مثال واقعی
DecodeRealExample در تست‌های کتابخانه مرجع گرفته شده است:
23 CB 26 01 00 24 03 07 40 00 00 00 80 03.
قاعده کتابخانه: در حالت Fan سرعت فن High تنظیم می‌شود.
(serialize-only؛ ارسال واقعی نیازمند ESP32 و تأیید HIL است؛ نام
آداپتور فقط نام پروتکل است و ادعای انطباق با مدل خاصی از پایگاه
داده دستگاه‌ها ایجاد نمی‌کند.)
"""

from ..core import AcCommand, AcMode
from .base import IRFrame, map_fan_speed

TCL112AC_MODES = {
    AcMode.OFF: 8,
    AcMode.COOL: 3,
    AcMode.DRY: 2,
    AcMode.FAN: 7,
    AcMode.HEAT: 1,
}
TCL112AC_MODE_NAMES = {
    1: AcMode.HEAT,
    2: AcMode.DRY,
    3: AcMode.COOL,
    7: AcMode.FAN,
    8: AcMode.OFF,
}
TCL112AC_FANS = {
    "auto": 0,
    "lowest": 1,
    "low": 2,
    "medium": 3,
    "high": 5,
    "max": 5,
}
TCL112AC_FAN_NAMES = {0: "auto", 1: "lowest", 2: "low", 3: "medium", 5: "high"}
TCL112AC_MIN_TEMP_C = 16.0
TCL112AC_MAX_TEMP_C = 31.0
TCL112AC_MSG_NORMAL = 0b01
TCL112AC_MSG_SPECIAL = 0b10
TCL112AC_POWER_BIT = 0x04
TCL112AC_SWING_ON = 0b111
TCL112AC_STATE_BYTES = 14
TCL112AC_RESET_STATE = bytes(
    [
        0x23,
        0xCB,
        0x26,
        0x01,
        0x00,
        0x24,
        0x03,
        0x07,
        0x40,
        0x00,
        0x00,
        0x00,
        0x80,
        0x03,
    ]
)


def tcl112ac_calc_checksum(data: bytes) -> int:
    """چک‌سام TCL112AC: جمع بایت‌های ۰ تا ۱۲ (با آفست 0x0F برای پیام ویژه)."""
    total = sum(data[:13]) & 0xFF
    if len(data) > 4 and (data[3] & 0x03) == TCL112AC_MSG_SPECIAL:
        total = (total + 0x0F) & 0xFF
    return total


def tcl112ac_valid_checksum(data: bytes) -> bool:
    if len(data) != TCL112AC_STATE_BYTES:
        return False
    return data[13] == tcl112ac_calc_checksum(data)


class Tcl112AcAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم وضعیت عادی ۱۴ بایتی TCL112AC."""

    protocol_name = "TCL112AC"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        state = bytearray(TCL112AC_RESET_STATE)
        is_auto = command.mode == AcMode.OFF and command.power
        power_on = bool(command.power and (command.mode != AcMode.OFF or is_auto))

        mode_value = TCL112AC_MODES.get(command.mode, TCL112AC_MODES[AcMode.OFF])
        if command.mode == AcMode.FAN:
            fan_value = TCL112AC_FANS["high"]
        else:
            fan_value = map_fan_speed(command.fan_speed, TCL112AC_FANS)

        safe_temp = max(
            TCL112AC_MIN_TEMP_C, min(TCL112AC_MAX_TEMP_C, command.temperature_c)
        )
        half_degrees = int(safe_temp * 2)
        half_degree = half_degrees & 1
        temp_int = half_degrees // 2

        state[3] = (state[3] & 0xFC) | TCL112AC_MSG_NORMAL
        if power_on:
            state[5] |= TCL112AC_POWER_BIT
        else:
            state[5] &= ~TCL112AC_POWER_BIT
        state[6] = (state[6] & 0xF0) | (mode_value & 0x0F)
        state[7] = (state[7] & 0xF0) | ((int(TCL112AC_MAX_TEMP_C) - temp_int) & 0x0F)
        swing_value = TCL112AC_SWING_ON if command.swing else 0
        state[8] = (state[8] & 0xC0) | ((swing_value & 0x07) << 3) | (fan_value & 0x07)
        state[12] = (state[12] & ~0x20) | (half_degree << 5)
        state[13] = tcl112ac_calc_checksum(bytes(state))
        return IRFrame(
            protocol=self.protocol_name,
            data=bytes(state),
            bits=TCL112AC_STATE_BYTES * 8,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != TCL112AC_STATE_BYTES:
            raise ValueError(f"TCL112AC frame must be {TCL112AC_STATE_BYTES} bytes")
        temperature_c = TCL112AC_MAX_TEMP_C - (data[7] & 0x0F)
        if data[12] & 0x20:
            temperature_c += 0.5
        swing_bits = (data[8] >> 3) & 0x07
        return {
            "valid_checksum": tcl112ac_valid_checksum(data),
            "valid_header": data[0] == 0x23 and data[1] == 0xCB and data[2] == 0x26,
            "is_tcl": bool(data[12] & 0x80),
            "msg_type": data[3] & 0x03,
            "power": bool(data[5] & TCL112AC_POWER_BIT),
            "mode": TCL112AC_MODE_NAMES.get(data[6] & 0x0F, AcMode.OFF),
            "fan_speed": TCL112AC_FAN_NAMES.get(data[8] & 0x07, "auto"),
            "temperature_c": temperature_c,
            "swing": swing_bits == TCL112AC_SWING_ON,
        }
