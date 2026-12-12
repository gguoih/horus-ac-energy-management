"""Optional CoolProp refrigerant properties (Phase 4, behind a flag).

CoolProp is an optional research dependency. Nothing in the runtime
energy path requires it: callers opt in via ``use_coolprop=True`` (see
``ACPerformanceMap``) or call these helpers directly, and every helper
degrades gracefully to ``None`` when CoolProp is absent so simulations
keep running. Property values come from the CoolProp library itself
(evidence ``REFERENCE_DATA``); fitted AC maps built on them remain
``ASSUMED`` until calibrated with measured data.
"""

from __future__ import annotations

try:
    import CoolProp.CoolProp as _CP  # noqa: N814

    COOLPROP_AVAILABLE = True
except ImportError:  # pragma: no cover - exercised by subprocess test
    _CP = None  # type: ignore[assignment]
    COOLPROP_AVAILABLE = False

REFRIGERANT_PROPERTY_EVIDENCE = "REFERENCE_DATA"


def coolprop_available() -> bool:
    return COOLPROP_AVAILABLE and _CP is not None


def saturation_density_kg_m3(
    fluid: str, temperature_c: float, vapor_quality: float = 1.0
) -> float | None:
    """Saturated refrigerant density [kg/m3] at ``temperature_c``.

    ``vapor_quality`` 1.0 = saturated vapour (compressor suction),
    0.0 = saturated liquid. Returns ``None`` when CoolProp is absent
    or the state is outside the fluid's saturation dome.
    """
    if not coolprop_available() or _CP is None:
        return None
    if not 0.0 <= vapor_quality <= 1.0:
        raise ValueError("vapor_quality must be within [0, 1]")
    try:
        return float(
            _CP.PropsSI(
                "D",
                "T",
                temperature_c + 273.15,
                "Q",
                vapor_quality,
                fluid,
            )
        )
    except Exception:  # noqa: BLE001 - CoolProp raises many exception types
        return None
