import json
import unittest
from pathlib import Path

from acsim.canonical import DeviceRecord

ROOT = Path(__file__).resolve().parent.parent
DEVICE_DB_PATH = ROOT / "compatibility" / "device_database.json"
COMPAT_DB_PATH = ROOT / "compatibility" / "compatibility_database.json"

PRIORITY_BRANDS = {"gree", "midea", "carrier", "lg", "samsung", "general gold"}


class TestDeviceDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(DEVICE_DB_PATH, encoding="utf-8") as f:
            cls.payload = json.load(f)
        cls.records = cls.payload["device_records"]

    def test_file_loads_with_records(self):
        self.assertGreaterEqual(len(self.records), 30)
        self.assertIn("metadata", self.payload)

    def test_all_records_pass_canonical_validation(self):
        for raw in self.records:
            record = DeviceRecord.from_dict(raw)
            self.assertTrue(record.manufacturer.strip())
            self.assertTrue(record.exact_model.strip())

    def test_priority_brands_present(self):
        brands = {str(r["manufacturer"]).strip().lower() for r in self.records}
        for brand in PRIORITY_BRANDS:
            self.assertIn(brand, brands, f"missing priority brand: {brand}")

    def test_each_record_has_provenance(self):
        for raw in self.records:
            self.assertTrue(raw.get("source_identity"), f"no source: {raw}")
            self.assertTrue(raw.get("access_date"), f"no access date: {raw}")
            self.assertIn(raw.get("confidence"), ("ASSUMED", "UNKNOWN", "CONFIRMED"))
            self.assertEqual(raw.get("verification_status"), "UNVERIFIED")
            self.assertEqual(raw.get("evidence_level"), "REFERENCE_DATA")

    def test_no_duplicate_brand_model_capacity(self):
        keys = [
            (
                str(r["manufacturer"]).strip().lower(),
                str(r["exact_model"]).strip().lower(),
                r.get("capacity_btu"),
            )
            for r in self.records
        ]
        self.assertEqual(len(keys), len(set(keys)))

    def test_capacity_converts_btu_to_watts(self):
        for raw in self.records:
            if raw.get("capacity_btu") and raw.get("rated_cooling_capacity_w"):
                expected = raw["capacity_btu"] / 3.41214
                self.assertAlmostEqual(
                    raw["rated_cooling_capacity_w"], expected, places=2
                )

    def test_variants_with_same_model_differ_by_capacity(self):
        s4 = [
            r
            for r in self.records
            if r["manufacturer"] == "Gree" and "S4 Matic" in str(r["exact_model"])
        ]
        self.assertGreaterEqual(len(s4), 4)
        capacities = {r["capacity_btu"] for r in s4}
        self.assertEqual(len(capacities), len(s4))


class TestCompatibilityDatabaseStillValid(unittest.TestCase):
    def test_ir_protocols_present_with_sources(self):
        with open(COMPAT_DB_PATH, encoding="utf-8") as f:
            db = json.load(f)
        protocols = db.get("ir_protocols", {})
        self.assertGreaterEqual(len(protocols), 40)
        for name in ("GREE", "CARRIER_AC", "MIDEA", "LG", "SAMSUNG_AC"):
            self.assertIn(name, protocols)
        for name, info in protocols.items():
            self.assertTrue(info.get("source"), f"protocol without source: {name}")

    def test_metadata_sources_have_access_dates(self):
        with open(COMPAT_DB_PATH, encoding="utf-8") as f:
            db = json.load(f)
        for source in db.get("metadata", {}).get("sources", []):
            self.assertTrue(
                source.get("access_date"), f"source without access date: {source}"
            )


if __name__ == "__main__":
    unittest.main()
