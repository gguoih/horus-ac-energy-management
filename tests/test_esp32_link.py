"""تست پل ESP32 (acsim/esp32_link.py).

همه خطوط ورودی نمونه‌های مصنوعی (SYNTHETIC) هستند که با قالب
مستند ESP32_PROTOCOL.md ساخته شده‌اند؛ هیچ داده سخت‌افزاری واقعی
در این تست‌ها استفاده نمی‌شود.
"""

import json
import unittest

from acsim.canonical import EvidenceLevel
from acsim.core import AcCommand, AcMode
from acsim.esp32_link import (
    build_ir_command_payload,
    parse_telemetry_line,
    parse_telemetry_stream,
    serialize_link_command,
)
from acsim.ir import IRFrame

TS = "2026-12-09T21:00:00+00:00"


class TestParseTelemetryLine(unittest.TestCase):
    def test_valid_telemetry(self):
        line = '{"temp_c":27.4,"rh_pct":38.2,"compressor_on":true,"safe_mode":false}'
        measurement = parse_telemetry_line(
            line, timestamp=TS, evidence_level=EvidenceLevel.SYNTHETIC
        )
        self.assertIsNotNone(measurement)
        self.assertEqual(measurement.timestamp, TS)
        self.assertEqual(measurement.indoor_temp_c, 27.4)
        self.assertEqual(measurement.indoor_rh_pct, 38.2)
        self.assertIsNone(measurement.active_power_w)
        self.assertEqual(measurement.evidence_level, EvidenceLevel.SYNTHETIC)
        # firmware field names: compressor_on -> ac_on, safe_mode=false -> ok
        self.assertTrue(measurement.ac_on)
        self.assertEqual(measurement.connection_status, "ok")

    def test_null_values_allowed(self):
        line = '{"temp_c":null,"rh_pct":null,"compressor_on":false,"safe_mode":true}'
        measurement = parse_telemetry_line(line, timestamp=TS)
        self.assertIsNotNone(measurement)
        self.assertIsNone(measurement.indoor_temp_c)
        self.assertIsNone(measurement.indoor_rh_pct)
        self.assertFalse(measurement.ac_on)
        self.assertEqual(measurement.connection_status, "safe_mode")

    def test_power_field_mapped(self):
        line = '{"temp_c":26.0,"power_w":1450}'
        measurement = parse_telemetry_line(line, timestamp=TS)
        self.assertEqual(measurement.active_power_w, 1450.0)

    def test_ack_and_error_lines_return_none(self):
        self.assertIsNone(parse_telemetry_line('{"ok":true}', timestamp=TS))
        self.assertIsNone(parse_telemetry_line('{"error":"SAFE_MODE"}', timestamp=TS))

    def test_empty_line_returns_none(self):
        self.assertIsNone(parse_telemetry_line("   ", timestamp=TS))

    def test_invalid_json_raises(self):
        with self.assertRaises(ValueError):
            parse_telemetry_line("{not json", timestamp=TS)

    def test_non_object_raises(self):
        with self.assertRaises(TypeError):
            parse_telemetry_line("[1,2,3]", timestamp=TS)

    def test_unknown_payload_raises(self):
        with self.assertRaises(ValueError):
            parse_telemetry_line('{"foo":1}', timestamp=TS)

    def test_non_numeric_value_raises(self):
        with self.assertRaises(TypeError):
            parse_telemetry_line('{"temp_c":"hot"}', timestamp=TS)

    def test_bool_value_rejected(self):
        with self.assertRaises(TypeError):
            parse_telemetry_line('{"temp_c":true}', timestamp=TS)

    def test_out_of_range_propagates(self):
        with self.assertRaises(ValueError):
            parse_telemetry_line('{"rh_pct":150}', timestamp=TS)

    def test_optional_energy_and_status_fields(self):
        line = (
            '{"temp_c":26.0,"power_w":1200,"energy_wh":300.5,'
            '"energy_kwh":12.75,"device_id":"node-01","ac_on":true,'
            '"status":"ok"}'
        )
        measurement = parse_telemetry_line(
            line, timestamp=TS, evidence_level=EvidenceLevel.SYNTHETIC
        )
        self.assertIsNotNone(measurement)
        self.assertEqual(measurement.interval_energy_wh, 300.5)
        self.assertEqual(measurement.cumulative_energy_kwh, 12.75)
        self.assertEqual(measurement.device_id, "node-01")
        self.assertTrue(measurement.ac_on)
        self.assertEqual(measurement.connection_status, "ok")

    def test_optional_fields_absent_default_none(self):
        measurement = parse_telemetry_line('{"temp_c":26.0}', timestamp=TS)
        self.assertIsNotNone(measurement)
        self.assertIsNone(measurement.interval_energy_wh)
        self.assertIsNone(measurement.cumulative_energy_kwh)
        self.assertIsNone(measurement.device_id)
        self.assertIsNone(measurement.ac_on)
        self.assertIsNone(measurement.connection_status)

    def test_bad_optional_types_rejected(self):
        with self.assertRaises(TypeError):
            parse_telemetry_line('{"temp_c":26.0,"energy_kwh":"lots"}', timestamp=TS)
        with self.assertRaises(TypeError):
            parse_telemetry_line('{"temp_c":26.0,"ac_on":"yes"}', timestamp=TS)
        with self.assertRaises(TypeError):
            parse_telemetry_line('{"temp_c":26.0,"status":42}', timestamp=TS)

    def test_negative_energy_rejected(self):
        with self.assertRaises(ValueError):
            parse_telemetry_line('{"temp_c":26.0,"energy_kwh":-1}', timestamp=TS)


