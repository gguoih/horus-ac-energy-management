# ruff: noqa: S101
"""تست بیلد صفحه ایستا و هسته JS شبیه‌ساز (node در صورت موجود بودن)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from acsim.tariff import household_monthly_cost_1405
from scripts.build_pages import PLACEHOLDER, build_pages

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "webapp" / "index.html"

NODE_SCRIPT = r"""
const assert = require("assert");
const core = require(process.argv[2]);
function baseParams(over) {
  return Object.assign({
    durationH: 6, dtMin: 5, initialC: 31, ua: 180, capWh: 4500,
    lengthM: 4, widthM: 3.5, heightM: 2.7, ach: 0.5,
    internalOccW: 350, internalUnoccW: 80,
    meanOutC: 38, ampOutC: 0,
    spOccC: 25, spUnoccC: 27, deadbandC: 0.6,
    capacityW: 7034, inputW: 1600, fanW: 45,
    minFraction: 0.22, minOnH: 0.05, minOffH: 0.05, comfortTolC: 1.0,
    windowAreaM2: 0, shading: 0.7, latDeg: 33.98, lonDeg: 51.44,
    startMs: Date.UTC(2026, 6, 1, 12, 0),
    tariffFlat: 100, tariffPeak: 200, occStart: 8, occEnd: 23,
    acKind: "fixed_speed", controller: "legacy"
  }, over || {});
}
const hot = core.simulateCase(baseParams());
assert(hot.energyKwh > 0.5, "legacy must cool hot room");
assert(hot.finalIndoorC < 31, "indoor must cool below initial");
const mpc = core.simulateCase(baseParams({controller: "mpc"}));
assert(mpc.energyKwh > 0, "mpc energy must be positive");
const pid = core.simulateCase(baseParams({controller: "pid"}));
assert(pid.energyKwh > 0 && pid.finalIndoorC < 33, "pid must cool");
const cold = core.simulateCase(baseParams({meanOutC: 20, initialC: 24}));
assert(cold.energyKwh >= 0 && cold.finalIndoorC <= 24.5, "cold room sane");
const pos = core.solarPosition(Date.UTC(2026, 5, 21, 8, 35), 33.98, 51.44);
assert(pos.elevationDeg > 70, "kashan noon elevation high: " + pos.elevationDeg);
const night = core.clearSky(Date.UTC(2026, 5, 21, 0, 0), 33.98, 51.44);
assert(night.ghi === 0, "night ghi must be zero");
const insulated = core.simulateCase(baseParams({ua: 90}));
assert(insulated.energyKwh < hot.energyKwh, "insulation must save energy");
console.log("NODE_CORE_OK");
"""


def test_build_inlines_plotly_and_keeps_app(tmp_path: Path) -> None:
    out = build_pages(tmp_path / "index.html")
    html = out.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    assert PLACEHOLDER not in html
    assert len(html) > 1_000_000
    assert "simulateCase" in html
    assert "آزمایشگاه تعاملی" in html


def _extract_core() -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    start = html.index("// === CORE START ===")
    end = html.index("// === CORE END ===")
    return html[start:end]


@pytest.mark.skipif(shutil.which("node") is None, reason="node در دسترس نیست")
def test_js_core_physics(tmp_path: Path) -> None:
    core = tmp_path / "core.cjs"
    core.write_text(_extract_core(), encoding="utf-8")
    script = tmp_path / "check.cjs"
    script.write_text(NODE_SCRIPT, encoding="utf-8")
    node = shutil.which("node")
    assert node is not None
    result = subprocess.run(  # noqa: S603
        [node, str(script), str(core)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "NODE_CORE_OK" in result.stdout


HOUSEHOLD_PARITY_SCRIPT = r"""
const core = require(process.argv[2]);
const cases = [
  ["ordinary", false, 250],
  ["hot4", true, 400],
  ["hot2", true, 1200],
  ["hot1", true, 2400],
  ["hot3", true, 600],
  ["ordinary", true, 300]
];
const out = cases.map(function(c){
  return core.householdTariff1405(c[0], c[1], c[2]).totalCostIrr;
});
let threw = false;
try { core.householdTariff1405("ordinary", false, 9999); } catch (e) { threw = true; }
console.log(JSON.stringify({totals: out, threw: threw}));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node در دسترس نیست")
def test_js_household_tariff_parity(tmp_path: Path) -> None:
    import json

    core = tmp_path / "core.cjs"
    core.write_text(_extract_core(), encoding="utf-8")
    script = tmp_path / "check_household.cjs"
    script.write_text(HOUSEHOLD_PARITY_SCRIPT, encoding="utf-8")
    node = shutil.which("node")
    assert node is not None
    result = subprocess.run(  # noqa: S603
        [node, str(script), str(core)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout.strip().splitlines()[-1])
    assert payload["threw"] is True
    cases = [
        ("ordinary", False, 250.0),
        ("hot4", True, 400.0),
        ("hot2", True, 1200.0),
        ("hot1", True, 2400.0),
        ("hot3", True, 600.0),
        ("ordinary", True, 300.0),
    ]
    assert len(payload["totals"]) == len(cases)
    for js_total, (region, hot, kwh) in zip(payload["totals"], cases, strict=True):
        py_total = household_monthly_cost_1405(region, hot, kwh)
        assert abs(float(js_total) - py_total) <= 1e-6 * max(1.0, py_total)
