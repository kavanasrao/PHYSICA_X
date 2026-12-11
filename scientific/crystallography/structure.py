from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
import spglib
from .lattice import Lattice

_Z = {"H":1,"He":2,"Li":3,"Be":4,"B":5,"C":6,"N":7,"O":8,"F":9,"Ne":10,"Na":11,"Mg":12,"Al":13,"Si":14,"P":15,
      "S":16,"Cl":17,"Ar":18,"K":19,"Ca":20,"Ti":22,"Fe":26,"Ni":28,"Cu":29,"Zn":30,"Ga":31,"Ge":32,"As":33,
      "Mo":42,"Ag":47,"Sn":50,"W":74,"Au":79,"Pt":78,"Mo":42}
def atomic_number(sym: str) -> int:
    if sym not in _Z:
        raise ValueError(f"element '{sym}' not in local table")
    return _Z[sym]


@dataclass(frozen=True)
class Structure:
    lattice: Lattice
    frac: np.ndarray            # (N,3) fractional coordinates
    species: tuple              # N element symbols
    name: str = ""
    source_type: str = "illustrative"   # measured|literature|calculated|synthetic|illustrative...
    provenance: str = ""
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        f = np.asarray(self.frac, dtype=float).reshape(-1, 3)
        if len(f) != len(self.species) or len(f) == 0:
            raise ValueError("frac/species length mismatch or empty")
        if not np.all(np.isfinite(f)):
            raise ValueError("non-finite coordinates")
        object.__setattr__(self, "frac", f)
        object.__setattr__(self, "species", tuple(self.species))

    @property
    def cart(self) -> np.ndarray:
        return self.frac @ self.lattice.matrix

    def deform(self, F) -> "Structure":
        """Affine deformation: fractional coordinates preserved (unrelaxed, no internal relaxation)."""
        return Structure(self.lattice.deform(F), self.frac, self.species, self.name + " (deformed, unrelaxed)",
                         "calculated", self.provenance, dict(self.meta))

    def supercell(self, n) -> "Structure":
        n = np.asarray(n, dtype=int)
        lat = self.lattice.supercell(n)
        shifts = np.array([[i, j, k] for i in range(n[0]) for j in range(n[1]) for k in range(n[2])], float)
        fr = (self.frac[None, :, :] + shifts[:, None, :]).reshape(-1, 3) / n
        sp = self.species * len(shifts)
        return Structure(lat, fr, sp, f"{self.name} {tuple(n)} supercell", self.source_type, self.provenance, dict(self.meta))

    def symmetry(self, symprec: float = 1e-5) -> dict:
        nums = [atomic_number(s) for s in self.species]
        cell = (self.lattice.matrix, self.frac % 1.0, nums)
        ds = spglib.get_symmetry_dataset(cell, symprec=symprec)
        if ds is None:
            return {"spacegroup_number": None, "symbol": None, "n_operations": 0}
        g = lambda k: getattr(ds, k) if hasattr(ds, k) else ds[k]
        return {"spacegroup_number": int(g("number")), "symbol": g("international"),
                "n_operations": len(g("rotations")), "symprec": symprec}

    def neighbors(self, cutoff: float):
        """Periodic neighbour list: list of (i, j, distance) with i<=j images included once per ordered pair."""
        M = self.lattice.matrix
        # image range from face spacing
        inv = np.linalg.inv(M)
        rng = [int(np.ceil(cutoff * np.linalg.norm(inv[:, k]))) + 1 for k in range(3)]
        shifts = np.array([[i, j, k] for i in range(-rng[0], rng[0]+1) for j in range(-rng[1], rng[1]+1)
                           for k in range(-rng[2], rng[2]+1)], float)
        cart = self.cart
        out = []
        for i in range(len(cart)):
            for j in range(len(cart)):
                d = np.linalg.norm(cart[j] + shifts @ M - cart[i], axis=1)
                for dd in d[(d > 1e-8) & (d <= cutoff)]:
                    out.append((i, j, float(dd)))
        return out

    def coordination(self, cutoff: float):
        """Coordination count per atom within cutoff (A)."""
        n = np.zeros(len(self.species), int)
        for i, _, _ in self.neighbors(cutoff):
            n[i] += 1
        return n

    def rdf(self, rmax=8.0, nbins=160):
        """Periodic RDF g(r) normalised to ideal-gas density of the cell. Returns (r, g)."""
        nb = self.neighbors(rmax)
        edges = np.linspace(0, rmax, nbins + 1)
        h, _ = np.histogram([d for _, _, d in nb], bins=edges)
        N, V = len(self.species), self.lattice.volume
        shell = 4 / 3 * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
        g = h / (N * (N / V) * shell)
        return 0.5 * (edges[1:] + edges[:-1]), g

    def to_dict(self):
        return {"name": self.name, "lattice_matrix": self.lattice.matrix.tolist(),
                "lattice_parameters": self.lattice.parameters, "volume_A3": self.lattice.volume,
                "frac": self.frac.tolist(), "species": list(self.species), "source_type": self.source_type,
                "provenance": self.provenance, "meta": self.meta}
