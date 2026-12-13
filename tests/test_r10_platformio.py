"""تست‌های R10: پروژه PlatformIO و فرستنده‌های واقعی فریم‌ور (بدون کامپایل در تست)."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FW_DIR = ROOT / "firmware" / "esp32_ac_node"
SKETCH = FW_DIR / "src" / "ac_node.ino"
INI_PATH = FW_DIR / "platformio.ini"


class TestPlatformIOProject(unittest.TestCase):
    def test_ini_exists_with_two_envs_and_pinned_deps(self):
        ini = INI_PATH.read_text(encoding="utf-8")
        self.assertIn("[env:dht22]", ini)
        self.assertIn("[env:sht31]", ini)
        self.assertIn("espressif32 @", ini)
        self.assertIn("crankyoldgit/IRremoteESP8266 @ 2.9.0", ini)
        self.assertIn("bblanchon/ArduinoJson @", ini)
        self.assertIn("adafruit/DHT sensor library @", ini)
        self.assertIn("adafruit/Adafruit SHT31 Library @", ini)
        self.assertIn("USE_SHT31", ini)
        self.assertIn("USE_DHT22", ini)

    def test_sketch_uses_real_senders_no_stubs(self):
        sketch = SKETCH.read_text(encoding="utf-8")
        for sender in (
            "sendGree(",
            "sendCarrierAC64(",
            "sendMidea(",
            "sendLG(",
            "sendSamsungAC(",
            "sendTcl112Ac(",
            "sendKelon168(",
            "sendHisenseAudRaw",
            "sendRaw(",
        ):
            self.assertIn(sender, sketch)
        self.assertNotIn("pending library signature verification", sketch)
        self.assertNotIn("pending custom sender", sketch)
        # commented-out calls from the stub era must be gone
        self.assertNotIn("// irsend.send", sketch)

    def test_sketch_has_both_sensor_variants_and_wdt_guard(self):
        sketch = SKETCH.read_text(encoding="utf-8")
        self.assertIn("USE_SHT31", sketch)
        self.assertIn("Adafruit_SHT31", sketch)
        self.assertIn("readTemperature", sketch)
        self.assertIn("ESP_ARDUINO_VERSION_MAJOR", sketch)
        self.assertIn("esp_task_wdt_config_t", sketch)


if __name__ == "__main__":
    unittest.main()
