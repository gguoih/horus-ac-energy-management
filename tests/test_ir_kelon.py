"""تست آداپتور KELON168 — بردارها مستقل از منطق پیاده‌سازی محاسبه شده‌اند.

همه داده‌ها SYNTHETIC (سریالیزاسیون) هستند و اجرای فیزیکی را اثبات نمی‌کنند.
منبع رفتار پروتکل: IRremoteESP8266 v2.9.0 (ir_Kelon)؛ بردار کپچر واقعی
از تست دورخانه همان کتابخانه (ir_Kelon_test.cpp) برای parse چک‌سام‌ها.
"""

import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import get_adapter, list_supported_protocols, serialize_command
from acsim.ir.kelon import Kelon168Adapter, kelon168_valid_checksum

CAPTURED_VECTOR = bytes(
    [
        0x83,
        0x06,
        0x03,
        0x70,
        0x00,
        0x00,
        0x8D,
        0x17,
        0x00,
        0x00,
        0x00,
        0x80,
        0x18,
        0x71,
        0x20,
        0x00,
        0x00,
        0x00,
        0x38,
        0x00,
        0x18,
    ]
)


def _command(**overrides):
    fields = {
        "mode": AcMode.COOL,
        "temperature_c": 25.0,
        "fan_speed": "auto",
        "swing": False,
        "power": True,
    }
    fields.update(overrides)
    return AcCommand(**fields)


class TestKelon168Adapter(unittest.TestCase):
    def setUp(self):
        self.adapter = Kelon168Adapter()

    def test_registry(self):
        self.assertIn("KELON168", list_supported_protocols())
        self.assertIsInstance(get_adapter("KELON168"), Kelon168Adapter)
        frame = serialize_command("KELON168", _command())
        self.assertEqual(frame.protocol, "KELON168")

    def test_cool_25_auto_exact_frame_vector(self):
        # مستقل: byte2=0x04 (power toggle)، byte3=((25-16)<<4)|2=0x92،
        # byte15=CmdTemp=0x02، byte18=0x38 (مدل+روشن)،
        # Sum1=XOR(04,92,80)=0x16، Sum2=XOR(02,38)=0x3A.
        frame = self.adapter.serialize(_command())
        self.assertEqual(frame.bits, 168)
        self.assertEqual(len(frame.data), 21)
        self.assertEqual(frame.hex, "83060492000080000000000000160002000038003a")
        self.assertTrue(kelon168_valid_checksum(frame.data))

    def test_captured_vector_parse(self):
        parsed = self.adapter.parse(CAPTURED_VECTOR)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["valid_header"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.HEAT)
        self.assertEqual(parsed["temperature_c"], 23)
        self.assertEqual(parsed["fan_speed"], "min")
        self.assertFalse(parsed["swing"])

    def test_roundtrip_modes_fans_swing(self):
        for mode, fan in (
            (AcMode.HEAT, "low"),
            (AcMode.DRY, "medium"),
            (AcMode.FAN, "high"),
            (AcMode.COOL, "max"),
        ):
            parsed = self.adapter.parse(
                self.adapter.serialize(
                    _command(mode=mode, fan_speed=fan, swing=True)
                ).data
            )
            self.assertTrue(parsed["valid_checksum"], (mode, fan))
            self.assertEqual(parsed["mode"], mode)
            self.assertEqual(parsed["fan_speed"], fan)
            self.assertTrue(parsed["swing"])
            self.assertTrue(parsed["power"])

    def test_temperature_clamped_16_to_31(self):
        hi = self.adapter.parse(
            self.adapter.serialize(_command(temperature_c=40.0)).data
        )
        lo = self.adapter.parse(
            self.adapter.serialize(_command(temperature_c=10.0)).data
        )
        self.assertEqual(hi["temperature_c"], 31)
        self.assertEqual(lo["temperature_c"], 16)

    def test_auto_mode_defaults_temp23_fan_auto(self):
        parsed = self.adapter.parse(
            self.adapter.serialize(
                _command(mode=AcMode.OFF, temperature_c=28.0, fan_speed="high")
            ).data
        )
        self.assertEqual(parsed["mode"], AcMode.OFF)
        self.assertEqual(parsed["temperature_c"], 23)
        self.assertEqual(parsed["fan_speed"], "auto")

    def test_power_off_frame(self):
        frame = self.adapter.serialize(_command(power=False))
        parsed = self.adapter.parse(frame.data)
        self.assertFalse(parsed["power"])
        self.assertTrue(parsed["valid_checksum"])
        self.assertEqual(frame.data[15], 0x01)  # CmdPower


if __name__ == "__main__":
    unittest.main()
