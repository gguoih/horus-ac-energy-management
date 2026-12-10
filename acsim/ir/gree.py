"""آداپتور پروتکل IR گرین (GREE) — بر اساس IRremoteESP8266 ir_Gree.

چیدمان بیت‌ها (کم‌ارزش‌ترین بیت اول هر بایت):
  Byte0: Mode(3) | Power <<3 | Fan(2) <<4 | SwingAuto <<6 | Sleep <<7
  Byte1: Temp(4) | TimerHalfHr <<4 | TimerTensHr(2) <<5 | TimerEnabled <<7
  Byte2: TimerHours(4) | Turbo <<4 | Light <<5 | ModelA <<6 | Xfan <<7
  Byte3: TempExtraDegreeF <<2 | UseFahrenheit <<3 | unknown1(4) <<4 (=5)
  Byte4: SwingV(4) | SwingH(3) <<4
  Byte5: DisplayTemp(2) | IFeel <<2 | unknown2(3) <<3 (=4) | WiFi <<6
  Byte6: 0
  Byte7: Econo <<2 | Sum(4) <<4  (چک‌سام Kelvinator)
"""

from ..core import AcCommand, AcMode
from .base import (
    IRFrame,
    kelvinator_block_checksum,
    kelvinator_valid_checksum,
    map_fan_speed,
)

GREE_MODES = {
    AcMode.OFF: 0,
    AcMode.COOL: 1,
    AcMode.DRY: 2,
    AcMode.FAN: 3,
    AcMode.HEAT: 4,
}
GREE_MODE_NAMES = {value: key for key, value in GREE_MODES.items()}
GREE_FANS = {"auto": 0, "low": 1, "medium": 2, "high": 3}
GREE_FAN_NAMES = {0: "auto", 1: "low", 2: "medium", 3: "high"}
GREE_MIN_TEMP_C = 16
GREE_MAX_TEMP_C = 30
GREE_AUTO_TEMP_C = 25
GREE_STATE_LENGTH = 8


class GreeAdapter:
    """سریالیزاسیون فرمان AcCommand به فریم ۸ بایتی GREE."""

    protocol_name = "GREE"
    carrier_khz = 38

    def serialize(self, command: AcCommand) -> IRFrame:
        state = bytearray(GREE_STATE_LENGTH)
        state[1] = 0x09
        state[2] = 0x20
        state[3] = 0x50
        state[5] = 0x20

        power_on = bool(command.power and command.mode != AcMode.OFF)
        mode_value = GREE_MODES.get(command.mode, 0)
        is_auto = command.mode == AcMode.OFF and command.power

        if is_auto:
            mode_value = 0
        fan_value = map_fan_speed(command.fan_speed, GREE_FANS)
        if mode_value == GREE_MODES[AcMode.DRY]:
            fan_value = 1

        requested_temp = round(command.temperature_c)
        safe_temp = max(GREE_MIN_TEMP_C, min(GREE_MAX_TEMP_C, requested_temp))
        if mode_value == 0:
            safe_temp = GREE_AUTO_TEMP_C

        state[0] = (
            (mode_value & 0x07)
            | ((1 if power_on else 0) << 3)
            | ((fan_value & 0x03) << 4)
            | ((1 if command.swing else 0) << 6)
        )
        state[1] = (state[1] & 0xF0) | (safe_temp - GREE_MIN_TEMP_C)
        state[2] = (state[2] & 0xBF) | ((1 if power_on else 0) << 6)
        state[4] = (1 if command.swing else 0) & 0x0F

        state[7] = (state[7] & 0x0F) | (kelvinator_block_checksum(bytes(state)) << 4)
        return IRFrame(
            protocol=self.protocol_name,
            data=bytes(state),
            bits=GREE_STATE_LENGTH * 8,
            carrier_khz=self.carrier_khz,
        )

    def parse(self, data: bytes) -> dict:
        if len(data) != GREE_STATE_LENGTH:
            raise ValueError(f"GREE frame must be {GREE_STATE_LENGTH} bytes")
        return {
            "valid_checksum": kelvinator_valid_checksum(data),
            "power": bool(data[0] & 0x08),
            "mode": GREE_MODE_NAMES.get(data[0] & 0x07, AcMode.OFF),
            "fan_speed": GREE_FAN_NAMES.get((data[0] >> 4) & 0x03, "auto"),
            "swing": bool(data[0] & 0x40),
            "temperature_c": GREE_MIN_TEMP_C + (data[1] & 0x0F),
        }
