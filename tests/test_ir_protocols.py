import unittest

from acsim.core import AcCommand, AcMode
from acsim.ir import (
    build_command_record,
    get_adapter,
    list_supported_protocols,
    load_protocol_catalog,
    serialize_command,
)
from acsim.ir.carrier import CARRIER_RESET_RAW, carrier_valid_checksum
from acsim.ir.gree import GreeAdapter
from acsim.ir.midea import MIDEA_RESET_RAW, midea_valid_checksum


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


class TestLibraryResetChecksums(unittest.TestCase):
    def test_midea_reset_state_checksum_valid(self):
        self.assertTrue(midea_valid_checksum(MIDEA_RESET_RAW))

    def test_carrier_reset_state_checksum_valid(self):
        self.assertTrue(carrier_valid_checksum(CARRIER_RESET_RAW))


class TestGreeAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = GreeAdapter()

    def test_cool_roundtrip(self):
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(len(frame.data), 8)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["temperature_c"], 25)

    def test_dry_mode_locks_fan_to_low(self):
        frame = self.adapter.serialize(_cool_command(mode=AcMode.DRY, fan_speed="high"))
        parsed = self.adapter.parse(frame.data)
        self.assertEqual(parsed["mode"], AcMode.DRY)
        self.assertEqual(parsed["fan_speed"], "low")

    def test_temperature_clamped_to_range(self):
        low = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=10.0)).data
        )
        high = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=35.0)).data
        )
        self.assertEqual(low["temperature_c"], 16)
        self.assertEqual(high["temperature_c"], 30)

    def test_power_off_frame(self):
        frame = self.adapter.serialize(AcCommand(mode=AcMode.COOL, power=False))
        self.assertFalse(self.adapter.parse(frame.data)["power"])


class TestCarrierAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = get_adapter("CARRIER_AC")

    def test_cool_roundtrip_and_checksum(self):
        frame = self.adapter.serialize(_cool_command(fan_speed="medium", swing=True))
        self.assertEqual(len(frame.data), 8)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["fan_speed"], "medium")
        self.assertTrue(parsed["swing"])
        self.assertEqual(parsed["temperature_c"], 25)

    def test_temperature_clamped(self):
        parsed = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=40.0)).data
        )
        self.assertEqual(parsed["temperature_c"], 30)

    def test_heat_mode(self):
        parsed = self.adapter.parse(
            self.adapter.serialize(
                _cool_command(mode=AcMode.HEAT, temperature_c=22.0)
            ).data
        )
        self.assertEqual(parsed["mode"], AcMode.HEAT)
        self.assertEqual(parsed["temperature_c"], 22)


class TestMideaAdapter(unittest.TestCase):
    def setUp(self):
        self.adapter = get_adapter("MIDEA")

    def test_cool_roundtrip_and_checksum(self):
        frame = self.adapter.serialize(_cool_command())
        self.assertEqual(len(frame.data), 6)
        parsed = self.adapter.parse(frame.data)
        self.assertTrue(parsed["valid_checksum"])
        self.assertTrue(parsed["power"])
        self.assertEqual(parsed["mode"], AcMode.COOL)
        self.assertEqual(parsed["temperature_c"], 25)

    def test_temperature_clamped_to_17_30(self):
        low = self.adapter.parse(
            self.adapter.serialize(_cool_command(temperature_c=10.0)).data
        )
        self.assertEqual(low["temperature_c"], 17)

    def test_power_off(self):
        parsed = self.adapter.parse(self.adapter.serialize(AcCommand(power=False)).data)
        self.assertFalse(parsed["power"])


class TestRegistryAndRecords(unittest.TestCase):
    def test_supported_protocols(self):
        supported = list_supported_protocols()
        for name in ("GREE", "CARRIER_AC", "MIDEA"):
            self.assertIn(name, supported)

    def test_unsupported_protocol_raises(self):
        with self.assertRaises(ValueError):
            serialize_command("DAIKIN_FAKE", _cool_command())

    def test_catalog_loads_from_database(self):
        catalog = load_protocol_catalog()
        self.assertGreaterEqual(len(catalog), 40)
        for name in ("GREE", "CARRIER_AC", "MIDEA"):
            self.assertIn(name, catalog)
            self.assertTrue(catalog[name].get("source"))

    def test_command_record_separates_transmission_from_measurement(self):
        adapter = get_adapter("GREE")
        command = _cool_command()
        frame = adapter.serialize(command)
        record = build_command_record("GREE", command, frame, "2026-07-01T12:00:00")
        self.assertEqual(record.transmitted_hex, frame.hex)
        self.assertFalse(record.transmission_ok)
        self.assertIsNone(record.measured_state)
        self.assertFalse(record.physically_confirmed)
        self.assertIsNotNone(record.assumed_state)
        self.assertTrue(record.assumed_state.power_on)


if __name__ == "__main__":
    unittest.main()
