"""Research Studio endpoints: shared specimen record and dependent-model tracking."""
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from scientific.materials.specimen import MODELS, Specimen, resolve, stale_models

router = APIRouter(prefix="/research", tags=["research"])
Finite = Annotated[float, Field(allow_inf_nan=False)]


class SpecimenInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    specimen_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    material: str = Field(default="Si", max_length=32)
    temperature_K: Finite = 295.0
    pressure_Pa: Finite = Field(default=101325.0, ge=0)
    strain_percent: Finite = 0.0
    strain_uncertainty_percent: Finite = Field(default=0.0, ge=0)
    magnetic_field_T: Finite = 0.0
    defects: list[str] = Field(default_factory=list, max_length=32)
    datasets: list[str] = Field(default_factory=list, max_length=32)

    def build(self) -> Specimen:
        data = self.model_dump()
        data["defects"], data["datasets"] = tuple(data["defects"]), tuple(data["datasets"])
        try:
            return Specimen(**data)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


class DiffInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    before: SpecimenInput
    after: SpecimenInput


@router.post("/specimen/resolve")
def resolve_specimen(inputs: SpecimenInput):
    return {**resolve(inputs.build()), "model_id": "specimen-record-v1", "source": "calculated"}


@router.post("/specimen/diff")
def diff_specimens(inputs: DiffInput):
    return {"stale_models": stale_models(inputs.before.build(), inputs.after.build())}


@router.get("/models")
def models():
    return {name: {"implemented": impl, "depends_on": sorted(deps)} for name, (impl, deps) in MODELS.items()}


from scientific.design import sweep as design  # noqa: E402

Hkl = Annotated[list[int], Field(min_length=3, max_length=3)]


class DesignInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: str = Field(pattern=r"^(sweep|factorial|monte_carlo)$")
    material: str = Field(default="Si", max_length=32)
    hkl: Hkl = [1, 1, 1]
    wavelength_A: Finite = Field(default=1.540593, ge=0.5, le=5)
    strain_percent: Finite = Field(default=0.0, ge=-3, le=3)
    strain_range_percent: list[Finite] = Field(default=[-1.0, 1.0], min_length=2, max_length=2)
    points: int = Field(default=21, ge=2, le=200)
    wavelengths_A: list[Finite] = Field(default=[1.540593], min_length=1, max_length=8)
    strain_sigma_percent: Finite = Field(default=0.05, ge=0, le=1)
    wavelength_sigma_A: Finite = Field(default=0.0005, ge=0, le=0.1)
    samples: int = Field(default=2000, ge=10, le=20000)
    seed: int = 0


@router.post("/design")
def run_design(i: DesignInput):
    hkl = tuple(i.hkl)
    lo, hi = i.strain_range_percent
    try:
        if i.mode == "sweep":
            out = design.sweep(i.material, hkl, [lo + (hi - lo) * k / (i.points - 1) for k in range(i.points)], i.wavelength_A)
        elif i.mode == "factorial":
            out = design.factorial(i.material, hkl, [lo + (hi - lo) * k / (i.points - 1) for k in range(min(i.points, 20))], i.wavelengths_A)
        else:
            out = design.monte_carlo(i.material, hkl, i.strain_percent, i.strain_sigma_percent, i.wavelength_A,
                                     i.wavelength_sigma_A, i.samples, i.seed)
    except (ValueError, KeyError, IndexError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {**out, "mode": i.mode, "model_id": "bragg-peak-position-v1", "source": "calculated",
            "assumptions": ["Isotropic affine strain, kinematic Bragg peak position only (no intensity or profile).",
                            "Uncertainty inputs are user-supplied independent Gaussian standard uncertainties."]}
