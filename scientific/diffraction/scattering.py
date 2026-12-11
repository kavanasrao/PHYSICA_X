"""X-ray atomic form factors, 4-Gaussian + c Cromer-Mann parametrisation:
f0(s) = sum a_i exp(-b_i s^2) + c,  s = sin(theta)/lambda [1/A].
Coefficients below are typed from the International Tables (Vol C, Table 6.1.1.4) as commonly reproduced.
STATUS: not machine-verified against the primary table; validated only indirectly (Si/Cu relative
intensities vs. tabulated powder patterns, see tests). Elements not listed raise an error (no silent fallback)."""
from __future__ import annotations
import numpy as np

FORM_FACTORS = {
    # Neutral atoms, compared coefficient by coefficient with the IUCr CORE_DIC.
    "Na": ([4.7626, 3.1736, 1.2674, 1.1128], [3.285, 8.8422, 0.3136, 129.424], 0.6760),
    "Cl": ([11.4604, 7.1964, 6.2556, 1.6455], [0.0104, 1.1662, 18.5194, 47.7784], -9.5574),
    "Si": ([6.2915, 3.0353, 1.9891, 1.5410], [2.4386, 32.3337, 0.6785, 81.6937], 1.1407),
    "Cu": ([13.3380, 7.1676, 5.6158, 1.6735], [3.5828, 0.2470, 11.3966, 64.8126], 1.1910),
    "C":  ([2.31, 1.02, 1.5886, 0.865], [20.8439, 10.2075, 0.5687, 51.6512], 0.2156),
}

def f0(symbol: str, s) -> np.ndarray:
    if symbol not in FORM_FACTORS:
        raise ValueError(f"no form-factor data for '{symbol}'; supported: {sorted(FORM_FACTORS)}")
    a, b, c = FORM_FACTORS[symbol]
    s2 = np.asarray(s, float) ** 2
    return sum(ai * np.exp(-bi * s2) for ai, bi in zip(a, b)) + c

def structure_factor(structure, hkl, d=None, B_iso: float = 0.0):
    """F_hkl = sum_j f_j exp(-B s^2) exp(2 pi i (h x + k y + l z)). Kinematic, no anomalous dispersion.
    hkl: (M,3); d: (M,) d-spacings in A. B_iso in A^2 (Debye-Waller, uniform)."""
    hkl = np.atleast_2d(np.asarray(hkl, float))
    if d is None:
        d = structure.lattice.d_spacing(hkl)
    s = 1.0 / (2.0 * np.asarray(d))
    phase = np.exp(2j * np.pi * (hkl @ structure.frac.T))  # (M,N)
    F = np.zeros(len(hkl), complex)
    for sym in set(structure.species):
        idx = [i for i, x in enumerate(structure.species) if x == sym]
        F += f0(sym, s) * phase[:, idx].sum(axis=1)
    return F * np.exp(-B_iso * s ** 2)
