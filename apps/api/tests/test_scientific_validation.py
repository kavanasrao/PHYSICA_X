import numpy as np
import pytest
from fastapi.testclient import TestClient

from apps.api.app.main import app
from scientific.crystallography.references import REFERENCES
from scientific.diffraction.fitting import fit_pattern
from scientific.diffraction.powder import reflections
from scientific.diffraction.simulate import InstrumentModel, simulate_pattern


@pytest.mark.parametrize(("name", "hkl", "multiplicity"), [
    ("Si", (1, 1, 1), 8), ("C-diamond", (1, 1, 1), 8),
    ("Cu", (2, 0, 0), 6),
])
def test_powder_bragg_against_independent_cubic_formula(name, hkl, multiplicity):
    structure = REFERENCES[name]()
    wavelength = 1.540593
    expected = np.rad2deg(2 * np.arcsin(wavelength * np.linalg.norm(hkl) / (2 * structure.lattice.parameters["a"])))
    peak = next(peak for peak in reflections(structure, wavelength) if peak.hkl == hkl)
    assert peak.two_theta == pytest.approx(expected, abs=1e-10)
    assert peak.members == multiplicity


@pytest.mark.parametrize(("name", "size", "strain", "scale", "seed"), [
    ("Si", 30, .0018, 9e3, 11), ("Cu", 95, .0004, 4e4, 31),
    ("Cu", 55, .0009, 2e3, 19), ("C-diamond", 130, .0002, 3e4, 41),
])
def test_voigt_to_pseudo_voigt_recovery_across_conditions(name, size, strain, scale, seed):
    sample = REFERENCES[name]()
    wavelength = 1.540593
    reference = reflections(sample, wavelength, two_theta_min=20, two_theta_max=100)[0]
    angle = np.linspace(reference.two_theta - 1.4, reference.two_theta + 1.4, 231)
    synthetic = simulate_pattern(sample, angle, wavelengths=((wavelength, 1.0),),
                                 size_nm=size, strain=strain, scale=scale, seed=seed,
                                 instrument=InstrumentModel(W=.002), background=(20., 5.))
    result = fit_pattern(angle, synthetic["y"], sigma=synthetic["sigma"], wavelength=wavelength,
                         wavelength2=None, peaks_init=[{"x0": reference.two_theta}],
                         bg_order=2)
    assert result["ok"], result["warnings"]
    truth = synthetic["truth"]["peaks"][0]
    peak = result["peaks"][0]
    assert peak["two_theta"] == pytest.approx(truth["two_theta"], abs=.006)
    assert peak["fwhm"] == pytest.approx(truth["fwhm"], rel=.08)
    assert np.isfinite(result["jacobian_condition"])


def calibration_payload(angles):
    lines = []
    for angle in angles:
        t = np.tan(np.deg2rad(angle / 2))
        lines.append({"two_theta_deg": angle, "gaussian_deg": np.sqrt(.003*t*t-.001*t+.004+.015**2),
                      "lorentzian_deg": .034, "gaussian_sigma_deg": .0005, "lorentzian_sigma_deg": .001,
                      "intrinsic_gaussian_deg": .015, "intrinsic_lorentzian_deg": .009})
    return {"lines": lines, "source": "synthetic", "reference": "analytic Voigt line widths",
            "setup": "synthetic monochromatic scan", "wavelength_A": 1.540593}


def test_calibrate_instrument_and_report_correlations():
    result = TestClient(app).post("/api/v1/xrd/calibrate", json=calibration_payload([22, 38, 56, 73, 96, 117]))
    assert result.status_code == 200, result.text
    calibration = result.json()
    assert calibration["instrument"] == pytest.approx({"U_deg2": .003, "V_deg2": -.001, "W_deg2": .004, "lorentz_deg": .025})
    assert calibration["status"] == "estimated"
    assert calibration["inputs"]["source"] == "synthetic"
    assert calibration["valid_two_theta_deg"] == [22, 117]
    correlation = np.array(calibration["correlation"])
    np.testing.assert_allclose(np.diag(correlation), 1)
    assert correlation[0, 1] < -.8


def test_calibration_rejects_inadequate_angular_coverage():
    result = TestClient(app).post("/api/v1/xrd/calibrate", json=calibration_payload([35, 35.01, 35.02, 35.03, 35.04]))
    assert result.status_code == 422
    assert "Angular coverage" in result.json()["detail"]


def test_reference_uncertainty_propagates_to_instrument_profile():
    client = TestClient(app)
    payload = calibration_payload([22, 38, 56, 73, 96, 117])
    exact = client.post("/api/v1/xrd/calibrate", json=payload).json()
    for line in payload["lines"]:
        line.update(intrinsic_gaussian_sigma_deg=.002, intrinsic_lorentzian_sigma_deg=.003)
    uncertain = client.post("/api/v1/xrd/calibrate", json=payload).json()
    assert uncertain["instrument"] == pytest.approx(exact["instrument"])
    assert uncertain["lorentz_sigma_deg"] == pytest.approx(exact["lorentz_sigma_deg"] * np.sqrt(10))
    key = "profile_at_reference_lines"
    assert np.all(np.array(uncertain[key]["gaussian_sigma_deg"]) > exact[key]["gaussian_sigma_deg"])


def test_nacl_geometry_and_rock_salt_reflection_conditions():
    sample = REFERENCES["NaCl"]()
    assert sample.lattice.d_spacing([(2, 0, 0)])[0] == pytest.approx(5.6402 / 2)
    peaks = {peak.hkl: peak for peak in reflections(sample, 1.540593)}
    assert (1, 0, 0) not in peaks
    assert (2, 1, 0) not in peaks
    assert peaks[(1, 1, 1)].members == 8
    assert peaks[(2, 0, 0)].members == 6


def test_investigation_records_actual_fit_and_independent_checks():
    x = np.linspace(27, 30, 231)
    y = 15 + 650 * np.exp(-4 * np.log(2) * ((x - 28.48) / .17)**2)
    result = TestClient(app).post("/api/v1/agents/run", json={
        "crystal": {"strain_percent": 1},
        "scan": {"two_theta_deg": x.tolist(), "intensity": y.tolist(),
                 "centers_deg": [28.45], "source": "synthetic"},
    })
    assert result.status_code == 200, result.text
    events = result.json()["events"]
    assert len(events) == 5
    fit = events[3]["evidence"]["values"]
    assert fit["peaks"][0]["two_theta"] == pytest.approx(28.48, abs=1e-5)
    assert fit["attribution"] == "Unresolved"
    assert events[4]["evidence"]["values"]["invariants_pass"] is True
