from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .scattering import structure_factor

@dataclass
class Reflection:
    hkl: tuple          # representative family member
    members: int        # multiplicity (number of hkl merged at this d)
    d: float            # A
    two_theta: float    # deg
    intensity: float    # relative, max=100
    F2: float

def lorentz_polarization(theta):
    """LP = (1+cos^2 2theta)/(sin^2 theta cos theta), unpolarised beam, no monochromator."""
    t = np.asarray(theta)
    return (1 + np.cos(2 * t) ** 2) / (np.sin(t) ** 2 * np.cos(t))

def reflections(structure, wavelength: float, two_theta_max: float = 150.0, two_theta_min: float = 5.0,
                B_iso: float = 0.0, d_tol: float = 1e-6, extinct_tol: float = 1e-8):
    """Kinematic powder reflections. Peaks with equal d (relative tol d_tol) merge (powder-indistinguishable).
    Intensity ∝ sum_members |F|^2 * LP. Texture, absorption, extinction, anomalous dispersion NOT modelled."""
    if wavelength <= 0:
        raise ValueError("wavelength must be positive")
    dmin = wavelength / (2 * np.sin(np.radians(min(two_theta_max, 179.0)) / 2))
    M = structure.lattice.matrix
    gram = M @ M.T
    cubic_metric = np.allclose(gram, np.eye(3) * gram[0, 0], rtol=1e-9, atol=1e-12)
    nmax = [int(np.ceil(np.linalg.norm(M[i]) / dmin)) for i in range(3)]
    rng = [np.arange(-n, n + 1) for n in nmax]
    hkl = np.array(np.meshgrid(*rng, indexing="ij")).reshape(3, -1).T
    hkl = hkl[np.any(hkl != 0, axis=1)]
    d = structure.lattice.d_spacing(hkl)
    sin_t = wavelength / (2 * d)
    keep = sin_t < 1.0
    hkl, d, sin_t = hkl[keep], d[keep], sin_t[keep]
    th = np.arcsin(sin_t)
    tt = 2 * np.degrees(th)
    m = (tt >= two_theta_min) & (tt <= two_theta_max)
    hkl, d, th, tt = hkl[m], d[m], th[m], tt[m]
    F = structure_factor(structure, hkl, d, B_iso)
    F2 = np.abs(F) ** 2
    I = F2 * lorentz_polarization(th)
    order = np.argsort(-d)
    groups = []
    for k in order:
        if groups and abs(d[k] - groups[-1]["d"]) / groups[-1]["d"] < d_tol:
            g = groups[-1]
        else:
            g = {"d": d[k], "I": 0.0, "F2": 0.0, "n": 0, "hkl": []}; groups.append(g)
        g["I"] += I[k]; g["F2"] += F2[k]; g["n"] += 1; g["hkl"].append(tuple(int(x) for x in hkl[k]))
    imax = max((g["I"] for g in groups), default=0.0)
    out = []
    for g in groups:
        if imax == 0 or g["I"] < extinct_tol * imax:
            continue  # systematic absence
        rep = max(g["hkl"], key=lambda t: (sum(x > 0 for x in t), sorted(map(abs, t), reverse=True), t))
        if cubic_metric:
            canonical = tuple(sorted(map(abs, rep), reverse=True))
            if canonical in g["hkl"]:
                rep = canonical
        out.append(Reflection(rep, g["n"], float(g["d"]), float(2 * np.degrees(np.arcsin(wavelength / (2 * g["d"])))),
                              float(100 * g["I"] / imax), float(g["F2"] / g["n"])))
    return out
