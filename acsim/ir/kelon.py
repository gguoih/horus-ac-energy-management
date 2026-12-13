"""آداپتور پروتکل IR کلون ۱۶۸ بیتی (KELON168) — بر اساس واقعیت‌های پروتکل
کتابخانه IRremoteESP8266 v2.9.0 (ir_Kelon.cpp/h؛ LGPL-2.1، فقط واقعیت
پروتکل، صفر خط کد کپی‌شده) برای ریموت‌های DG11R2-01 و RCH-R0Y3.

فریم ۲۱ بایتی (سه بخش ۶+۸+۷ بایتی در ارسال). تصمیم دروازه R10: این
پروتکل در v2.9.0 پشتیبانی می‌شود و ریموت‌های استاندارد بازار ایران از
همین خانواده‌اند؛ پس serialize-only پیاده می‌شود و تطبیق فیزیکی با
ریموت واقعی در HIL (R11b) تأیید خواهد شد — ادعای تطبیق با مدل خاص
دستگاه در دیتابیس فقط در صورت ثبت صریح انجام می‌شود.

چیدمان (حالت reset کتابخانه مرجع):
  Byte0-1: ثابت 0x83, 0x06
  Byte2:   Fan(2) | PowerToggle<<2 | Sleep<<3 | Swing1<<7
           (فن: Auto=(0,0) Min=(3,0) Low=(3,Fan2) Medium=(2,0)
            High=(1,Fan2) Max=(1,0) — کدگذاری دو قسمتی Fan/Fan2)
  Byte3:   Mode(3) | Temp<<4   (Heat=0, Auto=1, Cool=2, Dry=3, Fan=4؛
           Temp = دما − 16، بازه 16..32)
  Byte5:   Super1/Super2 (همیشه 0 در این آداپتور؛ Turbo پشتیبانی نمی‌شود)
  Byte6:   ثابت reset 0x80 (+ ساعت در صورت تنظیم، این آداپتور 0)
  Byte8:   Swing2<<6
  Byte13:  Sum1 = XOR بایت‌های 2..12 (بردار کپچر واقعی دورخانه)
  Byte15:  Cmd (کد دکمه؛ قرارداد میزبان ASSUMED مستند در serialize)
  Byte16:  Fan2<<1
  Byte18:  Model1(4)=8 | On<<4 | Model2(3)<<5=1 (ریموت DG11R2-01)
  Byte20:  Sum2 = XOR بایت‌های 14..19

قواعد: دما به بازه 16..31 کلمپ می‌شود (کتابخانه مرجع تا 32 کلمپ می‌کند
ولی فیلد Temp چهار بیتی است و 32 در آن truncate می‌شود؛ ما تا 31
کلمپ می‌کنیم تا مقدار ارسالی با مقدار parse‌شده یکی باشد)؛ در حالت
AUTO (OFF+روشن) فن AUTO و دمای 23 اعمال می‌شود (رفتار کتابخانه)؛
Sleep/Super/Timer/Clock در AcCommand فیلد ندارند و صفر می‌مانند.
"""

from ..core import AcCommand, AcMode
from .base import IRFrame

KELON168_MODES = {
    AcMode.OFF: 1,
    AcMode.HEAT: 0,
    AcMode.COOL: 2,
    AcMode.DRY: 3,
    AcMode.FAN: 4,
}
KELON168_MODE_NAMES = {
    0: AcMode.HEAT,
    1: AcMode.OFF,
    2: AcMode.COOL,
    3: AcMode.DRY,
    4: AcMode.FAN,
}
# (Fan bits 0-1 در بایت۲، Fan2 بیت۱ در بایت۱۶)
KELON168_FANS = {
    "auto": (0, 0),
    "min": (3, 0),
    "low": (3, 1),
    "medium": (2, 0),
    "high": (1, 1),
    "max": (1, 0),
}
KELON168_FAN_NAMES = {bits: name for name, bits in KELON168_FANS.items()}
KELON168_MIN_TEMP_C = 16
KELON168_MAX_TEMP_C = 31  # 32 در فیلد ۴ بیتی Temp جا نمی‌شود (truncate مرجع)
KELON168_AUTO_TEMP_C = 23
KELON168_STATE_BYTES = 21
KELON168_RESET_STATE = bytes(
    [
        0x83,
        0x06,
        0x00,
        0x70,
        0x00,
        0x00,
        0x80,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x28,
        0x00,
        0x00,
    ]
)
KELON168_CMD_POWER = 0x01
KELON168_CMD_TEMP = 0x02
KELON168_CMD_MODE = 0x06
KELON168_CMD_SWING = 0x07
KELON168_CMD_IFEEL = 0x0D
KELON168_CMD_FAN_SPEED = 0x11


