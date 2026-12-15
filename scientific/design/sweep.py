"""Experiment design over the kinematic Bragg forward model (peak position only).

Forward model:  d_hkl(eps) = d_hkl(0)(1+eps) for isotropic strain,  2theta = 2 asin(lambda/(2 d)).
Analytic sensitivity:  d(2theta)/d(eps) = -2 tan(theta)/(1+eps)   (radians per unit strain).
Monte Carlo propagates independent Gaussian strain and wavelength uncertainty with a seeded generator.
Limits: peak POSITION only (no intensity or profile); isotropic strain; valid while lambda/(2d) < 1.
"""
from __future__ import annotations

import itertools

import numpy as np

from scientific.crystallography.references import REFERENCES

MAX_POINTS = 20000


def _d0(material: str, hkl) -> float:
    if material not in REFERENCES:
        raise ValueError(f"unsupported material '{material}'")
    return float(REFERENCES[material]().lattice.d_spacing([hkl])[0])


def two_theta(d0: float, strain_percent, wavelength) -> np.ndarray:
    s = np.asarray(wavelength, float) / (2 * d0 * (1 + np.asarray(strain_percent, float) / 100))
    if np.any(s >= 1) or np.any(s <= 0):
        raise ValueError("Bragg condition not satisfied (lambda/2d must lie in (0, 1))")
    return np.degrees(2 * np.arcsin(s))


def sweep(material, hkl, strains, wavelength) -> dict:
    strains = np.asarray(strains, float)
    if not 2 <= strains.size <= MAX_POINTS:
        raise ValueError("sweep needs 2..%d points" % MAX_POINTS)
    d0 = _d0(material, hkl)
    tt = two_theta(d0, strains, wavelength)
    h = 1e-4  # central difference, percent
    numeric = (two_theta(d0, strains + h, wavelength) - two_theta(d0, strains - h, wavelength)) / (2 * h / 100)
    theta = np.radians(tt / 2)
    analytic = -np.degrees(2 * np.tan(theta)) / (1 + strains / 100)  # degrees 2theta per unit strain
    return {"strain_percent": strains.tolist(), "two_theta_deg": tt.tolist(),
            "sensitivity_deg_per_unit_strain": analytic.tolist(),
            "sensitivity_numeric_deg_per_unit_strain": numeric.tolist(), "d0_A": d0}


def factorial(material, hkl, strains, wavelengths) -> dict:
    """Full factorial grid over strain x wavelength."""
    if len(strains) * len(wavelengths) > MAX_POINTS:
        raise ValueError("factorial design too large")
    d0 = _d0(material, hkl)
    runs = [{"strain_percent": s, "wavelength_A": w, "two_theta_deg": float(two_theta(d0, s, w))}
            for s, w in itertools.product(strains, wavelengths)]
    return {"runs": runs, "n_runs": len(runs)}


def monte_carlo(material, hkl, strain_percent, strain_sigma_percent, wavelength, wavelength_sigma,
                n=2000, seed=0) -> dict:
    if not 10 <= n <= MAX_POINTS:
        raise ValueError("n must lie in 10..%d" % MAX_POINTS)
    d0 = _d0(material, hkl)
    rng = np.random.default_rng(seed)
    eps = rng.normal(strain_percent, strain_sigma_percent, n)
    lam = rng.normal(wavelength, wavelength_sigma, n)
    tt = two_theta(d0, eps, lam)
    t0 = float(two_theta(d0, strain_percent, wavelength))
    th = np.radians(t0 / 2)
    # first-order: u^2 = (2 tan th)^2 u_eps^2 + (2 tan th / lam)^2 u_lam^2  (degrees^2)
    lin = np.degrees(2 * np.tan(th)) * np.hypot(strain_sigma_percent / 100, wavelength_sigma / wavelength)
    return {"n": n, "seed": seed, "mean_deg": float(tt.mean()), "std_deg": float(tt.std(ddof=1)),
            "nominal_deg": t0, "linearised_std_deg": float(lin),
            "percentile_2p5_deg": float(np.percentile(tt, 2.5)), "percentile_97p5_deg": float(np.percentile(tt, 97.5))}
