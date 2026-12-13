"""پریست دستگاه از دیتابیس سازگاری — نگاشت رکورد واقعی به فیلدهای LabState.

فیلدهای null در دیتابیس هرگز حدس زده نمی‌شوند؛ در خروجی `unknowns` صریح
برمی‌گردند تا UI آن‌ها را UNKNOWN نشان دهد (قاعده شواهد پروژه).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_DB = _REPO_ROOT / "compatibility" / "device_database.json"


def load_device_records(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    path = Path(db_path) if db_path is not None else _DEFAULT_DB
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("device_records", []) if isinstance(data, dict) else data
    return [r for r in records if isinstance(r, dict)]


def preset_id(record: dict[str, Any]) -> str:
    return "|".join(
        [
            str(record.get("manufacturer", "")),
            str(record.get("exact_model") or record.get("model", "")),
            str(record.get("capacity_btu", "")),
        ]
    )


def preset_label(record: dict[str, Any]) -> str:
    model = record.get("exact_model") or record.get("model", "?")
    btu = record.get("capacity_btu")
    btu_text = f" ـ {btu:g} BTU/h" if isinstance(btu, (int, float)) else ""
    return f"{record.get('manufacturer', '?')} {model}{btu_text}"


def find_record(records: list[dict[str, Any]], pid: str) -> dict[str, Any] | None:
    for record in records:
        if preset_id(record) == pid:
            return record
    return None


def preset_updates(record: dict[str, Any]) -> dict[str, Any]:
    """فیلدهای LabState قابل پر از رکورد + فهرست UNKNOWNها (بدون حدس)."""
    updates: dict[str, Any] = {"device_preset_id": preset_id(record)}
    unknowns: list[str] = []
    capacity = record.get("rated_cooling_capacity_w")
    if isinstance(capacity, (int, float)) and capacity > 0:
        updates["cooling_capacity_w"] = float(capacity)
    else:
        unknowns.append("cooling_capacity_w")
    input_power = record.get("rated_input_power_w")
    if isinstance(input_power, (int, float)) and input_power > 0:
        updates["input_power_w"] = float(input_power)
        updates["power_unknown"] = False
    else:
        unknowns.append("input_power_w")
        updates["power_unknown"] = True
    voltage = record.get("voltage_v")
    if isinstance(voltage, (int, float)) and voltage > 0:
        updates["supply_voltage_v"] = float(voltage)
    ac_type = str(record.get("ac_type", "")).lower()
    if ac_type in ("fixed_speed", "inverter"):
        updates["ac_kind"] = ac_type
    else:
        unknowns.append("ac_kind")
    updates["unknowns"] = unknowns
    return updates


__all__ = [
    "find_record",
    "load_device_records",
    "preset_id",
    "preset_label",
    "preset_updates",
]
