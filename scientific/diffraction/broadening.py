"""Size/strain analysis from fitted peak widths. Widths are FWHM in degrees 2theta; internally converted to radians.
Williamson-Hall: beta cos(theta) = K lambda/D + 4 eps sin(theta).
CAVEATS: K and breadth definition (FWHM vs integral breadth) change D by ~5-15%; isotropic strain/size assumed;
anisotropic broadening, stacking faults, dislocations (Warren-Averbach / Ungar) not modelled."""
from __future__ import annotations
import numpy as np
from scipy.optimize import brentq

D2R = np.pi / 180.0

def tch_eta(q):  # q = fL/Gamma
    return 1.36603 * q - 0.47719 * q ** 2 + 0.11116 * q ** 3

def tch_q_from_eta(eta):
    eta = float(np.clip(eta, 0.0, 1.0))
    if eta <= 0: return 0.0
    if eta >= 1: return 1.0
    return brentq(lambda q: tch_eta(q) - eta, 0.0, 1.0)

def tch_gamma(fg, fl):
    return (fg**5 + 2.69269*fg**4*fl + 2.42843*fg**3*fl**2 + 4.47163*fg**2*fl**3 + 0.07842*fg*fl**4 + fl**5) ** 0.2

def decompose_pv(fwhm, eta):
    """Thompson-Cox-Hastings: map pseudo-Voigt (Gamma, eta) -> Gaussian & Lorentzian FWHM (same units)."""
    q = tch_q_from_eta(eta)
    fl = q * fwhm
    if q >= 1: return 0.0, fl
    lo, hi = 0.0, fwhm
    f = lambda fg: tch_gamma(fg, fl) - fwhm
    fg = brentq(f, 1e-12, fwhm * 1.0000001) if f(1e-12) < 0 <= f(fwhm * 1.0000001) else 0.0
    return float(fg), float(fl)


def _wls_line(X, y, sig):
    W = 1.0 / np.asarray(sig) ** 2
    A = X * np.sqrt(W)[:, None]; b = y * np.sqrt(W)
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    beta = Vt.T @ ((U.T @ b) / s)
    cov = (Vt.T / s**2) @ Vt
    res = b - A @ beta
    dof = max(len(y) - X.shape[1], 1)
    chi2r = float(res @ res / dof)
    return beta, cov, chi2r, float(s[0] / s[-1]), res


def williamson_hall(two_theta_deg, fwhm_deg, fwhm_err_deg, wavelength_A, instrument=None, correction="gaussian", K=0.9):
    """Classical single-width WH. instrument: object with fwhm_g/fwhm_l (deg) or None.
    correction: 'gaussian' (quadrature), 'lorentzian' (subtraction), 'none'. Returns dict with D_nm, strain, covariance."""
    tt = np.asarray(two_theta_deg, float); w = np.asarray(fwhm_deg, float); e = np.asarray(fwhm_err_deg, float)
    warn = []
    if len(tt) < 3:
        warn.append("fewer than 3 peaks: size/strain not separable (identifiability lost)")
    if correction != "none" and instrument is None:
        raise ValueError("instrument model required for correction != 'none'")
    wi = np.zeros_like(w)
    if correction == "gaussian":
        wi = instrument.fwhm_g(tt); sq = w**2 - wi**2
        if np.any(sq <= 0): warn.append("observed width <= instrument width for some peaks (dropped)")
        keep = sq > 0
        ws = np.sqrt(np.where(keep, sq, 1.0)); es = np.where(keep, e * w / ws, np.inf)
    elif correction == "lorentzian":
        wi = instrument.fwhm_l(tt) + instrument.fwhm_g(tt); ws = w - wi; keep = ws > 0; es = np.where(keep, e, np.inf)
        if np.any(~keep): warn.append("observed width <= instrument width for some peaks (dropped)")
    else:
        ws, es, keep = w, e, np.ones(len(w), bool)
    th = np.radians(tt[keep] / 2)
    if keep.sum() < 2:
        return {"ok": False, "warnings": warn + ["fewer than 2 usable peaks"]}
    y = ws[keep] * D2R * np.cos(th); sy = es[keep] * D2R * np.cos(th)
    X = np.column_stack([np.ones(keep.sum()), 4 * np.sin(th)])
    beta, cov, chi2r, cond, res = _wls_line(X, y, sy)
    inter, eps = beta
    # Scale by chi2r when > 1: absorbs underestimated widths errors / model discrepancy (documented choice).
    cov = cov * max(chi2r, 1.0)
    out = {"ok": True, "method": "williamson-hall", "n_peaks_used": int(keep.sum()), "K": K, "correction": correction,
           "intercept_rad": float(inter), "strain": float(eps), "strain_err": float(np.sqrt(cov[1, 1])),
           "chi2_red": chi2r, "condition_number": cond,
           "corr_intercept_strain": float(cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])), "warnings": warn}
    if inter > 0:
        D = K * wavelength_A / inter / 10.0
        out["size_nm"] = float(D); out["size_err_nm"] = float(D * np.sqrt(cov[0, 0]) / inter)
    else:
        out["size_nm"] = None; out["size_err_nm"] = None
        warn.append("non-positive intercept: size unresolvable (> instrument-limited); only a lower bound exists")
    if eps < 0: warn.append("negative strain slope is unphysical: width model inadequate or noise-dominated")
    if cond > 30: warn.append(f"design matrix condition number {cond:.0f}: size and strain are strongly correlated")
    return out


