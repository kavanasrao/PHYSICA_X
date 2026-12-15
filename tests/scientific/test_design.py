import numpy as np
import pytest

from scientific.design.sweep import factorial, monte_carlo, sweep, two_theta

A = 5.431020511


def test_sweep_matches_closed_form_and_analytic_sensitivity():
    s = sweep("Si", (1, 1, 1), np.linspace(-1, 1, 9), 1.540593)
    d = A / np.sqrt(3)
    for e, tt in zip(s["strain_percent"], s["two_theta_deg"]):
        assert tt == pytest.approx(2 * np.degrees(np.arcsin(1.540593 / (2 * d * (1 + e / 100)))), abs=1e-10)
    np.testing.assert_allclose(s["sensitivity_deg_per_unit_strain"], s["sensitivity_numeric_deg_per_unit_strain"], rtol=1e-6)
    assert s["two_theta_deg"][0] > s["two_theta_deg"][-1]  # tensile strain lowers 2theta


def test_factorial_grid_and_bragg_domain():
    f = factorial("Si", (2, 2, 0), [0, 1], [1.0, 1.54])
    assert f["n_runs"] == 4
    with pytest.raises(ValueError):
        two_theta(1.0, 0, 3.0)  # lambda > 2d


def test_monte_carlo_agrees_with_linearised_propagation_and_is_reproducible():
    a = monte_carlo("Si", (1, 1, 1), 0, 0.05, 1.540593, 0.0005, n=20000, seed=7)
    assert a["std_deg"] == pytest.approx(a["linearised_std_deg"], rel=0.03)
    assert a["mean_deg"] == pytest.approx(a["nominal_deg"], abs=0.01)
    assert a == monte_carlo("Si", (1, 1, 1), 0, 0.05, 1.540593, 0.0005, n=20000, seed=7)


def test_forward_model_agrees_with_lattice_engine_deformation():
    from scientific.crystallography.references import silicon
    from scientific.crystallography.structure import Structure  # noqa: F401
    base = silicon()
    for e in (-2.0, 0.5, 3.0):
        d = base.lattice.deform(np.eye(3) * (1 + e / 100)).d_spacing([(2, 2, 0)])[0]
        assert two_theta(base.lattice.d_spacing([(2, 2, 0)])[0], e, 1.540593) == pytest.approx(
            2 * np.degrees(np.arcsin(1.540593 / (2 * d))), abs=1e-10)