class TestParseTelemetryStream(unittest.TestCase):
    def test_stream_collects_measurements_and_errors(self):
        lines = [
            '{"temp_c":27.0,"rh_pct":40.0}',
            '{"ok":true}',
            "garbage",
            '{"temp_c":28.0,"rh_pct":41.0}',
            "",
        ]
        measurements, errors = parse_telemetry_stream(
            lines, evidence_level=EvidenceLevel.SYNTHETIC
        )
        self.assertEqual(len(measurements), 2)
        self.assertEqual(measurements[0].indoor_temp_c, 27.0)
        self.assertEqual(len(errors), 1)
        self.assertIn("خط 3", errors[0])


class TestBuildIrCommandPayload(unittest.TestCase):
    def test_payload_shape(self):
        frame = IRFrame(
            protocol="GREE", data=bytes.fromhex("09096050002000e0"), bits=64
        )
        payload = build_ir_command_payload(
            frame, power=True, mode="cool", setpoint_c=25, fan="auto"
        )
        self.assertEqual(payload["cmd"], "send_ir")
        self.assertEqual(payload["protocol"], "GREE")
        self.assertEqual(payload["raw_hex"], "09096050002000e0")
        self.assertEqual(payload["carrier_khz"], 38)
        self.assertEqual(payload["mode"], "COOL")
        self.assertEqual(payload["fan"], "AUTO")
        json.dumps(payload)

    def test_setpoint_range_validated(self):
        frame = IRFrame(protocol="GREE", data=b"\x00" * 8, bits=64)
        with self.assertRaises(ValueError):
            build_ir_command_payload(
                frame, power=True, mode="COOL", setpoint_c=35, fan="AUTO"
            )

    def test_serialize_link_command_end_to_end(self):
        command = AcCommand(
            mode=AcMode.COOL, temperature_c=25.0, fan_speed="auto", power=True
        )
        payload = serialize_link_command("GREE", command)
        self.assertEqual(payload["protocol"], "GREE")
        self.assertEqual(payload["raw_hex"], "09096050002000e0")
        self.assertEqual(payload["setpoint_c"], 25)
        self.assertTrue(payload["power"])

    def test_serialize_unknown_protocol_raises(self):
        command = AcCommand(mode=AcMode.COOL, temperature_c=25.0, power=True)
        with self.assertRaises(ValueError):
            serialize_link_command("NOPE", command)


if __name__ == "__main__":
    unittest.main()
