"""چارچوب آداپتورهای IR — IR adapter framework.

سریالیزاسیون فرمان‌ها به فریم‌های پروتکل‌های واقعی IR بر اساس مشخصات
کتابخانه متن‌باز IRremoteESP8266 (تحت مجوز LGPL-2.1):

- GREE: ir_Gree.h/cpp — checksum از نوع Kelvinator block checksum
- CARRIER_AC64: ir_Carrier.h/cpp — checksum جمع نیم‌بایت‌های بالایی
- MIDEA: ir_Midea.h/cpp — checksum با بیت‌های معکوس
- LG: ir_LG.h/cpp — فریم ۲۸ بیتی، checksum جمع نیم‌بایت‌های بیت‌های ۴–۱۹
- SAMSUNG_AC: ir_Samsung.h/cpp — فریم ۱۴ بایتی دو سکشنه، checksum شمارش بیت‌ها
- HISENSE_AUD: مشخصات رفتاری ToniA/arduino-heatpumpir (GPLv2، فقط واقعیت پروتکل) — فریم ۱۴ بایتی، checksum با XOR بایت‌های ۲ تا ۱۲
- TCL112AC: ir_Tcl.h/cpp — فریم عادی ۱۴ بایتی، checksum جمع بایت‌ها

⚠️ سریالیزاسیون به‌تنهایی ارسال IR نیست. ارسال واقعی نیازمند سخت‌افزار
فرستنده IR (ESP32) است و اجرای فیزیکی فرمان فقط با اندازه‌گیری مستقل
قابل تأیید است (به ControlCommandRecord در acsim.canonical مراجعه کنید).
"""

from dataclasses import dataclass
from typing import Protocol

from ..canonical import ControlCommandRecord
from ..core import AcCommand, AcMode, AcStatus


@dataclass
class IRFrame:
    """یک فریم سریالیزه‌شده پروتکل IR آماده ارسال."""

    protocol: str
    data: bytes
    bits: int
    carrier_khz: int = 38

    @property
    def hex(self) -> str:
        return self.data.hex()


class IRAdapter(Protocol):
    """قرارداد ساختاری همه آداپتورهای پروتکل IR."""

    protocol_name: str

    def serialize(self, command: AcCommand) -> IRFrame:
        """سریالایز فرمان به فریم پروتکل."""
        ...


def reverse_bits(value: int, bits: int) -> int:
    """معکوس کردن ترتیب بیت‌های یک مقدار با عرض مشخص."""
    result = 0
    for _ in range(bits):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result


def kelvinator_block_checksum(data: bytes) -> int:
    """چک‌سام بلوکی Kelvinator/Gree: شروع از ۱۰، جمع نیم‌بایت‌های پایین
    ۴ بایت اول و نیم‌بایت‌های بالای بایت‌های بعدی (به‌جز بایت آخر)، پیمانه ۱۶.
    """
    total = 10
    length = len(data)
    for i in range(min(4, length - 1)):
        total += data[i] & 0x0F
    for i in range(4, length - 1):
        total += (data[i] >> 4) & 0x0F
    return total & 0x0F


def kelvinator_valid_checksum(data: bytes) -> bool:
    if len(data) < 1:
        return False
    stored = (data[-1] >> 4) & 0x0F
    return stored == kelvinator_block_checksum(data)


def map_fan_speed(fan_speed: str, mapping: dict[str, int]) -> int:
    return mapping.get(str(fan_speed).strip().lower(), mapping["auto"])


def build_command_record(
    protocol_name: str,
    command: AcCommand,
    frame: IRFrame,
    timestamp: str,
) -> ControlCommandRecord:
    """ساخت رکورد فرمان کانونیکال: حالت خواسته‌شده، فریم ارسال‌شده و
    حالت فرض‌شده جدا از حالت اندازه‌گیری‌شده فیزیکی نگهداری می‌شوند.
    سریالیزاسیون موفق، تأیید اجرای فیزیکی نیست.
    """
    return ControlCommandRecord(
        timestamp=timestamp,
        protocol=protocol_name,
        requested=command,
        transmitted_hex=frame.hex,
        assumed_state=AcStatus(
            power_on=bool(command.power and command.mode != AcMode.OFF),
            mode=command.mode,
            setpoint_c=command.temperature_c,
        ),
        measured_state=None,
        transmission_ok=False,
        error=None,
    )
