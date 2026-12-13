"""Morris elementary-effects sensitivity screening (R7).

NumPy-only implementation of the Morris (1991) screening design:
trajectories move one parameter at a time on a discrete grid inside
the unit hypercube, and elementary effects are computed in scaled
coordinates. No SALib dependency is introduced; results are screening
evidence only and any tuned parameter remains ASSUMED until measured
calibration (R11b).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping

import numpy as np

ParameterBounds = Mapping[str, tuple[float, float]]
ModelFunction = Callable[[dict[str, float]], float]


def morris_screening(
    func: ModelFunction,
    bounds: ParameterBounds,
    seed: int = 20261212,
    n_trajectories: int = 4,
    n_levels: int = 5,
    delta_steps: int = 2,
) -> dict[str, dict[str, float]]:
    """Run Morris screening of ``func`` over ``bounds`` with a fixed seed.

    Args:
        func: maps a parameter dict (physical units) to a scalar output.
        bounds: parameter name -> (lower, upper) physical bounds.
        seed: seed for ``numpy.random.default_rng`` (deterministic).
        n_trajectories: number of Morris trajectories (each evaluates
            ``k + 1`` points for ``k`` parameters).
        n_levels: discrete grid levels per parameter (odd, >= 3).
        delta_steps: elementary-effect step in grid steps.

    Returns:
        Per-parameter ``mu`` (mean elementary effect), ``mu_star``
        (mean absolute effect) and ``sigma`` (effect std), computed in
        scaled [0, 1] coordinates.
    """
    names = list(bounds)
    if not names:
        raise ValueError("bounds must contain at least one parameter.")
    if n_levels < 3 or n_levels % 2 == 0:
        raise ValueError("n_levels must be odd and at least 3.")
    if not 1 <= delta_steps < n_levels:
        raise ValueError("delta_steps must be within [1, n_levels).")
    if n_trajectories < 1:
        raise ValueError("n_trajectories must be at least 1.")
    lows = np.array([bounds[name][0] for name in names], dtype=float)
    highs = np.array([bounds[name][1] for name in names], dtype=float)
    if not np.all(np.isfinite(lows)) or not np.all(np.isfinite(highs)):
        raise ValueError("bounds must be finite.")
    if not np.all(highs > lows):
        raise ValueError("each upper bound must exceed its lower bound.")

    rng = np.random.default_rng(seed)
    grid = np.linspace(0.0, 1.0, n_levels)
    delta = delta_steps / (n_levels - 1)
    k = len(names)
    effects: dict[str, list[float]] = {name: [] for name in names}

    def evaluate(scaled: np.ndarray) -> float:
        physical = lows + scaled * (highs - lows)
        params = {name: float(physical[i]) for i, name in enumerate(names)}
        value = float(func(params))
        if not math.isfinite(value):
            raise ValueError(f"model returned non-finite output: {value!r}")
        return value

    for _ in range(n_trajectories):
        signs = rng.choice([-1.0, 1.0], size=k)
        point = np.empty(k)
        for i in range(k):
            if signs[i] > 0:
                choices = grid[:-delta_steps]
            else:
                choices = grid[delta_steps:]
            point[i] = float(rng.choice(choices))
        order = rng.permutation(k)
        current = evaluate(point)
        for index in order:
            moved = point.copy()
            moved[index] += signs[index] * delta
            moved[index] = min(1.0, max(0.0, moved[index]))
            actual_delta = float(moved[index] - point[index])
            if actual_delta == 0.0:
                continue
            new_value = evaluate(moved)
            effects[names[index]].append((new_value - current) / actual_delta)
            point = moved
            current = new_value

    results: dict[str, dict[str, float]] = {}
    for name in names:
        values = np.array(effects[name], dtype=float)
        if values.size == 0:
            results[name] = {"mu": 0.0, "mu_star": 0.0, "sigma": 0.0}
            continue
        results[name] = {
            "mu": float(np.mean(values)),
            "mu_star": float(np.mean(np.abs(values))),
            "sigma": float(np.std(values, ddof=1)) if values.size > 1 else 0.0,
        }
    return results


def rank_parameters(results: Mapping[str, Mapping[str, float]]) -> list[str]:
    """Parameter names sorted by descending ``mu_star``."""
    return sorted(results, key=lambda name: results[name]["mu_star"], reverse=True)
