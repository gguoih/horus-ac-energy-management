"""تست قرارداد میان فریم‌ور ESP32 و رجیستری IR پایتون.

این تست فقط وجود رشته‌های قرارداد را بررسی می‌کند؛ فریم‌ور در این
محیط کامپایل یا روی سخت‌افزار اجرا نمی‌شود.
"""

import unittest
from pathlib import Path

from acsim.ir import list_supported_protocols

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "firmware" / "esp32_ac_node" / "src" / "ac_node.ino"


class TestFirmwareContract(unittest.TestCase):
    def test_sketch_handles_every_serialized_protocol(self):
        sketch = SKETCH.read_text(encoding="utf-8")
        for protocol in list_supported_protocols():
            self.assertIn(f'"{protocol}"', sketch)

    def test_sketch_enforces_protection_and_safety_band(self):
        sketch = SKETCH.read_text(encoding="utf-8")
        for token in (
            "MIN_ON_SEC",
            "MIN_OFF_SEC",
            "MAX_INDOOR_TEMP_C",
            "MIN_INDOOR_TEMP_C",
            "SAFE_MODE",
            "COMPRESSOR_PROTECTION",
        ):
            self.assertIn(token, sketch)

    def test_hardware_documents_exist(self):
        for doc in (
            "docs/HARDWARE_ARCHITECTURE.md",
            "docs/SAFETY_REQUIREMENTS.md",
            "docs/ESP32_PROTOCOL.md",
        ):
            self.assertTrue((ROOT / doc).is_file(), doc)


if __name__ == "__main__":
    unittest.main()
