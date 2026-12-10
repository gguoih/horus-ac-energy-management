import unittest

from acsim.canonical import (
    ControlCommandRecord,
    DataConfidence,
    DeviceRecord,
    EvidenceLevel,
    SensorMeasurement,
    SimulationScenario,
    find_duplicate_devices,
    room_from_config,
    validate_device_dict,
)
from acsim.core import AcCommand, AcMode, AcType


def _valid_device_dict(**overrides):
    data = {
        "manufacturer": "Gree",
        "model": "GWH12QC-K3NNB8B",
        "ac_type": "inverter",
        "rated_cooling_capacity_w": 3517.0,
        "rated_input_power_w": 1100.0,
        "capacity_btu": 12000,
        "voltage_v": 220.0,
        "frequency_hz": 50.0,
        "confidence": "ASSUMED",
        "evidence_level": "USER_PROVIDED",
    }
    data.update(overrides)
    return data


class TestDeviceRecord(unittest.TestCase):
    def test_valid_device_passes_validation(self):
        self.assertEqual(validate_device_dict(_valid_device_dict()), [])

    def test_missing_model_is_reported_in_persian(self):
        errors = validate_device_dict(_valid_device_dict(model=""))
        self.assertTrue(any("مدل" in e for e in errors))

    def test_missing_manufacturer_is_reported_in_persian(self):
        errors = validate_device_dict(_valid_device_dict(manufacturer=""))
        self.assertTrue(any("برند" in e for e in errors))

    def test_input_power_above_cooling_rejected(self):
        errors = validate_device_dict(
            _valid_device_dict(
                rated_input_power_w=5000.0, rated_cooling_capacity_w=3517.0
            )
        )
        self.assertTrue(errors)
        with self.assertRaises(ValueError):
            DeviceRecord.from_dict(
                _valid_device_dict(
                    rated_input_power_w=5000.0, rated_cooling_capacity_w=3517.0
                )
            )

    def test_invalid_voltage_rejected_in_persian(self):
        errors = validate_device_dict(_valid_device_dict(voltage_v=400.0))
        self.assertTrue(any("ولتاژ" in e for e in errors))

    def test_invalid_frequency_rejected_in_persian(self):
        errors = validate_device_dict(_valid_device_dict(frequency_hz=120.0))
        self.assertTrue(any("فرکانس" in e for e in errors))

    def test_invalid_ac_type_rejected(self):
        errors = validate_device_dict(_valid_device_dict(ac_type="rotary"))
        self.assertTrue(errors)

    def test_roundtrip_preserves_fields(self):
        record = DeviceRecord.from_dict(_valid_device_dict())
        restored = DeviceRecord.from_dict(record.to_dict())
        self.assertEqual(record.dedup_key, restored.dedup_key)
        self.assertEqual(
            record.rated_cooling_capacity_w, restored.rated_cooling_capacity_w
        )
        self.assertEqual(record.ac_type, AcType.INVERTER)
        self.assertEqual(record.evidence_level, EvidenceLevel.USER_PROVIDED)

    def test_cop_and_derived_capacity(self):
        record = DeviceRecord.from_dict(_valid_device_dict())
        self.assertAlmostEqual(record.cop, 3517.0 / 1100.0)
        self.assertEqual(record.capacity_btu_h, 12000)
        self.assertAlmostEqual(record.derived_capacity_w(), 3517.0)

    def test_btu_only_derives_watts(self):
        data = _valid_device_dict(rated_cooling_capacity_w=None)
        record = DeviceRecord.from_dict(data)
        self.assertAlmostEqual(record.derived_capacity_w(), 12000 / 3.41214, places=3)

    def test_provenance_fields_roundtrip(self):
        data = _valid_device_dict(
            source_url="https://example.com/spec",
            source_identity="iran-duct.com",
            access_date="2026-12-09",
            confidence="CONFIRMED",
        )
        record = DeviceRecord.from_dict(data)
        self.assertEqual(record.source_url, "https://example.com/spec")
        self.assertEqual(record.source_identity, "iran-duct.com")
        self.assertEqual(record.access_date, "2026-12-09")
        self.assertEqual(record.confidence, DataConfidence.CONFIRMED)
        restored = DeviceRecord.from_dict(record.to_dict())
        self.assertEqual(restored.source_url, record.source_url)


class TestDuplicateDetection(unittest.TestCase):
    def test_duplicate_manufacturer_model_detected_case_insensitive(self):
        first = _valid_device_dict()
        second = _valid_device_dict(manufacturer="gree", model="gwh12qc-k3nnb8b")
        duplicates = find_duplicate_devices([first, second])
        self.assertEqual(len(duplicates), 1)

    def test_distinct_models_not_flagged(self):
        first = _valid_device_dict()
        second = _valid_device_dict(model="GWH18ATC")
        self.assertEqual(find_duplicate_devices([first, second]), [])

    def test_similar_models_are_distinct_records(self):
        first = _valid_device_dict(model="GWH12QC-K3NNB8B")
        second = _valid_device_dict(model="GWH12QC-K3NNB8C")
        self.assertEqual(find_duplicate_devices([first, second]), [])


class TestSensorMeasurement(unittest.TestCase):
    def test_valid_measurement(self):
        measurement = SensorMeasurement(
            timestamp="2026-07-01T12:00:00",
            indoor_temp_c=26.5,
            indoor_rh_pct=45.0,
            active_power_w=1200.0,
        )
        self.assertEqual(measurement.evidence_level, EvidenceLevel.REAL_MEASURED)

    def test_humidity_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            SensorMeasurement(timestamp="2026-07-01T12:00:00", indoor_rh_pct=150.0)

    def test_negative_power_rejected(self):
        with self.assertRaises(ValueError):
            SensorMeasurement(timestamp="2026-07-01T12:00:00", active_power_w=-10.0)


class TestSimulationScenario(unittest.TestCase):
    def test_roundtrip_preserves_config(self):
        scenario = SimulationScenario(
            name="kashan_july",
            config={"simulation": {"duration_hours": 24}},
            device_key=("Gree", "GWH12QC-K3NNB8B"),
            created_at="2026-12-09T10:00:00",
        )
        restored = SimulationScenario.from_dict(scenario.to_dict())
        self.assertEqual(restored.name, "kashan_july")
        self.assertEqual(restored.config, scenario.config)
        self.assertEqual(restored.device_key, ("Gree", "GWH12QC-K3NNB8B"))


class TestControlCommandRecord(unittest.TestCase):
    def test_transmission_alone_is_not_physical_confirmation(self):
        record = ControlCommandRecord(
            timestamp="2026-07-01T12:00:00",
            protocol="GREE",
            requested=AcCommand(mode=AcMode.COOL, temperature_c=25.0, power=True),
            transmitted_hex="A1B2",
            transmission_ok=True,
        )
        self.assertFalse(record.physically_confirmed)


class TestRoomFromConfig(unittest.TestCase):
    def test_defaults_applied(self):
        room = room_from_config({})
        self.assertEqual(room.length_m, 4.0)
        self.assertEqual(room.occupants, 2)

    def test_values_taken_from_config(self):
        room = room_from_config({"length_m": 6.0, "occupants": 4})
        self.assertEqual(room.length_m, 6.0)
        self.assertEqual(room.occupants, 4)


if __name__ == "__main__":
    unittest.main()
