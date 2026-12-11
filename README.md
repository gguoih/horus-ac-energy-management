# HORUS — AC Energy Management

Simulation, control, and calibration toolkit for split air-conditioners:
thermal room model, fixed-speed/inverter AC models, PID/MPC/adaptive
controllers, Kashan TMYx weather, IR protocol serializers (Gree / Carrier
AC / Midea), and a Streamlit dashboard — with an explicit evidence policy
so no number is presented as measured unless it really is.

> **Evidence policy.** Every dataset and result carries a level:
> `REAL_MEASURED`, `REFERENCE_DATA`, `USER_PROVIDED`, `SIMULATED`,
> `SYNTHETIC`, `ESTIMATED`, `INFERRED`. Simulation outputs are
> `SIMULATED`; assumed parameters are labelled `ASSUMED`. No measured
> savings claim is made without metered data.

Persian documentation: see `README_FA.md` and `docs/`.

## Live demo (free hosting)

- **Interactive browser lab (GitHub Pages, free, no server):**
  https://gguoih.github.io/horus-ac-energy-management/
  Fully client-side Persian RTL app: the whole 1R1C simulation (Legacy/PID/MPC,
  NOAA solar, tariffs) runs in browser JavaScript with Plotly inlined — open it
  on any device, change inputs, run instantly. Source template: `webapp/index.html`;
  rebuild with `python scripts/build_pages.py <out>/index.html` and publish to the
  `gh-pages` branch. All values are SIMULATED with ASSUMED parameters; the JS core
  is a simplified version of the Python engine.
- **Full Streamlit dashboard (Streamlit Community Cloud, optional):** deploy
  from this public repository: open https://share.streamlit.io, sign in with
  GitHub, choose **New app**, repository `gguoih/horus-ac-energy-management`,
  branch `main`, main file `app.py` (Python 3.13 via `.python-version`), then
  **Deploy**. No local machine needs to stay on afterwards.
- Local-only option: `scripts/cloudflare_tunnel.ps1` (developer machine).

## Quickstart (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python main.py          # 5 scenarios: Legacy / PID / MPC / Legacy+Eco / PID+Eco
start.bat               # or: streamlit run app.py  (dashboard on http://localhost:8501)
```

## Verify

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
```

Coverage gate: acsim ≥ 80% (`pyproject.toml` → `[tool.coverage.report]`).

## Layout

| Path | Contents |
|---|---|
| `acsim/simulation.py` | engine (`run_case`, `run_all`, `compare_summaries`) |
| `acsim/canonical.py` | canonical records (device / sensor / scenario / command) |
| `acsim/calibration.py` | MAE/RMSE/bias + ASHRAE-style split evaluation |
| `acsim/ir/` | IR protocol serializers + registry |
| `acsim/esp32_link.py` | host ↔ ESP32 node JSON contract |
| `acsim/weather/` | EPW parser (Kashan TMYx) + CSV weather loader |
| `app.py` | Streamlit dashboard (registry, import, simulation, reports) |
| `webapp/index.html` | browser-only interactive lab template (built to `gh-pages` by `scripts/build_pages.py`) |
| `firmware/esp32_ac_node/` | reference ESP32 firmware (not yet hardware-tested) |
| `compatibility/` | sourced device/IR databases (32 devices, 17 brands) |
| `docs/` | audits, architecture, safety, master directive |

## Status

Software phases 1–18 complete; finalization stages include variable
timesteps (exact partial final step), time-interpolated weather,
ASHRAE Guideline 14 calibration metrics (`n-p` corrected), Monte Carlo
uncertainty with CSV/JSON export, a 7-page Persian Streamlit dashboard
with 3D room preview, and hardened EPW/CSV loaders. Test count and
coverage are reported in `docs/PROJECT_STATUS.md`.

Hardware validation (ESP32 compile/bench IR test, power-meter A/B) is
the next stage — see `docs/HORUS_DIRECTIVE_FINAL.md`. Licensed under
the Apache License, Version 2.0 (see `LICENSE`).