def kelon168_calc_checksums(data: bytes) -> tuple[int, int]:
    """(Sum1, Sum2) = XOR بایت‌های ۲..۱۲ و ۱۴..۱۹."""
    sum1 = 0
    for byte in data[2:13]:
        sum1 ^= byte
    sum2 = 0
    for byte in data[14:20]:
        sum2 ^= byte
    return sum1, sum2


def kelon168_valid_checksum(data: bytes) -> bool:
    if len(data) != KELON168_STATE_BYTES:
        return False
    sum1, sum2 = kelon168_calc_checksums(data)
    return data[13] == sum1 and data[20] == sum2


class Kelon168Adapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۲۱ بایتی KELON168."""

    protocol_name = "KELON168"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        state = bytearray(KELON168_RESET_STATE)
        is_auto = command.mode == AcMode.OFF and command.power
        power_on = bool(command.power)

        if is_auto:
            mode_value = KELON168_MODES[AcMode.OFF]
            fan_bits, fan2_bit = KELON168_FANS["auto"]
            temp_c = KELON168_AUTO_TEMP_C
        elif not power_on:
            mode_value = KELON168_MODES.get(command.mode, KELON168_MODES[AcMode.HEAT])
            if command.mode == AcMode.OFF:
                mode_value = KELON168_MODES[AcMode.HEAT]
            fan_bits, fan2_bit = KELON168_FANS.get(
                str(command.fan_speed).strip().lower(), KELON168_FANS["auto"]
            )
            temp_c = round(command.temperature_c)
        else:
            mode_value = KELON168_MODES.get(command.mode, KELON168_MODES[AcMode.HEAT])
            fan_bits, fan2_bit = KELON168_FANS.get(
                str(command.fan_speed).strip().lower(), KELON168_FANS["auto"]
            )
            temp_c = round(command.temperature_c)
        temp_c = max(KELON168_MIN_TEMP_C, min(KELON168_MAX_TEMP_C, temp_c))

        swing = bool(command.swing)
        state[2] = (fan_bits & 0x03) | 0x04
        if swing:
            state[2] |= 0x80
            state[8] |= 0x40
        state[3] = ((temp_c - KELON168_MIN_TEMP_C) << 4) | (mode_value & 0x07)
        state[16] = (fan2_bit & 0x01) << 1
        if power_on:
            state[18] |= 0x10

        # قرارداد میزبان برای بایت Cmd (کد دکمه) — ASSUMED، تأیید HIL در R11b:
        # خاموش=Power، در غیر این صورت اولویت Swing > Fan > Temp > Mode/IFeel.
        if not power_on:
            cmd_byte = KELON168_CMD_POWER
        elif swing:
            cmd_byte = KELON168_CMD_SWING
        elif fan_bits != 0 or fan2_bit:
            cmd_byte = KELON168_CMD_FAN_SPEED
        elif is_auto:
            cmd_byte = KELON168_CMD_IFEEL
        else:
            cmd_byte = KELON168_CMD_TEMP
        state[15] = cmd_byte

        sum1, sum2 = kelon168_calc_checksums(bytes(state))
        state[13] = sum1
        state[20] = sum2
        return IRFrame(
            protocol=self.protocol_name,
            data=bytes(state),
            bits=KELON168_STATE_BYTES * 8,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != KELON168_STATE_BYTES:
            raise ValueError(f"KELON168 frame must be {KELON168_STATE_BYTES} bytes")
        fan_bits = (data[2] & 0x03, (data[16] >> 1) & 0x01)
        return {
            "valid_checksum": kelon168_valid_checksum(data),
            "valid_header": data[0] == 0x83 and data[1] == 0x06,
            "power": bool(data[18] & 0x10),
            "power_toggle": bool(data[2] & 0x04),
            "mode": KELON168_MODE_NAMES.get(data[3] & 0x07, AcMode.HEAT),
            "fan_speed": KELON168_FAN_NAMES.get(fan_bits, "auto"),
            "temperature_c": KELON168_MIN_TEMP_C + ((data[3] >> 4) & 0x0F),
            "swing": bool(data[2] & 0x80) and bool(data[8] & 0x40),
            "sleep": bool(data[2] & 0x08),
            "command": data[15],
        }
