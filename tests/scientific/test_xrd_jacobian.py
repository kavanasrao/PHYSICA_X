import numpy as np
import pytest
from numpy.polynomial.chebyshev import chebvander

from scientific.diffraction.fitting import _residual_jacobian, fit_pattern
from scientific.diffraction.scattering import f0


@pytest.mark.parametrize("doublet", [False, True])
def test_jacobian_against_complex_step_and_central_difference(doublet):
    rng = np.random.default_rng(21)
    wavelength, wavelength2, ratio = 1.540593, 1.544426, .5
    x = np.linspace(47, 48, 201)
    basis = chebvander(2 * (x - x.min()) / np.ptp(x) - 1, 3)
    sigma = rng.uniform(.4, 3, len(x))

    def residual(parameters):
        values = basis @ parameters[:4]
        for center, height, width, eta in parameters[4:].reshape(-1, 4):
            centers = [center]
            weights = [1.]
            if doublet:
                shifted = np.arcsin(wavelength2 / wavelength * np.sin(center * (np.pi / 360))) * (360 / np.pi)
                centers.append(shifted)
                weights.append(ratio)
            for position, weight in zip(centers, weights):
                z2 = ((x - position) * 2 / width)**2
                values += weight * height * ((1 - eta) * np.exp(-np.log(2) * z2) + eta / (1 + z2))
        return -values / sigma

    for _ in range(8):
        p = np.r_[rng.normal(size=4), 47.4, 40, rng.uniform(.04, .2), .0001,
                  47.46, 18, rng.uniform(.04, .2), .9999]
        jac = _residual_jacobian(x, p, basis, sigma, wavelength, wavelength2 if doublet else None, ratio)
        directions = np.eye(len(p))
        step = 1e-20
        complex_step = np.column_stack([residual(p + 1j * step * e).imag / step for e in directions])
        step = 1e-6
        central = np.column_stack([(residual(p + step * e) - residual(p - step * e)) / (2 * step)
                                   for e in directions])
        np.testing.assert_allclose(jac, complex_step, rtol=2e-10, atol=2e-9)
        np.testing.assert_allclose(jac, central, rtol=1e-5, atol=2e-6)


@pytest.mark.parametrize("width", [.04, .24])
def test_weighted_overlapping_peak_recovery(width):
    x = np.linspace(46.5, 48.5, 401)
    centers = [47.3, 47.48]
    y = np.full(len(x), 8.0)
    for center, height, mix in zip(centers, [120, 70], [.3, .7]):
        z2 = (2 * (x - center) / width)**2
        y += height * ((1 - mix) * np.exp(-np.log(2) * z2) + mix / (1 + z2))
    fit = fit_pattern(x, y, sigma=np.sqrt(y), wavelength2=None,
                      peaks_init=[{"x0": c + .005, "fwhm": width} for c in centers])
    assert fit["ok"]
    assert [p["two_theta"] for p in fit["peaks"]] == pytest.approx(centers, abs=1e-6)
    assert [p["fwhm"] for p in fit["peaks"]] == pytest.approx([width, width], abs=1e-6)


def test_sodium_chlorine_form_factor_forward_limits():
    assert float(f0("Na", 0)) == pytest.approx(11, abs=.01)
    assert float(f0("Cl", 0)) == pytest.approx(17, abs=.01)
    for symbol in ("Na", "Cl"):
        assert np.all(np.diff(f0(symbol, [0, .1, .2, .4, .7, 1])) < 0)


def test_narrow_peak_derivatives_against_decimal_reference():
    from decimal import Decimal, localcontext
    from scientific.diffraction.fitting import _peak_columns

    with localcontext() as context:
        context.prec = 60
        x = Decimal("47.405")
        p = list(map(Decimal, ("47.4", "150", ".01", ".000001")))
        step = Decimal("1e-24")

        def profile(parameters):
            center, height, width, eta = parameters
            z2 = (2 * (x - center) / width)**2
            return height * ((1 - eta) * (-Decimal(2).ln() * z2).exp() + eta / (1 + z2))

        expected = []
        for index in range(4):
            lo, hi = p.copy(), p.copy()
            lo[index] -= step
            hi[index] += step
            expected.append(float((profile(hi) - profile(lo)) / (2 * step)))
    derivative = _peak_columns(np.array([float(x)]), *map(float, p))[0]
    np.testing.assert_allclose(derivative, expected, rtol=4e-11, atol=1e-8)
