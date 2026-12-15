"""Shared specimen representation and model-dependency tracking.

This is a parameter record, NOT a validated digital twin: nothing here has been calibrated against
physical measurements. Only reference structures with a stated source are supported.

Governing relations (isotropic affine strain, fixed fractional coordinates, no relaxation):
    a(eps) = a0 (1 + eps),  V(eps) = V0 (1 + eps)^3
    u(V) = 3 V0 (1 + eps)^2 u(eps)   (first-order propagation of the strain uncertainty)
Temperature does not change the lattice here: thermal expansion is not modelled.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from scientific.crystallography.references import REFERENCES

# model id -> (implemented, specimen fields it depends on)
MODELS: dict[str, tuple[bool, frozenset[str]]] = {
    "crystal-geometry": (True, frozenset({"material", "strain_percent"})),
    "kinematic-powder-v1": (True, frozenset({"material", "strain_percent"})),
    "xrd-peak-fit": (True, frozenset({"material", "strain_percent", "datasets"})),
    "deterministic-investigation": (True, frozenset({"material", "strain_percent", "datasets"})),
    "defect-thermodynamics": (False, frozenset({"material", "temperature_K", "defects"})),
    "quantum-spin-zeeman": (False, frozenset({"material", "magnetic_field_T", "defects", "temperature_K"})),
    "spectra-analysis": (False, frozenset({"datasets"})),
}
FIELDS = ("material", "temperature_K", "pressure_Pa", "strain_percent", "magnetic_field_T",
          "defects", "datasets", "strain_uncertainty_percent")


@dataclass(frozen=True)
class Specimen:
    specimen_id: str
    material: str = "Si"
    temperature_K: float = 295.0
    pressure_Pa: float = 101325.0
    strain_percent: float = 0.0
    strain_uncertainty_percent: float = 0.0
    magnetic_field_T: float = 0.0
    defects: tuple = field(default_factory=tuple)
    datasets: tuple = field(default_factory=tuple)

    def __post_init__(self):
        if self.material not in REFERENCES:
            raise ValueError(f"material '{self.material}' has no reference structure; supported: {sorted(REFERENCES)}")
        if not (self.temperature_K > 0 and np.isfinite(self.temperature_K)):
            raise ValueError("temperature_K must be positive and finite")
        if not (-3 <= self.strain_percent <= 3) or self.strain_uncertainty_percent < 0:
            raise ValueError("strain must lie in [-3, 3] percent with non-negative uncertainty")


def resolve(s: Specimen) -> dict:
    """Material description derived from the reference structure plus the specimen strain."""
    base = REFERENCES[s.material]()
    eps = s.strain_percent / 100
    structure = base.deform(np.eye(3) * (1 + eps))
    v0 = base.lattice.volume
    return {
        "specimen_id": s.specimen_id,
        "composition": dict(Counter(structure.species)),
        "structure": structure.name,
        "structure_source": base.source_type,
        "provenance": base.provenance,
        "lattice_parameters": structure.lattice.parameters,
        "volume_A3": structure.lattice.volume,
        "volume_uncertainty_A3": 3 * v0 * (1 + eps) ** 2 * s.strain_uncertainty_percent / 100,
        "positions_A": structure.cart.tolist(),
        "species": list(structure.species),
        "conditions": {"temperature_K": s.temperature_K, "pressure_Pa": s.pressure_Pa,
                       "magnetic_field_T": s.magnetic_field_T},
        "notes": ["Temperature and pressure do not alter the lattice: thermal expansion and compressibility are not modelled.",
                  "Parameter record only; not calibrated against measurements."],
    }


def stale_models(before: Specimen, after: Specimen) -> list[dict]:
    """Models whose inputs changed between two specimen states."""
    changed = [f for f in FIELDS if getattr(before, f) != getattr(after, f)]
    out = []
    for model, (implemented, deps) in MODELS.items():
        hit = sorted(deps.intersection(changed))
        if hit:
            out.append({"model": model, "implemented": implemented, "changed": hit})
    return out
