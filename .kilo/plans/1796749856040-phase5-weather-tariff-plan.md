# Phase 5 Plan — Multi-City TMYx Weather Profiles + Iran 1405 Tariff Evidence

Repo: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`, branch `main`.
Prior state: Master Directive Phases 0–4 committed/pushed (last `7d6d495`).
This plan covers Phase 5 only. Phase 6 (benchmark rework incl. production
solar DNI/DHI wiring) is explicitly out of scope.

## Already done (verified 2026-12-12)

- Downloaded TMYx 2011–2025 ZIPs from
  `https://climate.onebuilding.org/WMO_Region_2_Asia/IRN_Iran/<PROVINCE>/`
  and extracted full 7-file bundles (mirroring tracked Kashan bundle) to:
  - `weather/tehran_tmyx_2011_2025/IRN_TE_Tehran-Mehrabad.Intl.AP.407540_TMYx.2011-2025.epw`
  - `weather/ahvaz_tmyx_2011_2025/IRN_KZ_Ahwaz.Intl.AP.408110_TMYx.2011-2025.epw`
  - `weather/bandarabbas_tmyx_2011_2025/IRN_HG_Bandar.Abass.Intl.AP.408750_TMYx.2011-2025.epw`
  - `weather/rasht_tmyx_2011_2025/IRN_GI_Rasht.Intl.AP.407190_TMYx.2011-2025.epw`
  - `weather/mashhad_tmyx_2011_2025/IRN_KV_Mashhad.Intl.AP.407450_TMYx.2011-2025.epw`
  All five are untracked (`git status --porcelain -- weather` shows `??`).
- Validated with `EPWParser`: every file (incl. Kashan) = 8760 records,
  0 parse errors. Dry-bulb min/mean/max (°C): Tehran −5.0/17.1/41.0,
  Ahvaz 1.1/27.0/50.0, Bandar Abbas 9.0/27.6/45.0, Rasht −9.0/17.0/36.0,
  Mashhad −8.0/15.8/40.0, Kashan −3.0/20.2/46.0.
- Read `acsim/tariff.py` (117 lines): only flat + hour-TOU `TariffPlan`,
  `provenance` free string default `ASSUMED`, no official tables.
  `tests/test_tariff.py` covers flat/TOU/validation only.
- Read `acsim/lab_state.py`: **no** weather-profile field exists yet.
  `acsim/simulation.py:631` hardcodes `load_kashan_weather()` inside
  `run_all(...)`; `run_case(...)` already accepts `weather_records`, so no
  engine change is needed.

## Decisions (defaults adopted; alternatives noted)

1. **Bundle policy:** keep the full 7-file ZIP bundle per city, exactly like
   tracked Kashan (`git ls-files weather/kashan_tmyx_2011_2025` = 7 files).
   Cost ≈ +12 MB repo size; accepted for consistency/provenance.
2. **Registry home:** `acsim/weather/epw_parser.py` owns
   `WEATHER_PROFILES`; `LabState` carries only a name tuple
   `WEATHER_PROFILE_NAMES` (avoid importing pandas-heavy parser into
   `lab_state`), and a test asserts the two name sets are identical.
3. **Default unchanged:** profile default is `kashan` everywhere, so
   `main.py` numbers must be byte-identical before/after.
4. **Tariff scope (minimal, honest):** Phase 5 adds only a factory for the
   Tavanir 1405 **supply-cost base price** (secondary-corroborated
   13,256 IRR/kWh, effective 1405/02/01), labeled `REFERENCE_DATA`, with an
   explicit docstring that it is NOT a final residential bill (volume-step
   multipliers and regional pattern excluded). The full stepped residential
   tariff is Phase 5b, gated on direct official text. Never fabricate
   multipliers.
5. **Out of scope:** Streamlit `app.py` selector, `webapp/`, EnergyPlus
   cross-checks for new cities, production DNI/DHI wiring (Phase 6).

## Ordered implementation steps

