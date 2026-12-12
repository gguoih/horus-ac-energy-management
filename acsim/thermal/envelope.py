"""ISO 6946 U-value and whole-room UA derivation (Phase 4).

The combined-method heat-transfer resistance of a planar element is

    R_T = R_si + sum(d_i / lambda_i) + R_se        [m2 K/W]
    U   = 1 / R_T                                  [W/(m2 K)]

with surface resistances R_si / R_se per ISO 6946 (wall: 0.13 / 0.04;
upward heat flow: 0.10 / 0.04; downward: 0.17 / 0.04). The formula itself
is standard physics (evidence ``REFERENCE_DATA``); every material
conductivity, thickness and geometry default below is ``ASSUMED`` until
the user supplies measured construction data.

This module is opt-in: ``RoomParameters.ua_w_per_k`` keeps its historical
direct value unless a caller explicitly derives UA via
:func:`derive_ua_w_per_k` (e.g. ``LabState`` with
``ua_derivation="iso6946"``).
"""

from dataclasses import dataclass, field

ISO_URL_NOTE = "ISO 6946 combined method; surface resistances per ISO 6946 Table 1"

R_SI_WALL = 0.13
R_SI_UPWARD = 0.10
R_SI_DOWNWARD = 0.17
R_SE = 0.04

# ASSUMED textbook conductivities [W/(m K)] for common Iranian construction.
# Replace with datasheet / measured values when available; never REAL_MEASURED.
MATERIAL_CONDUCTIVITY_W_PER_MK: dict[str, float] = {
    "brick": 0.72,
    "concrete": 1.40,
    "reinforced_concrete": 2.10,
    "tile": 1.30,
    "gypsum": 0.25,
    "wood": 0.14,
    "insulation_eps": 0.040,
    "insulation_mineral_wool": 0.040,
    "glass_single": 1.0,
    "mortar": 0.87,
    "soil": 1.50,
}

# ASSUMED whole-element U-values [W/(m2 K)] used directly instead of layers.
WINDOW_U_W_PER_M2K: dict[str, float] = {
    "single": 5.8,
    "double": 2.8,
    "double_low_e": 1.4,
}


@dataclass(frozen=True)
class MaterialLayer:
    """One planar material layer of an envelope element (ISO 6946)."""

    thickness_m: float
    conductivity_w_per_m_k: float

    def resistance_m2k_per_w(self) -> float:
        if self.thickness_m < 0:
            raise ValueError("layer thickness must be non-negative")
        if self.conductivity_w_per_m_k <= 0:
            raise ValueError("layer conductivity must be positive")
        return self.thickness_m / self.conductivity_w_per_m_k


def u_value_w_per_m2k(
    layers: list[MaterialLayer],
    r_si: float = R_SI_WALL,
    r_se: float = R_SE,
) -> float:
    """Combined-method U-value [W/(m2 K)] for a layered planar element."""
    if r_si < 0 or r_se < 0:
        raise ValueError("surface resistances must be non-negative")
    r_total = r_si + r_se + sum(layer.resistance_m2k_per_w() for layer in layers)
    return 1.0 / r_total


def layer_for_material(material: str, thickness_m: float) -> MaterialLayer:
    """Build a layer from the ASSUMED material table."""
    key = material.strip().lower()
    if key not in MATERIAL_CONDUCTIVITY_W_PER_MK:
        known = ", ".join(sorted(MATERIAL_CONDUCTIVITY_W_PER_MK))
        raise ValueError(f"unknown material {material!r}; known materials: {known}")
    return MaterialLayer(
        thickness_m=thickness_m,
        conductivity_w_per_m_k=MATERIAL_CONDUCTIVITY_W_PER_MK[key],
    )


@dataclass(frozen=True)
class EnvelopeElement:
    """One UA contributor: area times U-value, with an evidence label."""

    name: str
    area_m2: float
    u_w_per_m2k: float

    @property
    def ua_w_per_k(self) -> float:
        return self.area_m2 * self.u_w_per_m2k


@dataclass
class EnvelopeEstimate:
    """Derived whole-room UA with per-element breakdown (all ASSUMED inputs)."""

    elements: list[EnvelopeElement] = field(default_factory=list)
    evidence: str = "ASSUMED"

    @property
    def ua_w_per_k(self) -> float:
        return sum(element.ua_w_per_k for element in self.elements)


def derive_ua_w_per_k(
    length_m: float,
    width_m: float,
    height_m: float,
    window_area_m2: float = 0.0,
    window_glass_type: str = "single",
    wall_material: str = "brick",
    wall_thickness_cm: float = 20.0,
    ceiling_material: str = "concrete",
    ceiling_thickness_cm: float = 15.0,
    floor_material: str = "tile",
    floor_thickness_cm: float = 5.0,
    include_floor: bool = True,
) -> EnvelopeEstimate:
    """Derive whole-room ``UA`` [W/K] from geometry plus ISO 6946 layer U-values.

    Walls use the ISO 6946 horizontal-flow surface resistances, the
    ceiling the upward-flow pair and the floor the downward-flow pair.
    The floor faces the ground in many Iranian apartments (intermediate
    floors); including it with the exterior surface resistance is an
    ``ASSUMED`` simplification — pass ``include_floor=False`` for a
    mid-building flat. Window area is subtracted from gross wall area.
    """
    for name, value in (
        ("length_m", length_m),
        ("width_m", width_m),
        ("height_m", height_m),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be positive")
    if window_area_m2 < 0:
        raise ValueError("window_area_m2 must be non-negative")
    gross_wall_m2 = 2.0 * (length_m + width_m) * height_m
    net_wall_m2 = gross_wall_m2 - window_area_m2
    if net_wall_m2 < 0:
        raise ValueError("window_area_m2 exceeds gross wall area")
    glass_key = window_glass_type.strip().lower()
    if glass_key not in WINDOW_U_W_PER_M2K:
        known = ", ".join(sorted(WINDOW_U_W_PER_M2K))
        raise ValueError(
            f"unknown window_glass_type {window_glass_type!r}; known: {known}"
        )

    wall_u = u_value_w_per_m2k(
        [layer_for_material(wall_material, wall_thickness_cm / 100.0)]
    )
    ceiling_u = u_value_w_per_m2k(
        [layer_for_material(ceiling_material, ceiling_thickness_cm / 100.0)],
        r_si=R_SI_UPWARD,
    )
    elements = [
        EnvelopeElement("walls", net_wall_m2, wall_u),
        EnvelopeElement("ceiling", length_m * width_m, ceiling_u),
        EnvelopeElement("window", window_area_m2, WINDOW_U_W_PER_M2K[glass_key]),
    ]
    if include_floor:
        floor_u = u_value_w_per_m2k(
            [layer_for_material(floor_material, floor_thickness_cm / 100.0)],
            r_si=R_SI_DOWNWARD,
        )
        elements.append(EnvelopeElement("floor", length_m * width_m, floor_u))
    return EnvelopeEstimate(elements=elements, evidence="ASSUMED")
