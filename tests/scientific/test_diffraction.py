import numpy as np, pytest
from scientific.crystallography import REFERENCES, strain_to_F
from scientific.diffraction import *
from scientific.diffraction.scattering import f0
from scientific.diffraction.profiles import voigt, voigt_fwhm, pseudo_voigt
from scientific.diffraction.broadening import decompose_pv, tch_gamma

L1 = 1.540593
SI = REFERENCES["Si"]()

def test_bragg_positions_si():
    refl = {r.hkl: r for r in reflections(SI, L1, two_theta_max=100)}
    for hkl, ref in [((1,1,1), 28.442), ((2,2,0), 47.302), ((3,1,1), 56.122), ((4,0,0), 69.131), ((3,3,1), 76.377)]:
        assert refl[hkl].two_theta == pytest.approx(ref, abs=0.01)
    d = 5.431020511 / np.sqrt(3)
    assert refl[(1,1,1)].two_theta == pytest.approx(2*np.degrees(np.arcsin(L1/(2*d))), abs=1e-10)

def test_systematic_absences_and_multiplicity():
    refl = {r.hkl: r for r in reflections(SI, L1, two_theta_max=120)}
    for forbidden in [(1,0,0),(1,1,0),(2,0,0),(2,2,2),(4,2,0)]:   # diamond: mixed parity or h+k+l=4n+2 absent
        assert forbidden not in refl
    assert refl[(1,1,1)].members == 8 and refl[(2,2,0)].members == 12 and refl[(4,0,0)].members == 6

def test_diamond_structure_factor_analytic():
    # all-odd: |F|^2 = 32 f^2 ; h+k+l = 4n all even: |F|^2 = 64 f^2
    for hkl, fac in [((1,1,1), 32), ((3,1,1), 32), ((2,2,0), 64), ((4,0,0), 64)]:
        d = SI.lattice.d_spacing([hkl]); f = f0("Si", 1/(2*d))[0]
        F = structure_factor(SI, [hkl], d)[0]
        assert abs(F)**2 == pytest.approx(fac * f**2, rel=1e-10)

def test_si_intensity_ratios_plausible():
    # integrated-intensity ratios (heights in tabulated patterns are smaller at high angle because peaks broaden)
    refl = {r.hkl: r.intensity for r in reflections(SI, L1, two_theta_max=100)}
    assert 0.5 < refl[(2,2,0)]/100 < 0.75 and 0.3 < refl[(3,1,1)]/100 < 0.45 and refl[(4,0,0)] < 15

def test_form_factor_limits():
    assert float(f0("Si", 0.0)) == pytest.approx(14.0, abs=0.05)      # f(0) ~ Z
    assert float(f0("Cu", 0.0)) == pytest.approx(29.0, abs=0.05)
    with pytest.raises(ValueError): f0("Xx", 0.1)

def test_strain_shift_matches_differential_bragg():
    eps = 1e-3
    s2 = SI.deform(strain_to_F(eps*np.eye(3)))
    r0 = {r.hkl: r for r in reflections(SI, L1, two_theta_max=100)}
    r1 = {r.hkl: r for r in reflections(s2, L1, two_theta_max=100)}
    for hkl in [(1,1,1),(2,2,0),(3,1,1)]:
        th = np.radians(r0[hkl].two_theta/2)
        exact = 2*np.degrees(np.arcsin(np.sin(th)/(1+eps))) - r0[hkl].two_theta
        assert r1[hkl].two_theta - r0[hkl].two_theta == pytest.approx(exact, abs=1e-9)
        first_order = -2*np.tan(th)*eps*180/np.pi
        assert exact == pytest.approx(first_order, rel=2e-3)      # first-order formula valid for small strain

def test_voigt_profile():
    x = np.linspace(-5, 5, 20001)
    v = voigt(x, 0, 0.8, 0.5)
    half = x[v >= 0.5]; fw = half[-1] - half[0]
    assert fw == pytest.approx(voigt_fwhm(0.8, 0.5), rel=5e-4)
    assert v.max() == pytest.approx(1.0)
    assert np.allclose(voigt(x, 0, 0.8, 1e-9), np.exp(-4*np.log(2)*x**2/0.8**2), atol=1e-6)

def test_tch_roundtrip():
    for fg, fl in [(0.1, 0.05), (0.05, 0.2), (0.2, 0.2)]:
        G = tch_gamma(fg, fl)
        from scientific.diffraction.broadening import tch_eta
        eta = tch_eta(fl/G)
        g2, l2 = decompose_pv(G, eta)
        assert (g2, l2) == pytest.approx((fg, fl), rel=1e-6)

# ---------- Benchmark B: synthetic truth, mismatched generator (Voigt+Ka2) vs fit model (pseudo-Voigt) ----------
X = np.arange(20, 100, 0.02)

def _fit(sim, **kw):
    return fit_pattern(sim["two_theta"], sim["y"], sigma=sim["sigma"], **kw)

