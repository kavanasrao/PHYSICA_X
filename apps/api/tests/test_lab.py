import numpy as np
import pytest
from fastapi.testclient import TestClient

from apps.api.app.main import app

client = TestClient(app)


def test_silicon_strained_bragg_and_reciprocal_contract():
    wavelength = 1.540593
    scale = 1.01
    a = 5.431020511
    result = client.post("/api/v1/crystal/analyze", json={"strain_percent": 1}).json()
    assert result["model_id"] == "kinematic-powder-v1"
    assert result["volume_A3"] == pytest.approx((scale * a) ** 3, rel=1e-12)
    cell = np.array(result["lattice_A"])
    reciprocal = np.array(result["reciprocal_inv_A"])
    np.testing.assert_allclose(cell @ reciprocal.T, 2 * np.pi * np.eye(3), atol=1e-12)
    peak = next(p for p in result["reflections"] if p["hkl"] == [1, 1, 1])
    expected = 2 * np.degrees(np.arcsin(wavelength * np.sqrt(3) / (2 * a * scale)))
    assert peak["two_theta"] == pytest.approx(expected, abs=1e-10)
    assert peak["two_theta"] < peak["reference_two_theta"]


def test_noncubic_cif_reflection_indices_match_reciprocal_spacing():
    cif = """data_test
_cell_length_a 4
_cell_length_b 6
_cell_length_c 8
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_IT_number 1
loop_
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si 0 0 0
"""
    response = client.post("/api/v1/crystal/analyze", json={"cif": cif})
    assert response.status_code == 200
    crystal = response.json()
    assert crystal["structure_source"] == "user_supplied"
    for peak in crystal["reflections"]:
        g = np.asarray(peak["hkl"]) @ np.asarray(crystal["reciprocal_inv_A"])
        assert peak["d"] == pytest.approx(2 * np.pi / np.linalg.norm(g), rel=1e-6)
    assert client.post("/api/v1/crystal/analyze", json={"cif": cif.replace("number 1", "number 227")}).status_code == 422


def test_xrd_fit_independent_analytic_gaussian():
    angle = np.linspace(27, 30, 301)
    center, width = 28.48, 0.17
    counts = 15 + 650 * np.exp(-4 * np.log(2) * ((angle - center) / width) ** 2)
    response = client.post("/api/v1/xrd/fit", json={
        "two_theta_deg": angle.tolist(), "intensity": counts.tolist(),
        "centers_deg": [28.45], "source": "synthetic",
    })
    assert response.status_code == 200
    fit = response.json()
    assert fit["status"] == "converged"
    assert fit["peaks"][0]["two_theta"] == pytest.approx(center, abs=1e-5)
    assert fit["peaks"][0]["fwhm"] == pytest.approx(width, abs=1e-5)
    assert fit["peaks"][0]["two_theta_err"] is None
    assert fit["chi2_red"] is None
    assert fit["rmse"] < 1e-3
    np.testing.assert_allclose(counts - fit["y_calc"], fit["residual"], atol=1e-12)


def test_rejects_invalid_scans_and_anonymous_private_access():
    payload = {"two_theta_deg": list(range(40, 20, -1)), "intensity": list(range(20)),
               "centers_deg": [25], "source": "measured"}
    assert client.post("/api/v1/xrd/fit", json=payload).status_code == 422
    assert client.post("/api/v1/crystal/analyze", json={"strain_percent": 10}).status_code == 422
    assert client.get("/api/v1/projects").status_code == 401
    assert client.post("/api/v1/projects", json={"name": "Test", "snapshot": {}}).status_code == 401


def test_site_metadata_consistent_with_cartesian_positions():
    r = client.post("/api/v1/crystal/analyze", json={"strain_percent": 2}).json()
    cart = np.array(r["positions_A"])
    frac = np.array(r["fractional"])
    np.testing.assert_allclose(frac @ np.array(r["lattice_A"]), cart, atol=1e-12)  # r = fA, strained
    assert set(r["atomic_numbers"]) == {14} and len(r["atomic_numbers"]) == len(cart)
