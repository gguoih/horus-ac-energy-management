"""تست آداپتور TCL112AC — بردار known-good از مثال واقعی کتابخانه مرجع.

همه داده‌ها SYNTHETIC (سریالیزاسیون) هستند و اجرای فیزیکی را اثبات نمی‌کنند.
"""

import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import get_adapter, list_supported_protocols, serialize_command
from acsim.ir.tcl import Tcl112AcAdapter, tcl112ac_valid_checksum

# مثال واقعی DecodeRealExample در تست‌های IRremoteESP8266: روشن، Cool، 24C، فن Auto.
LIBRARY_KNOWN_GOOD = bytes.fromhex("23cb260100240307400000008003")
# پیام ویژه quiet از همان کتابخانه (MsgType=2، چک‌سام با آفست 0x0F).
LIBRARY_QUIET_OFF = bytes.fromhex("23cb260200400000000000000065")


def _cool_command(**overrides):
    fields = {
        "mode": AcMode.COOL,
        "temperature_c": 24.0,
        "fan_speed": "auto",
        "swing": False,
        "power": True,
    }
    fields.update(overrides)
    return AcCommand(**fields)


class TestTcl112AcLibraryVectors(unittest.TestCase):
    def setUp(self):
        self.adapter = Tcl112AcAdapter()

    def test_known_good_vector_checksum_and_parse(self):
        self.assertTrue(tcl112ac_valid_checksum(LIBRARY_KNOWN_GOOD))
        parsed = self.adapter.parse(LIBRARY_KNOWN_GOOD)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["valid_header"])
        self.assertTrue(parsed["is_tcl"])
        self.assertEqual(parsed["msg_type"], 0b01)
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["fan_speed"], "auto")
        self.assertEqual(parsed["temperature_c"], 24.0)

    def test_special_message_checksum_offset(self):
        self.assertTrue(tcl112ac_valid_checksum(LIBRARY_QUIET_OFF))

    def test_tampered_byte_breaks_checksum(self):
        tampered = bytearray(LIBRARY_KNOWN_GOOD)
        tampered[7] ^= 0xFF
        self.assertFalse(tcl112ac_valid_checksum(bytes(tampered)))


class TestTcl112AcAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = Tcl112AcAdapter()

    def test_cool_24_auto_reproduces_known_good_frame(self):
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(frame.bits, 112)
        self.assertEqual(len(frame.data), 14)
        self.assertEqual(frame.hex, LIBRARY_KNOWN_GOOD.hex())

    def test_half_degree_temperature(self):
        frame = self.adapter.serialize(_cool_command(temperature_c=24.5))
        self.assertEqual(frame.data[12] & 0x20, 0x20)
        parsed = self.adapter.parse(frame.data)
        self.assertEqual(parsed["temperature_c"], 24.5)
        self.assertTrue(parsed["valid_checksum"])

    def test_temperature_truncates_to_half_degree_steps(self):
        parsed = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=27.4)).data
        )
        self.assertEqual(parsed["temperature_c"], 27.0)

    def test_temperature_clamped_to_16_31(self):
        low = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=10.0)).data
        )
        high = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=40.0)).data
        )
        self.assertEqual(low["temperature_c"], 16.0)
        self.assertEqual(high["temperature_c"], 31.0)

    def test_modes_heat_dry_fan_roundtrip(self):
        for mode in (AcMode.HEAT, AcMode.DRY, AcMode.FAN):
            parsed = self.adapter.parse(
                self.adapter.serialize(_cool_command(mode=mode)).data
            )
            self.assertEqual(parsed["mode"], mode)

    def test_fan_mode_forces_high_fan(self):
        frame = self.adapter.serialize(_cool_command(mode=AcMode.FAN, fan_speed="low"))
        self.assertEqual((frame.data[8] & 0x07), 5)  # kTcl112AcFanHigh
        self.assertEqual(self.adapter.parse(frame.data)["fan_speed"], "high")

    def test_auto_command_parses_back_to_off_with_power(self):
        frame = self.adapter.serialize(
            _cool_command(mode=AcMode.OFF, power=True, fan_speed="high")
        )
        self.assertEqual(frame.data[6] & 0x0F, 8)  # kTcl112AcAuto
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.OFF)

    def test_power_off_clears_power_bit_only(self):
        frame = self.adapter.serialize(_cool_command(power=False))
        self.assertEqual(frame.data[5] & 0x04, 0)
        parsed = self.adapter.parse(frame.data)
        self.assertFalse(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertTrue(parsed["valid_checksum"])

    def test_fan_speed_bits(self):
        cases = {"auto": 0, "lowest": 1, "low": 2, "medium": 3, "high": 5, "max": 5}
        for name, value in cases.items():
            frame = self.adapter.serialize(_cool_command(fan_speed=name))
            self.assertEqual(frame.data[8] & 0x07, value, name)

    def test_swing_on_bits(self):
        on_frame = self.adapter.serialize(_cool_command(swing=True))
        off_frame = self.adapter.serialize(_cool_command(swing=False))
        self.assertEqual((on_frame.data[8] >> 3) & 0x07, 0b111)
        self.assertEqual((off_frame.data[8] >> 3) & 0x07, 0)
        self.assertTrue(self.adapter.parse(on_frame.data)["swing"])
        self.assertFalse(self.adapter.parse(off_frame.data)["swing"])

    def test_parse_rejects_wrong_length(self):
        with self.assertRaises(ValueError):
            self.adapter.parse(b"\x23\xcb\x26")


class TestTclRegistry(unittest.TestCase):
    def test_tcl112ac_registered(self):
        self.assertIn("TCL112AC", list_supported_protocols())
        frame = serialize_command("TCL112AC", _cool_command())
        self.assertEqual(frame.protocol, "TCL112AC")
        self.assertIsInstance(get_adapter("TCL112AC"), Tcl112AcAdapter)


if __name__ == "__main__":
    unittest.main()