def _index_and_refine(fit, a0=5.431):
    refl = reflections(SI.deform(np.eye(3)), L1, two_theta_max=100)
    asg = assign_peaks(fit["peaks"], refl, 0.5)
    pk = [(fit["peaks"][i], r) for i, r in asg if r is not None]
    return pk, refine_cubic([p["two_theta"] for p, _ in pk], [p["two_theta_err"] for p, _ in pk],
                            [r.hkl for _, r in pk], L1, a0, fit_zero=True)

@pytest.mark.parametrize("a_true", [5.431020511, 5.4350, 5.4260])
def test_lattice_parameter_recovery(a_true):
    from scientific.crystallography import Lattice
    from scientific.crystallography.structure import Structure
    st_ = Structure(Lattice.cubic(a_true), SI.frac, SI.species)
    sim = simulate_pattern(st_, X, size_nm=80, strain=5e-4, instrument=InstrumentModel(W=0.003, lorentz=0.01), seed=11)
    f = _fit(sim); assert f["ok"] and f["chi2_red"] < 2.5
    pk, ref = _index_and_refine(f)
    assert len(pk) >= 6
    assert abs(ref["a"] - a_true) < max(5 * ref["a_err"], 1e-4)
    assert ref["a_err"] < 5e-4                                   # precision is real, not inflated to pass

def test_zero_shift_recovery_is_separable_from_lattice():
    sim = simulate_pattern(SI, X + 0.05, size_nm=80, instrument=InstrumentModel(W=0.003), seed=3)  # +0.05 deg detector offset
    sim["two_theta"] = X                                          # axis is mislabelled -> apparent zero shift
    f = _fit(sim); pk, ref = _index_and_refine(f)
    assert abs(ref["a"] - 5.431020511) < 5 * ref["a_err"] + 1e-4
    assert abs(ref["delta_deg"] - (-0.05)) < 5 * ref["delta_err_deg"] + 5e-3 or abs(ref["delta_deg"] - 0.05) < 5 * ref["delta_err_deg"] + 5e-3

def test_noise_free_fit_residual_is_small_but_nonzero_model_mismatch():
    sim = simulate_pattern(SI, X, size_nm=60, instrument=InstrumentModel(W=0.003), noise="none")
    f = fit_pattern(X, sim["y"], sigma=np.maximum(np.sqrt(sim["y"]), 1))
    assert f["Rwp_percent"] < 3.0                                   # pseudo-Voigt approximates Voigt well, not exactly

def test_size_strain_recovery_with_instrument_correction():
    inst = InstrumentModel(W=0.002, lorentz=0.0)
    D_true, e_true = 40.0, 1.5e-3
    sim = simulate_pattern(SI, X, size_nm=D_true, strain=e_true, instrument=inst, seed=5, scale=8e4)
    f = _fit(sim); assert f["ok"]
    pk = f["peaks"]
    tt = [p["two_theta"] for p in pk]; w = [p["fwhm"] for p in pk]; we = [p["fwhm_err"] for p in pk]; eta = [p["eta"] for p in pk]
    sep = separated_size_strain(tt, w, eta, L1, inst)
    assert abs(sep["size_nm"] - D_true) / D_true < 0.20, sep
    assert abs(sep["strain"] - e_true) / e_true < 0.30, sep
    wh = williamson_hall(tt, w, we, L1, inst, "gaussian")
    assert wh["ok"] and wh["strain"] > 0   # classical WH (single-width) is biased for mixed profiles; only sign + range asserted
    assert 0.2 * D_true < wh["size_nm"] < 5 * D_true

def test_identifiability_flag_when_strain_and_size_degenerate():
    # two close peaks only -> WH must warn about conditioning / too few peaks
    wh = williamson_hall([28.4, 47.3], [0.2, 0.25], [0.005, 0.005], L1, InstrumentModel(), "none")
    assert any("fewer than 3" in m for m in wh["warnings"])
    wh3 = williamson_hall([28.4, 28.9, 29.4], [0.2, 0.2, 0.2], [0.005]*3, L1, InstrumentModel(), "none")
    assert wh3["condition_number"] > 30 and any("condition" in m for m in wh3["warnings"])

def test_input_validation():
    with pytest.raises(ValueError): fit_pattern([1,2,3], [1,2,3])
    x = np.linspace(20, 90, 500); y = np.ones(500); y[10] = np.nan
    with pytest.raises(ValueError): fit_pattern(x, y)
    with pytest.raises(ValueError): fit_pattern(x[::-1], np.ones(500))
    with pytest.raises(ValueError): williamson_hall([30,40,50],[.1,.1,.1],[.01]*3, L1, None, "gaussian")

def test_flat_noise_gives_no_peaks():
    rng = np.random.default_rng(0); x = np.arange(20, 80, 0.02)
    f = fit_pattern(x, rng.poisson(100, len(x)).astype(float))
    assert f["ok"] is False and "no peaks" in f["error"]
