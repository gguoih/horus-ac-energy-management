# ruff: noqa: S101
"""تست‌های دوقلوی مجازی V1/V2/V3 — پارامترها، فیزیک محیطی، برق، دارایی سه‌بعدی."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from acsim.device_preset import (
    find_record,
    load_device_records,
    preset_id,
    preset_updates,
)
from acsim.lab_state import LabState
from acsim.simulation import condenser_inlet_delta_c, run_case
from scripts.build_pages import build_pages

ROOT = Path(__file__).resolve().parents[1]


def _config(**overrides):
    state = LabState(duration_hours=12, dt_minutes=15, initial_indoor_c=31.0)
    for key, value in overrides.items():
        setattr(state, key, value)
    errors = state.validate()
    assert errors == [], errors
    config = state.to_config()
    config["weather"] = {"mean_outdoor_c": 38.0, "daily_amplitude_c": 2.0}
    config["room"].setdefault("solar_gain_w_peak", 650.0)
    return config


def _run(**overrides):
    return run_case(_config(**overrides), "fixed_speed", "baseline")


# --- V2 condenser microclimate (pure function) ---


def test_condenser_delta_neutral_is_zero() -> None:
    assert condenser_inlet_delta_c("neutral", False, 1.0, 900.0, 3.0) == 0.0


def test_condenser_delta_sun_shade_canopy_clearance_pipe() -> None:
    sun = condenser_inlet_delta_c("sun", False, 1.0, 800.0, 3.0)
    shade = condenser_inlet_delta_c("shade", False, 1.0, 800.0, 3.0)
    canopy = condenser_inlet_delta_c("sun", True, 1.0, 800.0, 3.0)
    blocked = condenser_inlet_delta_c("neutral", False, 0.2, 0.0, 3.0)
    long_pipe = condenser_inlet_delta_c("neutral", False, 1.0, 0.0, 13.0)
    assert sun == pytest.approx(2.0)
    assert shade == pytest.approx(-0.5)
    assert canopy == pytest.approx(0.6)
    assert blocked == pytest.approx(2.4)  # (1-0.2)*3 recirculation
    assert long_pipe == pytest.approx(0.5)
    assert condenser_inlet_delta_c("sun", False, 1.0, 0.0, 3.0) == 0.0  # night


# --- V1 LabState v2 ---


def test_labstate_v2_defaults_neutral_and_roundtrip() -> None:
    state = LabState()
    assert state.validate() == []
    assert state.outdoor_unit_exposure == "neutral"
    assert state.window_open_fraction == 0.0
    assert state.ac_mode == "cool"
    cfg = state.to_config()
    assert cfg["outdoor_unit"]["clearance_factor"] == 1.0
    assert cfg["lab"]["electrical"]["supply_voltage_v"] == 220.0
    tuned = LabState(
        outdoor_unit_exposure="sun",
        outdoor_canopy=True,
        window_open_fraction=0.5,
        ac_mode="dry",
        fan_speed="low",
        supply_voltage_v=230.0,
        floor_level=3,
        adjacent_below="conditioned",
    )
    back = LabState.from_config(tuned.to_config())
    assert back.outdoor_unit_exposure == "sun"
    assert back.outdoor_canopy is True
    assert back.window_open_fraction == 0.5
    assert back.ac_mode == "dry"
    assert back.fan_speed == "low"
    assert back.supply_voltage_v == 230.0
    assert back.floor_level == 3
    assert back.adjacent_below == "conditioned"


def test_labstate_v2_validation_rejects_bad_values() -> None:
    bad = LabState(
        window_open_fraction=1.5,
        outdoor_unit_exposure="space",
        ac_mode="turbo",
        supply_voltage_v=50.0,
        power_factor=1.4,
    )
    errors = bad.validate()
    assert len(errors) >= 5
    joined = " ".join(errors)
    for token in ("window_open_fraction", "outdoor_unit_exposure", "ac_mode"):
        assert token in joined


# --- V2 simulation physics ---


def test_run_case_sun_exposure_worsens_performance() -> None:
    _, base = _run()
    rows_sun, sun = _run(outdoor_unit_exposure="sun")
    assert sun["mean_condenser_delta_c"] > 0.1
    assert rows_sun[0]["condenser_inlet_c"] >= rows_sun[0]["outdoor_c"]
    assert (
        sun["energy_kwh"] >= base["energy_kwh"]
        or sun["mean_indoor_c"] >= base["mean_indoor_c"]
    )
    _, shade = _run(outdoor_unit_exposure="shade")
    assert shade["mean_condenser_delta_c"] < 0.0


def test_run_case_fan_mode_no_compressor() -> None:
    rows, summary = _run(ac_mode="fan", fan_speed="low")
    assert summary["ac_mode"] == "fan"
    assert all(float(r["cooling_w"]) == 0.0 for r in rows)
    assert summary["compressor_starts"] == 0
    assert summary["energy_kwh"] is not None
    assert summary["energy_kwh"] > 0


def test_run_case_dry_mode_less_sensible_cooling() -> None:
    _, cool = _run()
    _, dry = _run(ac_mode="dry")
    assert dry["ac_mode"] == "dry"
    assert dry["final_indoor_c"] >= cool["final_indoor_c"]


def test_run_case_open_window_increases_load() -> None:
    _, closed = _run()
    _, opened = _run(window_open_fraction=1.0)
    assert opened["mean_indoor_c"] > closed["mean_indoor_c"]


def test_run_case_adjacent_conditioned_below_reduces_load() -> None:
    _, ext = _run(adjacent_below="exterior")
    _, cond = _run(adjacent_below="conditioned")
    assert cond["mean_indoor_c"] <= ext["mean_indoor_c"] + 1e-9


def test_run_case_electrical_summary_and_voltage_scaling() -> None:
    rows, summary = _run()
    assert summary["electrical"]["evidence_level"] == "SIMULATED"
    assert summary["electrical"]["peak_current_a"] > 0
    assert summary["electrical"]["supply_voltage_v"] == 220.0
    assert any(
        r["current_a"] is not None and float(r["current_a"]) > 0
        for r in rows
        if r["compressor_on"]
    )
    _, low_v = _run(supply_voltage_v=110.0)
    assert (
        low_v["electrical"]["peak_current_a"]
        > summary["electrical"]["peak_current_a"] * 1.9
    )


# --- device presets ---


def test_device_preset_updates_and_unknowns() -> None:
    records = load_device_records()
    assert len(records) >= 40
    with_input = next(
        r for r in records if isinstance(r.get("rated_input_power_w"), (int, float))
    )
    upd = preset_updates(with_input)
    assert upd["cooling_capacity_w"] == pytest.approx(
        float(with_input["rated_cooling_capacity_w"])
    )
    assert upd["input_power_w"] == pytest.approx(
        float(with_input["rated_input_power_w"])
    )
    assert "input_power_w" not in upd["unknowns"]
    found = find_record(records, preset_id(with_input))
    assert found is with_input
    without_input = next(
        r for r in records if not isinstance(r.get("rated_input_power_w"), (int, float))
    )
    upd2 = preset_updates(without_input)
    assert "input_power_w" in upd2["unknowns"]
    assert upd2["power_unknown"] is True


# --- V3 assets + build ---


def test_3d_assets_exist_cc0_and_build_copies_them(tmp_path: Path) -> None:
    for name in ("ac_indoor.glb", "ac_outdoor.glb", "three.module.min.js"):
        path = ROOT / "webapp" / "assets" / name
        assert path.exists(), name
        assert path.stat().st_size > 0, name
    for name in ("ac_indoor.glb", "ac_outdoor.glb"):
        assert (ROOT / "webapp" / "assets" / name).read_bytes()[:4] == b"glTF"
    total_glb = sum(
        (ROOT / "webapp" / "assets" / n).stat().st_size
        for n in ("ac_indoor.glb", "ac_outdoor.glb")
    )
    assert total_glb < 1_000_000
    out = build_pages(tmp_path / "index.html")
    html = out.read_text(encoding="utf-8")
    assert (tmp_path / "assets" / "ac_indoor.glb").exists()
    assert (tmp_path / "assets" / "addons" / "loaders" / "GLTFLoader.js").exists()
    assert (tmp_path / "assets" / "addons" / "controls" / "OrbitControls.js").exists()
    assert (
        tmp_path / "assets" / "addons" / "utils" / "BufferGeometryUtils.js"
    ).exists()
    assert "./assets/three.module.min.js" in html
    assert "scene3d" in html
    assert "unpkg.com/three" not in html


def test_importmap_specifiers_resolve_to_vendored_files() -> None:
    # Regression (live-site outage): dynamic imports like
    # "three/addons/controls/OrbitControls.js" must resolve through the
    # importmap to files that actually exist under webapp/assets.
    template = (ROOT / "webapp" / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script type="importmap">(.*?)</script>', template, re.DOTALL)
    assert match is not None
    imports = json.loads(match.group(1))["imports"]
    for specifier in re.findall(r'import\("([^"]+)"\)', template):
        matches = [
            (prefix, target)
            for prefix, target in imports.items()
            if specifier.startswith(prefix)
        ]
        assert matches, specifier
        prefix, target = max(matches, key=lambda item: len(item[0]))
        resolved = target + specifier[len(prefix) :]
        assert resolved.startswith("./assets/")
        vendored = ROOT / "webapp" / resolved.removeprefix("./")
        assert vendored.is_file(), f"{specifier} -> {resolved} missing"
    # relative imports inside vendored addons must resolve too
    for addon in (ROOT / "webapp" / "assets" / "addons").rglob("*.js"):
        body = addon.read_text(encoding="utf-8")
        for rel in re.findall(r"from\s+'(\.[^']+)'", body):
            assert (addon.parent / rel).resolve().is_file(), (addon, rel)


NODE_V2_SCRIPT = r"""
const assert = require("assert");
const core = require(process.argv[2]);
assert.strictEqual(core.condenserInletDeltaC("sun", false, 1, 800, 3), 2.0);
assert.strictEqual(core.condenserInletDeltaC("shade", false, 1, 800, 3), -0.5);
assert(Math.abs(core.condenserInletDeltaC("neutral", false, 0.2, 0, 3) - 2.4) < 1e-9);
assert.strictEqual(core.condenserInletDeltaC("sun", true, 1, 800, 3), 0.6);
const base = {
  durationH: 3, dtMin: 15, initialC: 31, ua: 180, capWh: 4500,
  lengthM: 4, widthM: 3.5, heightM: 2.7, ach: 0.5,
  internalOccW: 350, internalUnoccW: 80, meanOutC: 38, ampOutC: 0,
  spOccC: 25, spUnoccC: 27, deadbandC: 0.6,
  capacityW: 7034, inputW: 1600, fanW: 45,
  minFraction: 0.22, minOnH: 0.05, minOffH: 0.05, comfortTolC: 1.0,
  windowAreaM2: 2, shading: 0.7, latDeg: 33.98, lonDeg: 51.44,
  startMs: Date.UTC(2026, 6, 1, 12, 0),
  tariffFlat: 0, tariffPeak: 0, occStart: 8, occEnd: 23,
  acKind: "fixed_speed", controller: "legacy"
};
const fan = core.simulateCase(Object.assign({}, base, {acMode: "fan", fanSpeed: "low"}));
assert(fan.energyKwh > 0, "fan mode consumes fan power");
assert(fan.powerW.every(function(w){ return Math.abs(w - 45*0.55) < 1e-9; }), "fan-only power");
const sun = core.simulateCase(Object.assign({}, base, {outdoorExposure: "sun"}));
assert(sun.condenserDeltaC.some(function(d){ return d > 0.5; }), "sun delta at noon");
const open = core.simulateCase(Object.assign({}, base, {windowOpenFraction: 1}));
const closed = core.simulateCase(base);
assert(open.meanIndoorC >= closed.meanIndoorC, "open window loads hot room");
console.log("NODE_V2_OK");
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node در دسترس نیست")
def test_js_v2_core_and_module_syntax(tmp_path: Path) -> None:
    html = (ROOT / "webapp" / "index.html").read_text(encoding="utf-8")
    start = html.index("// === CORE START ===")
    end = html.index("// === CORE END ===")
    core_js = tmp_path / "core.cjs"
    core_js.write_text(html[start:end], encoding="utf-8")
    script = tmp_path / "check_v2.cjs"
    script.write_text(NODE_V2_SCRIPT, encoding="utf-8")
    node = shutil.which("node")
    assert node is not None
    result = subprocess.run(  # noqa: S603
        [node, str(script), str(core_js)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "NODE_V2_OK" in result.stdout
    mod_start = html.index('<script type="module">')
    mod_end = html.index("</script>", mod_start)
    mod_js = tmp_path / "scene.mjs"
    mod_js.write_text(
        html[mod_start + len('<script type="module">') : mod_end], encoding="utf-8"
    )
    checked = subprocess.run(  # noqa: S603
        [node, "--check", str(mod_js)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert checked.returncode == 0, checked.stderr
