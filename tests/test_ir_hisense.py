"""تست آداپتور HISENSE_AUD — بردارها مستقل از منطق پیاده‌سازی محاسبه شده‌اند.

همه داده‌ها SYNTHETIC (سریالیزاسیون) هستند و اجرای فیزیکی را اثبات نمی‌کنند.
منبع رفتار پروتکل: مشخصات HisenseHeatpumpIR از ToniA/arduino-heatpumpir.
"""

import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import get_adapter, list_supported_protocols, serialize_command
from acsim.ir.hisense import HisenseAudAdapter, hisense_aud_valid_checksum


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


class TestHisenseAudAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = HisenseAudAdapter()

    def test_cool_roundtrip(self):
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(frame.bits, 112)
        self.assertEqual(len(frame.data), 14)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["valid_header"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["fan_speed"], "auto")
        self.assertEqual(parsed["temperature_c"], 25)
        self.assertFalse(parsed["swing"])

    def test_cool_25_auto_exact_frame_vector(self):
        # مستقل: byte2=0 (fan auto | power on)، byte3=((25-18)<<4)|0x02=0x72،
        # byte13=0x00^0x72^0x0c (بایت ۱۰ ثابت) = 0x7E.
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(frame.hex, "870600720000000000000c00007e")
        self.assertTrue(hisense_aud_valid_checksum(frame.data))

    def test_out_of_range_temperature_defaults_to_21(self):
        for requested in (10.0, 40.0):
            parsed = self.adapter.parse(
                self.adapter.serialize(_cool_command(temperature_c=requested)).data
            )
            self.assertEqual(parsed["temperature_c"], 21)

    def test_modes_heat_and_dry_roundtrip(self):
        for mode in (AcMode.HEAT, AcMode.DRY):
            parsed = self.adapter.parse(
                self.adapter.serialize(_cool_command(mode=mode)).data
            )
            self.assertEqual(parsed["mode"], mode)

    def test_dry_forces_fan_auto(self):
        frame = self.adapter.serialize(_cool_command(mode=AcMode.DRY, fan_speed="high"))
        self.assertEqual(frame.data[2] & 0x03, 0x00)
        self.assertEqual(self.adapter.parse(frame.data)["fan_speed"], "auto")

    def test_fan_auto_fan_becomes_low_at_fixed_25c(self):
        frame = self.adapter.serialize(
            _cool_command(mode=AcMode.FAN, temperature_c=28.0, fan_speed="auto")
        )
        parsed = self.adapter.parse(frame.data)
        self.assertEqual(parsed["mode"], AcMode.FAN)
        self.assertEqual(parsed["fan_speed"], "low")
        self.assertEqual(parsed["temperature_c"], 25)

    def test_fan_mode_keeps_requested_fan_and_temperature(self):
        parsed = self.adapter.parse(
            self.adapter.serialize(
                _cool_command(mode=AcMode.FAN, temperature_c=28.0, fan_speed="high")
            ).data
        )
        self.assertEqual(parsed["fan_speed"], "high")
        self.assertEqual(parsed["temperature_c"], 28)

    def test_auto_command_uses_shared_auto_fan_mode_bits(self):
        # AcMode.OFF همراه power=True معادل AUTO در قرارداد سایر آداپتورهاست؛
        # در HISENSE_AUD مقدار AUTO و FAN یکسان (0x04) است و parse آن را FAN می‌خواند.
        frame = self.adapter.serialize(
            _cool_command(mode=AcMode.OFF, power=True, fan_speed="high")
        )
        self.assertEqual(frame.data[3] & 0x0F, 0x04)
        self.assertEqual(frame.data[2] & 0x03, 0x00)  # فن در AUTO همیشه auto
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.FAN)

    def test_power_off_sets_power_bits_and_heat_default_mode(self):
        frame = self.adapter.serialize(AcCommand(power=False))
        self.assertEqual(frame.data[2] & 0x04, 0x04)
        self.assertEqual(frame.data[3] & 0x0F, 0x00)
        parsed = self.adapter.parse(frame.data)
        self.assertFalse(parsed["power"])
        self.assertTrue(parsed["valid_checksum"])

    def test_fan_speed_bits(self):
        cases = {"auto": 0x00, "low": 0x03, "medium": 0x02, "high": 0x01}
        for name, value in cases.items():
            frame = self.adapter.serialize(_cool_command(fan_speed=name))
            self.assertEqual(frame.data[2] & 0x03, value, name)

    def test_swing_is_ignored(self):
        on_frame = self.adapter.serialize(_cool_command(swing=True))
        off_frame = self.adapter.serialize(_cool_command(swing=False))
        self.assertEqual(on_frame.data, off_frame.data)
        self.assertFalse(self.adapter.parse(on_frame.data)["swing"])

    def test_tampered_byte_breaks_checksum(self):
        frame = bytearray(self.adapter.serialize(_cool_command()).data)
        frame[3] ^= 0xFF
        self.assertFalse(hisense_aud_valid_checksum(bytes(frame)))

    def test_parse_rejects_wrong_length(self):
        with self.assertRaises(ValueError):
            self.adapter.parse(b"\x87\x06\x00")


class TestHisenseRegistry(unittest.TestCase):
    def test_hisense_aud_registered(self):
        self.assertIn("HISENSE_AUD", list_supported_protocols())
        frame = serialize_command("HISENSE_AUD", _cool_command())
        self.assertEqual(frame.protocol, "HISENSE_AUD")
        self.assertIsInstance(get_adapter("HISENSE_AUD"), HisenseAudAdapter)


if __name__ == "__main__":
    unittest.main()
