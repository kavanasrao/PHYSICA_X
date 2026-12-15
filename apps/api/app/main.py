from dataclasses import asdict
from hashlib import sha256
from typing import Annotated, Literal

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from scientific.crystallography.cif import parse_cif
from scientific.crystallography.references import silicon
from scientific.crystallography.structure import atomic_number
from scientific.diffraction.fitting import fit_pattern
from scientific.diffraction.calibration import ReferenceLine, calibrate_reference
from scientific.diffraction.powder import reflections
from .projects import router as project_router
from .research import router as research_router
from .investigation import Investigation, run_investigation

from .limits import BodyLimit, bounded_job

app = FastAPI(title="PHYSICA-X", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(BodyLimit)
API = "/api/v1"
app.include_router(project_router, prefix=API)
app.include_router(research_router, prefix=API)
Finite = Annotated[float, Field(allow_inf_nan=False)]
Angle = Annotated[float, Field(gt=0, lt=179, allow_inf_nan=False)]
Wavelength = Annotated[float, Field(ge=0.5, le=5, allow_inf_nan=False)]


class LabInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CrystalInput(LabInput):
    wavelength_A: Wavelength = 1.540593
    strain_percent: float = Field(default=0, ge=-3, le=3)
    cif: str | None = Field(default=None, min_length=1, max_length=32768)


class FitInput(LabInput):
    two_theta_deg: list[Angle] = Field(min_length=20, max_length=5000)
    intensity: list[Finite] = Field(min_length=20, max_length=5000)
    sigma: list[Annotated[float, Field(gt=0, allow_inf_nan=False)]] | None = Field(default=None, max_length=5000)
    centers_deg: list[Angle] = Field(min_length=1, max_length=8)
    wavelength_A: Wavelength = 1.540593
    source: Literal["measured", "synthetic"]


Width = Annotated[float, Field(ge=0, le=10, allow_inf_nan=False)]
WidthError = Annotated[float, Field(ge=1e-9, le=10, allow_inf_nan=False)]


class CalibrationLine(LabInput):
    two_theta_deg: Angle
    gaussian_deg: Width
    lorentzian_deg: Width
    gaussian_sigma_deg: WidthError
    lorentzian_sigma_deg: WidthError
    intrinsic_gaussian_deg: Width
    intrinsic_lorentzian_deg: Width
    intrinsic_gaussian_sigma_deg: Width | None = None
    intrinsic_lorentzian_sigma_deg: Width | None = None


class CalibrationInput(LabInput):
    lines: list[CalibrationLine] = Field(min_length=5, max_length=40)
    source: Literal["measured", "synthetic"]
    reference: str = Field(min_length=1, max_length=200)
    setup: str = Field(min_length=1, max_length=200)
    wavelength_A: Wavelength


class InvestigationInput(LabInput):
    crystal: CrystalInput
    scan: FitInput


@app.get(f"{API}/health")
def health():
    return {"status": "ok"}


@app.get(f"{API}/ready")
def ready():
    return {"status": "ready", "scope": "deterministic laboratory"}


@app.get(f"{API}/capabilities")
def capabilities():
    return {"crystal": ["silicon", "cif", "isotropic_affine_strain", "powder_reflections"],
            "xrd": ["single_wavelength_pseudo_voigt_fit", "reference_line_ipf_calibration"]}


@app.post(f"{API}/xrd/calibrate")
@bounded_job
def calibrate(inputs: CalibrationInput):
    try:
        result = calibrate_reference([ReferenceLine(**line.model_dump()) for line in inputs.lines])
    except (ValueError, np.linalg.LinAlgError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {**result, "inputs": inputs.model_dump(), "model_id": "caglioti-constant-lorentz-v1"}


@app.post(f"{API}/crystal/analyze")
@bounded_job
def analyze(inputs: CrystalInput):
    try:
        base = parse_cif(inputs.cif, max_site_operations=512) if inputs.cif else silicon()
        # Bound reflection enumeration and scattering work before invoking the engine.
        lengths = np.linalg.norm(base.lattice.matrix, axis=1)
        bins = 2 * np.ceil(lengths * 2.06 / inputs.wavelength_A) + 1
        if len(base.species) > 128 or np.prod(bins) * len(base.species) > 2_000_000:
            raise ValueError("Cell exceeds the interactive diffraction budget")
        if np.linalg.cond(base.lattice.matrix) > 1e4:
            raise ValueError("Cell lattice is ill-conditioned")
        structure = base.deform(np.eye(3) * (1 + inputs.strain_percent / 100))
        reference = reflections(base, inputs.wavelength_A, two_theta_max=120)
        calculated = reflections(structure, inputs.wavelength_A, two_theta_max=120)
    except (ValueError, OverflowError, KeyError, IndexError, ZeroDivisionError) as exc:
        raise HTTPException(422, str(exc)) from exc

    base_angles = {peak.hkl: peak.two_theta for peak in reference}
    return {
        "model_id": "kinematic-powder-v1",
        "source": "calculated",
        "structure_source": "user_supplied" if inputs.cif else base.source_type,
        "provenance": base.provenance,
        "cif_sha256": sha256(inputs.cif.encode()).hexdigest() if inputs.cif else None,
        "wavelength_A": inputs.wavelength_A,
        "strain_percent": inputs.strain_percent,
        "volume_A3": structure.lattice.volume,
        "lattice_A": structure.lattice.matrix.tolist(),
        "reciprocal_inv_A": structure.lattice.reciprocal.tolist(),
        "positions_A": structure.cart.tolist(),
        "species": list(structure.species),
        "atomic_numbers": [atomic_number(x) for x in structure.species],
        "fractional": structure.frac.tolist(),
        "reflections": [{**asdict(peak), "reference_two_theta": base_angles.get(peak.hkl)}
                        for peak in calculated],
        "uncertainty": None,
        "assumptions": [
            "Rotation-free affine deformation with fixed fractional coordinates.",
            "Kinematic powder intensities with unpolarized Bragg-Brentano geometry.",
            "Texture, absorption, anomalous scattering and thermal displacement omitted.",
        ],
    }


@app.post(f"{API}/xrd/fit")
@bounded_job
def fit(inputs: FitInput):
    x = np.asarray(inputs.two_theta_deg)
    y = np.asarray(inputs.intensity)
    steps = np.diff(x)
    if len(y) != len(x) or (inputs.sigma is not None and len(inputs.sigma) != len(x)):
        raise HTTPException(422, "Angle, intensity and supplied sigma must have equal length")
    if steps.min() <= 0:
        raise HTTPException(422, "Angles must be strictly increasing")
    centers = sorted(inputs.centers_deg)
    if (centers[0] <= x[0] or centers[-1] >= x[-1] or len(set(centers)) != len(centers)
            or len(x) <= 5 + 4 * len(centers)):
        raise HTTPException(422, "Supply distinct interior peak centers and enough observations for the fit")
    if y.max() <= 0 or y.max() == y.min() or np.max(np.abs(y)) > 1e15:
        raise HTTPException(422, "Intensity needs positive peak contrast within the supported numerical range")
    if inputs.sigma is not None and min(inputs.sigma) < 1e-12:
        raise HTTPException(422, "Sigma is below the supported numerical range")
    # Unit weights are explicit when the measurement uncertainties are unknown.
    sigma = np.ones_like(x) if inputs.sigma is None else inputs.sigma
    try:
        result = fit_pattern(x, y, sigma=sigma, wavelength=inputs.wavelength_A, wavelength2=None,
                             peaks_init=[{"x0": c, "h": min(y.max(), (y.max() - y.min()) / 2)}
                                         for c in centers], max_nfev=120)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        raise HTTPException(422, "Fit could not be evaluated for these inputs") from exc
    condition = result["jacobian_condition"]
    identifiable = bool(np.isfinite(condition) and condition <= 1e12)
    result["jacobian_condition"] = condition if np.isfinite(condition) else None
    for peak in result["peaks"]:
        if inputs.sigma is None or not result["ok"] or not identifiable or peak["at_bound"]:
            for key in ("two_theta_err", "height_err", "fwhm_err", "eta_err", "cov_fwhm_eta"):
                peak[key] = None
    if inputs.sigma is None:
        result["chi2_red"] = None
        result["warnings"].append("Equal weights used. Measurement uncertainties are unknown.")
    result["warnings"].append("Peak widths combine sample and instrument effects. Size and microstrain are unresolved.")
    return {**result, "observed": inputs.intensity, "source": inputs.source,
            "model_id": "single-line-pseudo-voigt-v1",
            "status": "converged" if result["ok"] and identifiable else "inconclusive"}


@app.post(f"{API}/agents/run", response_model=Investigation)
@bounded_job
def investigate(inputs: InvestigationInput):
    return run_investigation(lambda: analyze.__wrapped__(inputs.crystal), lambda: fit.__wrapped__(inputs.scan),
                             inputs.scan.two_theta_deg, inputs.scan.source)