### Step 0 — Baseline snapshot (before any edit)
- Run `uv run python main.py`; record legacy kWh numbers (expected: fixed
  baseline 22.480, fixed scheduled 22.034, inverter baseline 24.930,
  inverter scheduled 23.472; PID+Eco 23.731/22.926/33.366/32.067).
  Post-change run must reproduce these exactly.
- Compute SHA-256 of the five new `.epw` files (`Get-FileHash`) for docs.

### Step 1 — Weather registry in `acsim/weather/epw_parser.py`
- Add frozen dataclass `WeatherProfile` (English identifiers/docstrings):
  `name`, `city_label`, `wmo_number`, `relative_path`, `source_url`.
- Add `WEATHER_PROFILES: dict[str, WeatherProfile]` with keys
  `kashan, tehran, ahvaz, bandar_abbas, rasht, mashhad` (WMO 407850, 407540,
  408110, 408750, 407190, 407450; source URL = exact download ZIP URL).
  `HISTORICAL_WEATHER` provenance noted per profile.
- Add `load_weather_by_profile(name, epw_path=None) -> EPWParser`:
  unknown name → `ValueError` (Persian message listing valid names);
  explicit `epw_path` overrides registry path; default path resolved
  relative to repo root derived from `Path(__file__).resolve().parents[2]`
  (fixes cwd-dependence of current hardcoded relative path; explicit-path
  callers unchanged).
- Reimplement `load_kashan_weather(epw_path=None)` as a delegate to
  `load_weather_by_profile("kashan", epw_path)` — signature preserved for
  `app.py`, `scripts/`, `simulation.py` callers.
- Export `WeatherProfile`, `WEATHER_PROFILES`, `load_weather_by_profile`
  from `acsim/weather/__init__.py` (+ `__all__`).

### Step 2 — LabState + simulation wiring
- `acsim/lab_state.py`: add `WEATHER_PROFILE_NAMES` tuple;
  field `weather_profile: str = "kashan"`; validation error if not in
  tuple; emit `simulation.weather_profile` and `lab.weather_profile` in
  `to_config()`; read with default `"kashan"` in `from_config()`
  (backward-compatible with existing `config.json`).
- `acsim/simulation.py`: add `weather_profile: str = "kashan"` parameter to
  `run_all(...)`. Precedence: explicit `weather_records` argument >
  explicit `weather_profile` parameter if caller passed non-default >
  `config["simulation"]["weather_profile"]` > `"kashan"`. Implement by
  reading config value first, then overriding when the parameter differs
  from default; replace `load_kashan_weather()` call with
  `load_weather_by_profile(resolved)`. No change to `run_case`.
- Do not touch `main.py` or `config.json`.

### Step 3 — Tariff evidence (1405 supply cost)
- Attempt direct verification first: `webfetch`/`websearch` official text
  on `qavanin.ir` / `dotic.ir` for the Tavanir 1405 circular (supply cost
  13,256 IRR/kWh, effective 1405/02/01). Record result (URL, doc
  number/date or failure) in `SOURCE_REGISTRY.md` and
  `docs/REAL_DATA_DATABASE.md`.
- In `acsim/tariff.py` add constants
  `IRAN_1405_SUPPLY_COST_IRR_PER_KWH = 13256.0` and
  `IRAN_1405_TARIFF_EFFECTIVE_DATE = "1405-02-01"`, plus factory
  `iran_tavanir_supply_cost_1405() -> TariffPlan` returning
  `TariffPlan(name="tavanir-supply-cost-1405", flat_per_kwh=13256.0,
  currency="IRR", provenance="REFERENCE_DATA")`, docstring stating it is
  the base supply cost only, not the stepped residential bill.
  Export from `acsim/tariff.py` (`__all__` if present, else module-level).
- Extend `acsim/tariff.py` module docstring: official stepped tables are
  Phase 5b pending direct official text; nothing fabricated.
- If direct official fetch succeeds, still keep the same minimal factory
  in Phase 5 (stepped engine = 5b); only evidence label/source note changes.

