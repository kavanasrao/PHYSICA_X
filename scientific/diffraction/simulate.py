"""Forward XRD pattern generator (SYNTHETIC data). Uses exact Voigt profiles (Faddeeva),
Ka1+Ka2 doublet and Chebyshev background — deliberately different from the pseudo-Voigt fitting model
so recovery tests are not self-consistent by construction."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from numpy.polynomial import chebyshev as C
from .powder import reflections
from .profiles import voigt, voigt_fwhm

RAD2DEG = 180.0 / np.pi

@dataclass(frozen=True)
class InstrumentModel:
    """Caglioti Gaussian FWHM^2 = U tan^2 th + V tan th + W (deg^2) plus constant Lorentzian FWHM (deg)."""
    U: float = 0.0; V: float = 0.0; W: float = 0.0; lorentz: float = 0.0

    def fwhm_g(self, two_theta_deg):
        t = np.tan(np.radians(np.asarray(two_theta_deg, float)) / 2)
        v = self.U * t ** 2 + self.V * t + self.W
        return np.sqrt(np.maximum(v, 0.0))

    def fwhm_l(self, two_theta_deg):
        return np.full_like(np.asarray(two_theta_deg, float), self.lorentz)


def simulate_pattern(structure, two_theta, wavelengths=((1.540593, 1.0), (1.544426, 0.5)), size_nm=None, strain=0.0,
                     instrument=InstrumentModel(W=0.0025), scherrer_K=0.9, scale=2.0e4, background=(50.0, -10.0, 5.0),
                     noise="poisson", seed=0, B_iso=0.0, strain_model="gaussian"):
    """Returns dict(two_theta, y, y_clean, background, sigma_true, truth). Counts model: y ~ Poisson(clean+bg).
    size_nm: crystallite size -> Lorentzian FWHM K*lambda/(D cos th). strain: 4*eps*tan th (Gaussian by default, or 'lorentzian').
    Peak height scales with I/FWHM_voigt (area-like), a crude area-conservation, not a calibrated intensity."""
    x = np.asarray(two_theta, float)
    l1 = wavelengths[0][0]
    refl = reflections(structure, l1, two_theta_max=float(x.max()) + 1.0, two_theta_min=max(float(x.min()) - 1.0, 1.0), B_iso=B_iso)
    y = np.zeros_like(x)
    peaks = []
    for r in refl:
        for lam, w in wavelengths:
            s = lam / (2 * r.d)
            if s >= 1: continue
            tt = 2 * np.degrees(np.arcsin(s)); th = np.radians(tt / 2)
            fg = float(instrument.fwhm_g(tt)); fl = float(instrument.fwhm_l(tt))
            if size_nm:
                fl = fl + scherrer_K * lam / (size_nm * 10.0 * np.cos(th)) * RAD2DEG
            sb = 4 * strain * np.tan(th) * RAD2DEG
            if strain_model == "gaussian":
                fg = float(np.hypot(fg, sb))
            elif strain_model == "lorentzian":
                fl = fl + sb
            else:
                raise ValueError("strain_model must be gaussian|lorentzian")
            tot = float(voigt_fwhm(fg, fl)) or 1e-3
            h = scale * w * r.intensity / 100.0 / tot
            y += h * (voigt(x, tt, max(fg, 1e-6), fl) if fl > 0 else voigt(x, tt, max(fg, 1e-6), 1e-9))
            if lam == l1:
                peaks.append({"hkl": r.hkl, "two_theta": tt, "fwhm_g": fg, "fwhm_l": fl, "fwhm": tot, "height": h})
    xn = 2 * (x - x.min()) / (x.max() - x.min()) - 1
    bg = C.chebval(xn, np.asarray(background, float))
    clean = y + bg
    rng = np.random.default_rng(seed)
    if noise == "poisson":
        obs = rng.poisson(np.maximum(clean, 0)).astype(float)
        sig = np.sqrt(np.maximum(obs, 1.0))
    elif noise == "none":
        obs = clean.copy(); sig = np.ones_like(x)
    else:
        raise ValueError("noise must be poisson|none")
    return {"two_theta": x, "y": obs, "y_clean": clean, "background": bg, "sigma": sig,
            "truth": {"size_nm": size_nm, "strain": strain, "instrument": instrument.__dict__, "peaks": peaks,
                      "seed": seed, "strain_model": strain_model, "source_type": "synthetic"}}