def separated_size_strain(two_theta_deg, fwhm_deg, eta, wavelength_A, instrument=None, K=0.9):
    """Approximate size and strain from unit-height pseudo-Voigt fits.

    TCH mixing fractions use unit-area components. For equal FWHM the
    integrated areas of unit-height Lorentzian and Gaussian components
    have a ratio of sqrt(pi ln 2), independent of the width.
    """
    tt = np.asarray(two_theta_deg, float)
    height_fraction = np.asarray(eta, float)
    lorentz_area = height_fraction * np.sqrt(np.pi * np.log(2))
    area_fraction = lorentz_area / (1 - height_fraction + lorentz_area)
    fg, fl = zip(*[decompose_pv(f, h) for f, h in zip(fwhm_deg, area_fraction)])
    fg, fl = np.array(fg), np.array(fl)
    gi = instrument.fwhm_g(tt) if instrument else 0 * tt
    li = instrument.fwhm_l(tt) if instrument else 0 * tt
    gs = np.sqrt(np.maximum(fg**2 - gi**2, 0)); ls = np.maximum(fl - li, 0)
    th = np.radians(tt / 2)
    warn = ["Assumes Lorentzian size and Gaussian strain broadening (model assumption, not verified by data)"]
    yl = ls * D2R * np.cos(th)
    pos = yl[yl > 0]
    out = {"ok": True, "method": "tch-separated", "K": K, "warnings": warn, "per_peak_size_nm": None}
    if len(pos):
        Ds = K * wavelength_A / yl[yl > 0] / 10.0
        out["per_peak_size_nm"] = Ds.tolist()
        inter = float(np.mean(pos)); out["size_nm"] = float(K * wavelength_A / inter / 10.0)
        out["size_err_nm"] = float(out["size_nm"] * np.std(pos, ddof=1) / np.sqrt(len(pos)) / inter) if len(pos) > 1 else None
    else:
        out["size_nm"] = None; out["size_err_nm"] = None; warn.append("no Lorentzian excess over instrument: size unresolved")
    x = 4 * np.sin(th); y = gs * D2R * np.cos(th)
    out["strain"] = float(np.sum(x * y) / np.sum(x * x))
    r = y - out["strain"] * x
    out["strain_err"] = float(np.sqrt(np.sum(r**2) / max(len(x) - 1, 1) / np.sum(x * x))) if len(x) > 1 else None
    out["n_peaks_used"] = int(len(tt))
    return out
