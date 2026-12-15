import numpy as np
import pytest
from fastapi.testclient import TestClient

from apps.api.app.main import app

client = TestClient(app)
base = {"specimen_id": "S-001", "material": "Si"}


def test_resolve_matches_analytic_strained_silicon():
    r = client.post("/api/v1/research/specimen/resolve",
                    json={**base, "strain_percent": 1, "strain_uncertainty_percent": 0.1}).json()
    a0 = 5.431020511
    assert r["composition"] == {"Si": 8}
    assert r["lattice_parameters"]["a"] == pytest.approx(a0 * 1.01, rel=1e-12)
    assert r["volume_A3"] == pytest.approx((a0 * 1.01) ** 3, rel=1e-12)
    # first-order propagation u(V) = 3 V0 (1+e)^2 u(e), checked against a central finite difference
    V = lambda e: (a0 * (1 + e)) ** 3
    fd = (V(0.011) - V(0.009)) / 0.002 * 0.001
    assert r["volume_uncertainty_A3"] == pytest.approx(fd, rel=1e-3)
    np.testing.assert_allclose(np.array(r["positions_A"])[1], np.array([0, .5, .5]) * a0 * 1.01, atol=1e-12)


def test_dependency_tracking_is_selective_and_honest():
    d = lambda **kw: client.post("/api/v1/research/specimen/diff",
                                 json={"before": base, "after": {**base, **kw}}).json()["stale_models"]
    strain = {m["model"] for m in d(strain_percent=0.5)}
    assert {"crystal-geometry", "kinematic-powder-v1", "xrd-peak-fit"} <= strain
    temp = d(temperature_K=400)
    assert "crystal-geometry" not in {m["model"] for m in temp}  # thermal expansion not modelled
    assert all(not m["implemented"] for m in temp)
    assert d(pressure_Pa=2e5) == []  # no implemented model depends on pressure
    assert d() == []


def test_rejects_unsupported_material_and_bad_ids():
    assert client.post("/api/v1/research/specimen/resolve", json={**base, "material": "Unobtainium"}).status_code == 422
    assert client.post("/api/v1/research/specimen/resolve", json={**base, "specimen_id": "../x"}).status_code == 422
    assert client.post("/api/v1/research/specimen/resolve", json={**base, "strain_percent": 9}).status_code == 422


def test_design_endpoint_modes_and_errors():
    s = client.post("/api/v1/research/design", json={"mode": "sweep", "points": 5}).json()
    assert len(s["two_theta_deg"]) == 5 and s["model_id"] == "bragg-peak-position-v1"
    m = client.post("/api/v1/research/design", json={"mode": "monte_carlo", "samples": 5000}).json()
    assert m["std_deg"] == pytest.approx(m["linearised_std_deg"], rel=0.05)
    f = client.post("/api/v1/research/design", json={"mode": "factorial", "points": 3, "wavelengths_A": [1.0, 1.54]}).json()
    assert f["n_runs"] == 6
    assert client.post("/api/v1/research/design", json={"mode": "sweep", "hkl": [9, 9, 9]}).status_code == 422
    assert client.post("/api/v1/research/design", json={"mode": "x"}).status_code == 422
