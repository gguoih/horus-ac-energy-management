"""رجیستری آداپتورهای پروتکل IR و کاتالوگ پروتکل‌ها."""

import json
from pathlib import Path

from ..core import AcCommand
from .base import IRAdapter, IRFrame, build_command_record
from .carrier import CarrierAc64Adapter
from .gree import GreeAdapter
from .hisense import HisenseAudAdapter
from .kelon import Kelon168Adapter
from .lg import LgAdapter
from .midea import MideaAdapter
from .samsung import SamsungAcAdapter
from .tcl import Tcl112AcAdapter

_ADAPTERS: dict[str, IRAdapter] = {
    "GREE": GreeAdapter(),
    "CARRIER_AC": CarrierAc64Adapter(),
    "CARRIER_AC64": CarrierAc64Adapter(),
    "LG": LgAdapter(),
    "LG2": LgAdapter(),
    "MIDEA": MideaAdapter(),
    "SAMSUNG_AC": SamsungAcAdapter(),
    "HISENSE_AUD": HisenseAudAdapter(),
    "KELON168": Kelon168Adapter(),
    "TCL112AC": Tcl112AcAdapter(),
}

__all__ = [
    "CarrierAc64Adapter",
    "GreeAdapter",
    "HisenseAudAdapter",
    "IRFrame",
    "Kelon168Adapter",
    "LgAdapter",
    "MideaAdapter",
    "SamsungAcAdapter",
    "Tcl112AcAdapter",
    "build_command_record",
    "get_adapter",
    "list_supported_protocols",
    "load_protocol_catalog",
    "serialize_command",
]


def get_adapter(protocol_name: str) -> IRAdapter:
    key = str(protocol_name).strip().upper()
    adapter = _ADAPTERS.get(key)
    if adapter is None:
        raise ValueError(
            f"پروتکل IR پشتیبانی‌شده نیست: {protocol_name}. "
            f"پروتکل‌های موجود: {sorted(set(_ADAPTERS.keys()))}"
        )
    return adapter


def list_supported_protocols() -> list[str]:
    return sorted(
        {adapter.protocol_name for adapter in _ADAPTERS.values()} | {"CARRIER_AC64"}
    )


def serialize_command(protocol_name: str, command: AcCommand) -> IRFrame:
    adapter = get_adapter(protocol_name)
    return adapter.serialize(command)


def load_protocol_catalog(
    db_path: str | Path | None = None,
) -> dict[str, dict]:
    """خواندن کاتالوگ پروتکل‌های IR از compatibility_database.json."""
    if db_path is None:
        db_path = (
            Path(__file__).resolve().parents[2]
            / "compatibility"
            / "compatibility_database.json"
        )
    path = Path(db_path)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return dict(data.get("ir_protocols", {}))
