"""اسکلت ربات تلگرام برای وضعیت سامانه HORUS AC (فقط کتابخانه استاندارد).

توکن هرگز در کد یا مخزن ثبت نمی‌شود؛ فقط از متغیر محیطی
``TELEGRAM_BOT_TOKEN`` خوانده می‌شود. فهرست شناسه‌های مجاز با
``TELEGRAM_ALLOWED_CHAT_IDS`` (جداشده با کاما) تنظیم می‌شود و اگر
خالی باشد، برای ایمنی در حالت اجرا پاسخ داده نمی‌شود مگر اینکه
مخالف آن صریحاً پیکربندی شده باشد.

این ماژول در وضعیت فعلی فقط فرمان‌های نمایشی /start و /help و
وضعیت ساختگی یا ارائه‌شده توسط فراخواننده (/status) را پاسخ می‌دهد؛
به سخت‌افزار، پایگاه داده یا API ابری وصل نیست و هیچ داده
اندازه‌گیری‌شده‌ای تولید نمی‌کند.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

_TELEGRAM_API_BASE = "https://api.telegram.org"
_HTTP_TIMEOUT_S = 30
_POLL_TIMEOUT_S = 25

_HELP_TEXT = (
    "ربات HORUS AC Energy Management\n"
    "فرمان‌ها:\n"
    "/start — شروع و راهنما\n"
    "/help — نمایش همین راهنما\n"
    "/status — وضعیت فعلی (نمایشی/SIMULATED مگر داده واقعی ارائه شده باشد)\n"
    "این ربات هنوز به سخت‌افزار واقعی وصل نیست."
)


@dataclass(frozen=True)
class BotConfig:
    """پیکربندی ربات از متغیرهای محیطی؛ توکن پیش‌فرض ندارد."""

    token: str | None = None
    allowed_chat_ids: frozenset[int] = frozenset()

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> BotConfig:
        """پیکربندی را از محیط می‌خواند؛ توکن خالی یعنی پیکربندی نشده."""
        env = os.environ if environ is None else environ
        token = (env.get("TELEGRAM_BOT_TOKEN") or "").strip() or None
        raw_ids = (env.get("TELEGRAM_ALLOWED_CHAT_IDS") or "").strip()
        allowed: set[int] = set()
        if raw_ids:
            for part in raw_ids.split(","):
                part = part.strip()
                if not part:
                    continue
                try:
                    allowed.add(int(part))
                except ValueError as exc:
                    raise ValueError(
                        f"شناسه چت نامعتبر در TELEGRAM_ALLOWED_CHAT_IDS: {part!r}"
                    ) from exc
        return cls(token=token, allowed_chat_ids=frozenset(allowed))

    @property
    def is_configured(self) -> bool:
        """آیا توکن و دست‌کم یک چت مجاز تنظیم شده است؟"""
        return self.token is not None and bool(self.allowed_chat_ids)

    def is_allowed(self, chat_id: int | None) -> bool:
        """فقط چت‌های فهرست مجاز پاسخ می‌گیرند."""
        return chat_id is not None and chat_id in self.allowed_chat_ids


def _format_value(value: Any) -> str:
    if value is None:
        return "UNKNOWN"
    if isinstance(value, bool):
        return "روشن" if value else "خاموش"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def format_status_text(state: Mapping[str, Any] | None = None) -> str:
    """متن وضعیت را می‌سازد؛ مقدار غایب UNKNOWN گزارش می‌شود."""
    values: Mapping[str, Any] = state or {}
    lines = [
        "وضعیت HORUS AC",
        f"دمای داخلی: {_format_value(values.get('indoor_temp_c'))} °C",
        f"نقطه تنظیم: {_format_value(values.get('setpoint_c'))} °C",
        f"کولر: {_format_value(values.get('ac_on'))}",
        f"توان لحظه‌ای: {_format_value(values.get('power_w'))} W",
        f"انرژی تجمعی: {_format_value(values.get('energy_kwh'))} kWh",
        f"منبع داده: {values.get('evidence_level') or 'UNKNOWN'}",
        (
            "توجه: بدون ارائه داده واقعی، این مقادیر نمایشی‌اند و "
            "اندازه‌گیری دنیای واقعی محسوب نمی‌شوند."
        ),
    ]
    return "\n".join(lines)


def handle_command(
    text: str,
    *,
    chat_id: int | None = None,
    state: Mapping[str, Any] | None = None,
    config: BotConfig | None = None,
) -> str:
    """فرمان متنی را به پاسخ فارسی تبدیل می‌کند (بدون شبکه)."""
    if config is not None and not config.is_allowed(chat_id):
        return "دسترسی این چت مجاز نیست."
    command = (text or "").strip().split(maxsplit=1)[0].lower()
    if command in {"/start", "/help"}:
        return _HELP_TEXT
    if command == "/status":
        return format_status_text(state)
    return "فرمان شناخته نشد. /help را بفرستید."


def build_send_message_payload(chat_id: int, text: str) -> dict[str, Any]:
    """بدنه درخواست sendMessage تلگرام را می‌سازد."""
    if not isinstance(chat_id, int) or isinstance(chat_id, bool):
        raise TypeError(f"chat_id باید عدد صحیح باشد: {chat_id!r}")
    return {"chat_id": chat_id, "text": text}


def api_method_url(config: BotConfig, method: str) -> str:
    """نشانی متد API تلگرام را می‌سازد؛ توکن نباید در لاگ چاپ شود."""
    if config.token is None:
        raise RuntimeError(
            "توکن ربات تنظیم نشده است؛ TELEGRAM_BOT_TOKEN را در محیط تنظیم کنید."
        )
    return f"{_TELEGRAM_API_BASE}/bot{config.token}/{method}"


def post_json(
    url: str,
    payload: Mapping[str, Any],
    *,
    opener: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """یک درخواست POST JSON به API تلگرام می‌فرستد و پاسخ را برمی‌گرداند."""
    if not url.startswith("https://"):
        raise ValueError("نشانی API باید با https شروع شود.")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(  # noqa: S310
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    open_url = opener or urllib.request.urlopen
    with open_url(request, timeout=_HTTP_TIMEOUT_S) as response:
        body = response.read()
    decoded = json.loads(body.decode("utf-8"))
    if not isinstance(decoded, dict):
        raise TypeError("پاسخ API تلگرام شیء JSON نیست.")
    return decoded


def send_message(
    config: BotConfig,
    chat_id: int,
    text: str,
    *,
    opener: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """پیام متنی به یک چت مجاز می‌فرستد."""
    if not config.is_allowed(chat_id):
        raise PermissionError(f"چت {chat_id} در فهرست مجاز نیست.")
    payload = build_send_message_payload(chat_id, text)
    return post_json(api_method_url(config, "sendMessage"), payload, opener=opener)


def extract_message(update: Mapping[str, Any]) -> tuple[int, str] | None:
    """از یک update تلگرام، (chat_id, text) را استخراج می‌کند."""
    message = update.get("message")
    if not isinstance(message, Mapping):
        return None
    chat = message.get("chat")
    text = message.get("text")
    if not isinstance(chat, Mapping) or not isinstance(text, str):
        return None
    chat_id = chat.get("id")
    if not isinstance(chat_id, int) or isinstance(chat_id, bool):
        return None
    return chat_id, text


def main(argv: list[str] | None = None) -> int:
    """نقطه ورود اسکلت ربات؛ بدون توکن/چت مجاز فقط راهنما چاپ می‌کند."""
    del argv
    config = BotConfig.from_env()
    if not config.is_configured:
        print(
            "ربات تلگرام پیکربندی نشده است.\n"
            "۱) در @BotFather یک ربات بسازید و توکن بگیرید.\n"
            "۲) در محیط ویندوز تنظیم کنید:\n"
            "   $env:TELEGRAM_BOT_TOKEN = '...'\n"
            "   $env:TELEGRAM_ALLOWED_CHAT_IDS = '123456789'\n"
            "۳) شناسه چت خودتان را با ارسال پیام به ربات و خواندن "
            "getUpdates پیدا کنید.\n"
            "توکن را هرگز در کد، گیت یا چت ثبت نکنید.",
            file=sys.stderr,
        )
        return 2
    print(
        "ربات پیکربندی شده است، اما حلقه polling عمداً در اسکلت فعال نیست؛ "
        "برای اتصال واقعی ابتدا ایمنی و منبع داده وضعیت را مشخص کنید.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
