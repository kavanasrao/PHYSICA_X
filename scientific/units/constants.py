"""Centralised physical constants.

Exact SI-2019 defining constants are exact by definition. Non-exact quantities carry
a source label and must be versioned when updated.
"""
from __future__ import annotations
import math

CONSTANTS_VERSION = "SI2019-exact+local-1"

# Exact (SI 2019 defining constants)
h = 6.62607015e-34          # J s
kB = 1.380649e-23           # J/K
c = 299792458.0             # m/s
e = 1.602176634e-19         # C
hbar = h / (2.0 * math.pi)  # J s

ANGSTROM_M = 1e-10
EV_J = e

def energy_keV_to_wavelength_A(E_keV: float) -> float:
    """lambda = h c / E, returned in Angstrom."""
    if not (E_keV > 0 and math.isfinite(E_keV)):
        raise ValueError("energy must be positive and finite")
    return h * c / (E_keV * 1e3 * e) / ANGSTROM_M

# Tabulated (NOT exact) X-ray emission wavelengths in Angstrom.
# Commonly tabulated values; verify against Holzer et al., PRA 56, 4554 (1997)
# before publication use.
XRAY_LINES_A = {
    "CuKa1": 1.540593,
    "CuKa2": 1.544426,
    "CoKa1": 1.788965,
    "MoKa1": 0.709300,
}
