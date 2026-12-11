"""تست آداپتور SAMSUNG_AC — بردارهای چک‌سام از ثابت‌های کتابخانه IRremoteESP8266.

همه داده‌ها SYNTHETIC (سریالیزاسیون) هستند و اجرای فیزیکی را اثبات نمی‌کنند.
"""

import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import get_adapter, list_supported_protocols, serialize_command
from acsim.ir.samsung import SamsungAcAdapter, samsung_valid_checksum

# پیام‌های توسعه‌یافته ثابت کتابخانه (sendOn / sendOff در ir_Samsung.cpp).
LIBRARY_ON = bytes.fromhex("02920f000000f001d20f0000000001e2fe718011f0")
LIBRARY_OFF = bytes.fromhex("02b20f000000c001d20f000000000102ff718011c0")
LIBRARY_RESET_SECTION1 = bytes.fromhex("02920f000000f0")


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


class TestSamsungLibraryChecksums(unittest.TestCase):
    def test_library_on_off_messages_have_valid_checksums(self):
        self.assertTrue(samsung_valid_checksum(LIBRARY_ON))
        self.assertTrue(samsung_valid_checksum(LIBRARY_OFF))
        self.assertTrue(samsung_valid_checksum(LIBRARY_RESET_SECTION1))

    def test_tampered_byte_breaks_checksum(self):
        tampered = bytearray(LIBRARY_RESET_SECTION1)
        tampered[3] ^= 0xFF
        self.assertFalse(samsung_valid_checksum(bytes(tampered)))


class TestSamsungAcAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = SamsungAcAdapter()

    def test_cool_roundtrip(self):
        frame = self.adapter.serialize(_cool_command(fan_speed="medium", swing=True))
        self.assertEqual(frame.bits, 112)
        self.assertEqual(len(frame.data), 14)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["valid_header"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["fan_speed"], "medium")
        self.assertEqual(parsed["temperature_c"], 25)
        self.assertTrue(parsed["swing"])

    def test_cool_25_auto_exact_frame_vector(self):
        # مشتق‌شده مستقل از ثابت‌های کتابخانه (reset state + setterهای مستند).
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(frame.hex, "02920f000000f001d2fe719011f0")
        self.assertTrue(samsung_valid_checksum(frame.data))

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

    def test_auto_mode_forces_special_fan(self):
        frame = self.adapter.serialize(
            _cool_command(mode=AcMode.OFF, power=True, fan_speed="high")
        )
        data = frame.data
        self.assertEqual((data[12] >> 4) & 0x07, 0)  # kSamsungAcAuto
        self.assertEqual((data[12] >> 1) & 0x07, 6)  # kSamsungAcFanAuto2
        parsed = self.adapter.parse(data)
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["fan_speed"], "auto")

    def test_power_off_clears_power_bits(self):
        frame = self.adapter.serialize(_cool_command(power=False))
        self.assertEqual((frame.data[6] >> 4) & 0x03, 0)
        self.assertEqual((frame.data[13] >> 4) & 0x03, 0)
        parsed = self.adapter.parse(frame.data)
        self.assertFalse(parsed["power"])
        self.assertTrue(parsed["valid_checksum"])

    def test_fan_speeds(self):
        cases = {"low": 2, "lowest": 2, "medium": 4, "high": 5, "auto": 0, "max": 7}
        for name, bits_value in cases.items():
            frame = self.adapter.serialize(_cool_command(fan_speed=name))
            self.assertEqual((frame.data[12] >> 1) & 0x07, bits_value)

    def test_swing_on_off_bits(self):
        on_frame = self.adapter.serialize(_cool_command(swing=True))
        off_frame = self.adapter.serialize(_cool_command(swing=False))
        self.assertEqual((on_frame.data[9] >> 4) & 0x07, 0b010)
        self.assertEqual((off_frame.data[9] >> 4) & 0x07, 0b111)

    def test_parse_rejects_wrong_length(self):
        with self.assertRaises(ValueError):
            self.adapter.parse(b"\x02\x92\x0f")


class TestSamsungRegistry(unittest.TestCase):
    def test_samsung_ac_registered(self):
        self.assertIn("SAMSUNG_AC", list_supported_protocols())
        frame = serialize_command("SAMSUNG_AC", _cool_command())
        self.assertEqual(frame.protocol, "SAMSUNG_AC")
        self.assertIsInstance(get_adapter("SAMSUNG_AC"), SamsungAcAdapter)


if __name__ == "__main__":
    unittest.main()
