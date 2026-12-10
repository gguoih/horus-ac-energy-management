# ruff: noqa: S101
"""تست‌های اسکلت ربات تلگرام؛ هیچ شبکه یا توکن واقعی استفاده نمی‌شود."""

from __future__ import annotations

from typing import Self

import pytest

from acsim.telegram_bot import (
    BotConfig,
    api_method_url,
    build_send_message_payload,
    extract_message,
    format_status_text,
    handle_command,
    send_message,
)

_SAMPLE = "sample"


def test_config_from_env_without_token_is_unconfigured() -> None:
    config = BotConfig.from_env({})
    assert config.token is None
    assert config.is_configured is False
    assert config.is_allowed(123) is False


def test_config_from_env_parses_allowed_ids() -> None:
    config = BotConfig.from_env(
        {
            "TELEGRAM_BOT_TOKEN": "test-token",
            "TELEGRAM_ALLOWED_CHAT_IDS": "123, 456,,789",
        }
    )
    assert config.is_configured is True
    assert config.is_allowed(456) is True
    assert config.is_allowed(999) is False


def test_config_rejects_invalid_chat_id() -> None:
    with pytest.raises(ValueError, match="شناسه چت نامعتبر"):
        BotConfig.from_env({"TELEGRAM_ALLOWED_CHAT_IDS": "abc"})


def test_handle_commands() -> None:
    assert "/help" in handle_command("/start")
    assert "دمای داخلی" in handle_command("/status", state={"indoor_temp_c": 25.5})
    assert "شناخته نشد" in handle_command("/unknown")


def test_handle_command_blocks_unallowed_chat() -> None:
    config = BotConfig(token=_SAMPLE, allowed_chat_ids=frozenset({1}))
    assert (
        handle_command("/help", chat_id=2, config=config) == "دسترسی این چت مجاز نیست."
    )
    assert "/help" in handle_command("/help", chat_id=1, config=config)


def test_format_status_unknown_fields() -> None:
    text = format_status_text({})
    assert "UNKNOWN" in text
    assert "25.000" in format_status_text({"indoor_temp_c": 25.0})


def test_build_payload_rejects_bool_chat_id() -> None:
    with pytest.raises(TypeError):
        build_send_message_payload(True, "hi")  # type: ignore[arg-type]
    assert build_send_message_payload(7, "hi") == {"chat_id": 7, "text": "hi"}


def test_api_url_requires_token() -> None:
    with pytest.raises(RuntimeError, match="توکن"):
        api_method_url(BotConfig(), "sendMessage")
    url = api_method_url(BotConfig(token=_SAMPLE), "sendMessage")
    assert url.endswith(f"/bot{_SAMPLE}/sendMessage")


def test_extract_message() -> None:
    update = {"message": {"chat": {"id": 42}, "text": "/status"}}
    assert extract_message(update) == (42, "/status")
    assert extract_message({"message": {"chat": {"id": "42"}, "text": "x"}}) is None
    assert extract_message({}) is None


def test_send_message_uses_injected_opener() -> None:
    import io
    import json

    captured: dict[str, object] = {}

    class FakeResponse:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return io.BytesIO(json.dumps({"ok": True}).encode()).read()

    def fake_opener(request: object, timeout: int) -> FakeResponse:
        captured["timeout"] = timeout
        captured["url"] = request.get_full_url()  # type: ignore[attr-defined]
        captured["data"] = json.loads(request.data.decode("utf-8"))  # type: ignore[attr-defined]
        return FakeResponse()

    config = BotConfig(token=_SAMPLE, allowed_chat_ids=frozenset({7}))
    result = send_message(config, 7, "سلام", opener=fake_opener)
    assert result == {"ok": True}
    assert captured["data"] == {"chat_id": 7, "text": "سلام"}


def test_send_message_blocks_unallowed_chat() -> None:
    config = BotConfig(token=_SAMPLE, allowed_chat_ids=frozenset({7}))
    with pytest.raises(PermissionError):
        send_message(config, 8, "hi")
