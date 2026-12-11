"""Reference structures. Each carries a source label; none is a measurement made here."""
from __future__ import annotations
import numpy as np
from .lattice import Lattice
from .structure import Structure

_FCC = [(0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0)]

def _diamond(sym, a, name, prov):
    pts = [p for p in _FCC] + [tuple(np.add(p, .25)) for p in _FCC]
    return Structure(Lattice.cubic(a), np.array(pts), (sym,) * 8, name, "literature", prov)

def silicon() -> Structure:
    # a = 5.431020511 A, CODATA 2018 recommended Si lattice parameter (22.5 C, vacuum)
    return _diamond("Si", 5.431020511, "Silicon (diamond cubic, Fd-3m)",
                    "a: CODATA 2018 recommended value for Si (5.431020511 A). Atomic positions: analytic diamond structure.")

def diamond_c() -> Structure:
    return _diamond("C", 3.5668, "Diamond (C, Fd-3m)", "a ~ 3.5668 A commonly tabulated; analytic diamond structure; verify before use.")

def copper() -> Structure:
    return Structure(Lattice.cubic(3.6149), np.array(_FCC), ("Cu",) * 4, "Copper (fcc, Fm-3m)", "literature",
                     "a ~ 3.6149 A commonly tabulated (room T); analytic fcc structure; verify before use.")

def nacl() -> Structure:
    cl = [(.5, .5, .5), (.5, 0, 0), (0, .5, 0), (0, 0, .5)]
    return Structure(Lattice.cubic(5.6402), np.array(_FCC + cl), ("Na",) * 4 + ("Cl",) * 4,
                     "Sodium chloride (rock salt, Fm-3m)", "literature",
                     "a ~ 5.640 A commonly tabulated; analytic rock-salt structure; verify before use.")

REFERENCES = {"Si": silicon, "C-diamond": diamond_c, "Cu": copper, "NaCl": nacl}
PLANNED = ["graphene", "MoS2", "hBN", "4H-SiC", "GaN"]  # not yet implemented
