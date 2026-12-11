"""Lattice geometry. Convention: rows of `matrix` are real-space vectors a1,a2,a3 (Angstrom).
Reciprocal vectors include 2*pi: b_i . a_j = 2*pi*delta_ij.  d = 2*pi/|G|.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np

TWO_PI = 2.0 * np.pi


@dataclass(frozen=True)
class Lattice:
    matrix: np.ndarray  # (3,3) Angstrom, rows = a_i

    def __post_init__(self):
        m = np.asarray(self.matrix, dtype=float)
        if m.shape != (3, 3) or not np.all(np.isfinite(m)):
            raise ValueError("lattice matrix must be a finite 3x3 array")
        if abs(np.linalg.det(m)) < 1e-9:
            raise ValueError("lattice vectors are (nearly) linearly dependent")
        object.__setattr__(self, "matrix", m)

    @classmethod
    def from_parameters(cls, a, b, c, alpha=90.0, beta=90.0, gamma=90.0) -> "Lattice":
        if min(a, b, c) <= 0:
            raise ValueError("cell lengths must be positive")
        al, be, ga = np.radians([alpha, beta, gamma])
        ca, cb, cg, sg = np.cos(al), np.cos(be), np.cos(ga), np.sin(ga)
        if abs(sg) < 1e-12:
            raise ValueError("gamma gives degenerate cell")
        cy = (ca - cb * cg) / sg
        arg = 1.0 - cb * cb - cy * cy
        if arg <= 0:
            raise ValueError("angles do not define a valid cell")
        return cls(np.array([[a, 0, 0], [b * cg, b * sg, 0], [c * cb, c * cy, c * np.sqrt(arg)]]))

    @classmethod
    def cubic(cls, a: float) -> "Lattice":
        return cls.from_parameters(a, a, a)

    @property
    def volume(self) -> float:
        """V = |a1 . (a2 x a3)| (A^3)."""
        a1, a2, a3 = self.matrix
        return float(abs(np.dot(a1, np.cross(a2, a3))))

    @property
    def reciprocal(self) -> np.ndarray:
        """Rows b_i = 2*pi (a_j x a_k)/(a1.(a2 x a3)), via inverse (no explicit formula drift)."""
        a1, a2, a3 = self.matrix
        v = np.dot(a1, np.cross(a2, a3))
        return TWO_PI * np.array([np.cross(a2, a3), np.cross(a3, a1), np.cross(a1, a2)]) / v

    @property
    def parameters(self) -> dict:
        a1, a2, a3 = self.matrix
        la, lb, lc = (np.linalg.norm(x) for x in (a1, a2, a3))
        ang = lambda u, v: float(np.degrees(np.arccos(np.clip(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)), -1, 1))))
        return {"a": float(la), "b": float(lb), "c": float(lc),
                "alpha": ang(a2, a3), "beta": ang(a1, a3), "gamma": ang(a1, a2)}

    def G_vectors(self, hkl) -> np.ndarray:
        hkl = np.atleast_2d(np.asarray(hkl, dtype=float))
        return hkl @ self.reciprocal

    def d_spacing(self, hkl) -> np.ndarray:
        """d_hkl = 2*pi/|G_hkl| (Angstrom). Raises for (000)."""
        G = np.linalg.norm(self.G_vectors(hkl), axis=1)
        if np.any(G == 0):
            raise ValueError("d-spacing undefined for (000)")
        return TWO_PI / G

    def deform(self, F) -> "Lattice":
        """a'_i = F a_i  (F: 3x3 deformation gradient). Must have det>0."""
        F = np.asarray(F, dtype=float)
        if F.shape != (3, 3) or not np.all(np.isfinite(F)):
            raise ValueError("F must be finite 3x3")
        if np.linalg.det(F) <= 0:
            raise ValueError("deformation gradient must have positive determinant")
        return Lattice(self.matrix @ F.T)

    def supercell(self, n) -> "Lattice":
        n = np.asarray(n, dtype=int)
        if n.shape != (3,) or np.any(n < 1):
            raise ValueError("supercell multipliers must be 3 positive integers")
        return Lattice(self.matrix * n[:, None])


def strain_to_F(eps) -> np.ndarray:
    """Small-strain tensor (symmetric) -> F = I + eps (rotation-free). Valid for |eps| << 1."""
    eps = np.asarray(eps, dtype=float)
    if eps.shape != (3, 3) or not np.allclose(eps, eps.T, atol=1e-14):
        raise ValueError("strain tensor must be symmetric 3x3")
    return np.eye(3) + eps


def voigt_to_strain(e6) -> np.ndarray:
    """Voigt (xx,yy,zz,yz,xz,xy) with TENSOR shear components eps_ij (not engineering gamma)."""
    xx, yy, zz, yz, xz, xy = e6
    return np.array([[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]], dtype=float)
