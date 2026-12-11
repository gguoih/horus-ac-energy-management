"""سیستم گزارش اجرای زنده پروژه (Live Execution Report).

این ماژول فقط وضعیت **توسعه نرم‌افزار** را ثبت می‌کند؛ لاگ توسعه،
اندازه‌گیری فیزیکی نیست و هرگز نباید به‌عنوان داده حسگر واقعی تفسیر شود.

فایل‌های خروجی در ریشه پروژه:
- ``LIVE_EXECUTION_REPORT.md`` — گزارش انسانی
- ``execution_status.json`` — وضعیت فعلی ماشین‌خوان
- ``activity_log.jsonl`` — رویدادهای پی‌درپی (هر خط یک JSON)
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = PROJECT_ROOT / "LIVE_EXECUTION_REPORT.md"
STATUS_JSON = PROJECT_ROOT / "execution_status.json"
LOG_JSONL = PROJECT_ROOT / "activity_log.jsonl"

STATUS_KEYS = (
    "current_phase",
    "overall_percent",
    "simulation_state",
    "last_update",
    "active_data_source",
    "model_confidence",
    "warnings",
    "errors",
    "blockers",
)


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resolve(root: Path | None) -> Path:
    return Path(root) if root is not None else PROJECT_ROOT


def log_event(
    phase: str,
    task: str,
    result: str,
    *,
    files_changed: list[str] | None = None,
    tests_passed: int | None = None,
    tests_failed: int | None = None,
    remaining_issues: str = "",
    next_action: str = "",
    blocker: str = "",
    percent: float | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    """یک رویداد توسعه را در activity_log.jsonl ثبت و رکورد را برمی‌گرداند."""
    if not str(phase).strip():
        raise ValueError("phase نباید خالی باشد.")
    if not str(task).strip():
        raise ValueError("task نباید خالی باشد.")
    if not str(result).strip():
        raise ValueError("result نباید خالی باشد.")
    if percent is not None and not (0.0 <= float(percent) <= 100.0):
        raise ValueError("percent باید بین ۰ تا ۱۰۰ باشد.")
    record: dict[str, Any] = {
        "timestamp": _now_iso(),
        "phase": str(phase),
        "task": str(task),
        "result": str(result),
        "files_changed": list(files_changed or []),
        "tests_passed": tests_passed,
        "tests_failed": tests_failed,
        "remaining_issues": remaining_issues,
        "next_action": next_action,
        "blocker": blocker,
        "percent": percent,
    }
    log_path = _resolve(root) / "activity_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read_events(
    root: Path | None = None, limit: int | None = None
) -> list[dict[str, Any]]:
    """خواندن رویدادهای ثبت‌شده؛ خطوط نامعتبر نادیده گرفته می‌شوند."""
    log_path = _resolve(root) / "activity_log.jsonl"
    if not log_path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)
    if limit is not None and limit >= 0:
        return events[-limit:] if limit else []
    return events


def write_status(status: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    """نوشتن اتمیک execution_status.json (نوشتن در فایل موقت + جایگزینی)."""
    merged = dict(status)
    merged["last_update"] = _now_iso()
    target = _resolve(root)
    target.mkdir(parents=True, exist_ok=True)
    path = target / "execution_status.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return merged


def read_status(root: Path | None = None) -> dict[str, Any] | None:
    """خواندن وضعیت فعلی؛ در صورت نبود/خرابی فایل None برمی‌گرداند."""
    path = _resolve(root) / "execution_status.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None
