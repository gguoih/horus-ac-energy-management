"""تست آداپتور LG — بردارهای چک‌سام از ثابت‌های کتابخانه IRremoteESP8266.

همه داده‌ها SYNTHETIC (سریالیزاسیون) هستند و اجرای فیزیکی را اثبات نمی‌کنند.
"""

import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import get_adapter, list_supported_protocols, serialize_command
from acsim.ir.lg import (
    LG_OFF_COMMAND,
    LgAdapter,
    lg_bytes_to_raw,
    lg_valid_checksum,
)

# ثابت‌های کتابخانه ir_LG.h که چک‌سام داخلی‌شان باید برقرار باشد.
LIBRARY_RAW_CODES = [
    0x88C0051,  # kLgAcOffCommand
    0x88C00A6,  # kLgAcLightToggle
    0x8813048,  # kLgAcSwingVLowest
    0x8813059,  # kLgAcSwingVLow
    0x881306A,  # kLgAcSwingVMiddle
    0x881307B,  # kLgAcSwingVUpperMiddle
    0x881308C,  # kLgAcSwingVHigh
    0x881309D,  # kLgAcSwingVHighest
    0x8813149,  # kLgAcSwingVSwing
    0x881315A,  # kLgAcSwingVOff
    0x881316B,  # kLgAcSwingHAuto
    0x881317C,  # kLgAcSwingHOff
]


def _cool_command(**overrides):
    fields = {
        "mode": AcMode.COOL,
        "temperature_c": 25.0,
        "fan_speed": "auto",
        "swing": False,
        "power": True,
    }
    fields.update(overrides)
    return AcCommand(**fields)


class TestLgLibraryChecksums(unittest.TestCase):
    def test_library_raw_codes_have_valid_checksum(self):
        for raw in LIBRARY_RAW_CODES:
            self.assertTrue(lg_valid_checksum(raw), f"bad checksum: {raw:#x}")

    def test_off_command_constant_matches_library(self):
        self.assertEqual(LG_OFF_COMMAND, 0x88C0051)


class TestLgAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = LgAdapter()

    def test_cool_roundtrip(self):
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(frame.bits, 28)
        self.assertEqual(len(frame.data), 4)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["valid_signature"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["fan_speed"], "auto")
        self.assertEqual(parsed["temperature_c"], 25)

    def test_cool_25_auto_exact_frame_vector(self):
        # محاسبه از ثابت‌های کتابخانه: Sign=0x88, Mode=Cool, Temp=25-15, Fan=Auto.
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(lg_bytes_to_raw(frame.data), 0x08800A5F)
        self.assertEqual(frame.hex, "5f0a8008")

    def test_temperature_clamped_to_16_30(self):
        low = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=10.0)).data
        )
        high = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=35.0)).data
        )
        self.assertEqual(low["temperature_c"], 16)
        self.assertEqual(high["temperature_c"], 30)

    def test_modes_heat_dry_fan(self):
        for mode in (AcMode.HEAT, AcMode.DRY, AcMode.FAN):
            parsed = self.adapter.parse(
                self.adapter.serialize(_cool_command(mode=mode)).data
            )
            self.assertEqual(parsed["mode"], mode)

    def test_off_mode_with_power_is_lg_auto(self):
        frame = self.adapter.serialize(_cool_command(mode=AcMode.OFF, power=True))
        raw = lg_bytes_to_raw(frame.data)
        self.assertEqual((raw >> 12) & 0x07, 3)  # kLgAcAuto
        self.assertTrue(self.adapter.parse(frame.data)["power"])

    def test_power_off_uses_special_off_command(self):
        frame = self.adapter.serialize(AcCommand(mode=AcMode.COOL, power=False))
        self.assertEqual(lg_bytes_to_raw(frame.data), LG_OFF_COMMAND)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["is_off_command"])
        self.assertTrue(parsed["valid_checksum"])
        self.assertFalse(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.OFF)
        self.assertIsNone(parsed["temperature_c"])

    def test_fan_speeds(self):
        cases = {"low": 1, "medium": 2, "high": 4, "auto": 5, "lowest": 0}
        for name, nibble in cases.items():
            frame = self.adapter.serialize(_cool_command(fan_speed=name))
            self.assertEqual((lg_bytes_to_raw(frame.data) >> 4) & 0x0F, nibble)

    def test_parse_rejects_wrong_length(self):
        with self.assertRaises(ValueError):
            self.adapter.parse(b"\x01\x02")


class TestLgRegistry(unittest.TestCase):
    def test_lg_registered(self):
        self.assertIn("LG", list_supported_protocols())
        frame = serialize_command("LG", _cool_command())
        self.assertEqual(frame.protocol, "LG")
        self.assertIsInstance(get_adapter("LG"), LgAdapter)


if __name__ == "__main__":
    unittest.main()