### Step 4 — Tests (new `tests/test_weather_profiles.py` + tariff additions)
- Parametrized over all 6 profiles: registry file exists; header
  city/WMO/lat-lon match expected table; `len(records) == 8760`;
  `parser._parse_errors == []` (private access has precedent in
  `test_epw_parser.py`); dry-bulb mean within ±1.5 °C of validated values
  above; GHI/DNI not all zero.
- `load_weather_by_profile("isfahan")` raises `ValueError`;
  `load_kashan_weather()` returns 8760 records (delegate equivalence).
- LabState: default `kashan`; round-trip `weather_profile="mashhad"`
  through `to_config()/from_config()`; invalid name fails `validate()`;
  `set(WEATHER_PROFILE_NAMES) == set(WEATHER_PROFILES)`.
- Integration smoke: `run_all(config_data=..., use_epw=True,
  weather_profile="tehran", output_dir=tmp_path)` produces 4 summaries and
  `simulation_results.csv` (use a short-duration config to keep it fast).
- `tests/test_tariff.py`: factory returns `TariffPlan` with
  `flat_per_kwh == 13256.0`, `provenance == "REFERENCE_DATA"`,
  `flat_cost(100) == 1_325_600`; constants present.

### Step 5 — Docs and registries
- `SOURCE_REGISTRY.md` §2: one row per new city bundle (path, TMYx
  2011–2025, 8760 rows/0 errors, active); §3: Tavanir 1405 source row
  (URL + verification outcome from Step 3).
- `docs/REAL_DATA_DATABASE.md`: Phase 5 section — city table (WMO,
  lat/lon/elevation, temp min/mean/max, hottest month), download URLs,
  EPW SHA-256 hashes from Step 0; tariff subsection with evidence status.
- `TEST_RESULTS.md`: Phase 5 section (counts after Step 6).
- `DECISION_LOG.md`: `D-P5-WEATHER` (registry + default-kashan + bundle
  policy), `D-P5-TARIFF` (supply-cost-only factory, stepped tariff gated
  on official text, no fabricated multipliers).
- `activity_log.jsonl`: one English JSON line (phase, task, result,
  files_changed, tests_passed, remaining_issues, next_action).
- `AGENTS.md`: weather line (structure §3) updated to mention 6-city
  profiles in `weather/*_tmyx_2011_2025/`.

### Step 6 — Verification matrix (all must pass)
```
uv run ruff check .
uv run ruff format --check .        (format first if needed, then re-check)
uv run pyright acsim
uv run python -m pytest tests/ -q -p no:cacheprovider
uv run python main.py               (numbers identical to Step 0 baseline)
```
Optional: `uv run python -m pytest tests/ --cov=acsim --cov-report=term`.
Expected: previous 385 passed + new tests, 0 regressions, ruff/pyright 0.

### Step 7 — Commit and push
- Single commit: `feat(phase5): multi-city TMYx weather profiles and Iran 1405 supply-cost tariff`
  including the five untracked `weather/*_tmyx_2011_2025/` bundles.
- Push `main`. Then proceed to Phase 6 (benchmark rework incl. production
  solar-incidence DNI/DHI wiring) and Phase 5b stepped tariff when
  official text is obtained.

## Risks / failure modes
- Cwd-relative EPW paths: mitigated in Step 1 by repo-root resolution;
  explicit-path callers unaffected.
- Name drift between `LabState.WEATHER_PROFILE_NAMES` and registry:
  mitigated by equality test in Step 4.
- Tariff overclaim: mitigated by supply-cost-only factory + docstring;
  if Step 3 verification fails entirely, keep constants but downgrade
  provenance note to secondary sources in docs (code label stays
  `REFERENCE_DATA` only if at least the official-circular mirror text was
  retrieved; otherwise use `ASSUMED` and record why).
- Test runtime: parsing 6×8760 rows is a few seconds; integration smoke
  uses short duration config.

## Open questions (non-blocking defaults adopted above)
- None blocking. If user later wants the Streamlit/app.py city selector in
  Phase 5 scope, add as Step 2b (one `st.selectbox` bound to
  `LabState.weather_profile`); default plan defers it to Phase 8 dashboard.
