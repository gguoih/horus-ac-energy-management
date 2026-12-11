# ruff: noqa: S101
"""تست‌های سیستم گزارش اجرای زنده (acsim/live_report.py)."""

from __future__ import annotations

import json

import pytest

from acsim.live_report import log_event, read_events, read_status, write_status


def test_log_event_roundtrip(tmp_path):
    record = log_event(
        "Phase 1",
        "MPC safety fix",
        "57 passed",
        files_changed=["acsim/controllers.py"],
        tests_passed=57,
        tests_failed=0,
        percent=12.0,
        root=tmp_path,
    )
    assert record["phase"] == "Phase 1"
    events = read_events(root=tmp_path)
    assert len(events) == 1
    assert events[0]["task"] == "MPC safety fix"
    assert events[0]["tests_passed"] == 57
    assert "timestamp" in events[0]


def test_log_event_validation(tmp_path):
    with pytest.raises(ValueError, match="phase"):
        log_event("", "task", "result", root=tmp_path)
    with pytest.raises(ValueError, match="task"):
        log_event("Phase 1", "", "result", root=tmp_path)
    with pytest.raises(ValueError, match="result"):
        log_event("Phase 1", "task", "", root=tmp_path)
    with pytest.raises(ValueError, match="percent"):
        log_event("Phase 1", "task", "result", percent=150.0, root=tmp_path)


def test_write_and_read_status(tmp_path):
    written = write_status(
        {
            "current_phase": "Phase 3",
            "overall_percent": 15,
            "simulation_state": "idle",
            "active_data_source": "HISTORICAL_WEATHER (Kashan EPW TMYx)",
            "model_confidence": "ASSUMED (uncalibrated)",
            "warnings": [],
            "errors": [],
            "blockers": [],
        },
        root=tmp_path,
    )
    assert "last_update" in written
    status = read_status(root=tmp_path)
    assert status is not None
    assert status["current_phase"] == "Phase 3"
    assert status["overall_percent"] == 15


def test_read_status_missing_returns_none(tmp_path):
    assert read_status(root=tmp_path) is None


def test_read_events_skips_bad_lines(tmp_path):
    log_path = tmp_path / "activity_log.jsonl"
    log_path.write_text(
        '{"phase": "Phase 0", "task": "backup", "result": "ok"}\n'
        "this-is-not-json\n"
        "\n"
        '{"phase": "Phase 1", "task": "mpc", "result": "ok"}\n',
        encoding="utf-8",
    )
    events = read_events(root=tmp_path)
    assert len(events) == 2
    assert events[1]["phase"] == "Phase 1"
    limited = read_events(root=tmp_path, limit=1)
    assert len(limited) == 1
    assert limited[0]["phase"] == "Phase 1"


def test_log_file_is_valid_jsonl(tmp_path):
    log_event("Phase 3", "seed", "created", root=tmp_path)
    log_event("Phase 3", "second", "created", root=tmp_path)
    lines = (tmp_path / "activity_log.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        parsed = json.loads(line)
        assert isinstance(parsed, dict)
