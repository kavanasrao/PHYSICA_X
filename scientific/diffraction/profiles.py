"""Peak profile functions. All widths are FWHM in the same units as x (2theta, degrees)."""
from __future__ import annotations
import numpy as np
from scipy.special import wofz

def gaussian(x, x0, fwhm):
    s = fwhm / (2 * np.sqrt(2 * np.log(2)))
    return np.exp(-0.5 * ((x - x0) / s) ** 2)          # unit height

def lorentzian(x, x0, fwhm):
    return 1.0 / (1.0 + (2 * (x - x0) / fwhm) ** 2)    # unit height

def pseudo_voigt(x, x0, fwhm, eta):
    """Unit-height pseudo-Voigt: eta*L + (1-eta)*G with common FWHM, 0<=eta<=1."""
    return eta * lorentzian(x, x0, fwhm) + (1 - eta) * gaussian(x, x0, fwhm)

def voigt(x, x0, fwhm_g, fwhm_l):
    """Exact unit-height Voigt via Faddeeva function."""
    sig = fwhm_g / (2 * np.sqrt(2 * np.log(2))); gam = fwhm_l / 2
    z = ((x - x0) + 1j * gam) / (sig * np.sqrt(2))
    z0 = (1j * gam) / (sig * np.sqrt(2))
    return np.real(wofz(z)) / np.real(wofz(z0))

def voigt_fwhm(fg, fl):
    """Olivero-Longbothum approximation (accurate to ~0.02%)."""
    return 0.5346 * fl + np.sqrt(0.2166 * fl ** 2 + fg ** 2)
