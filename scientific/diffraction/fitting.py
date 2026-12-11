"""Powder-pattern peak fitting: Chebyshev background + pseudo-Voigt Ka1(+Ka2) peaks, weighted least squares.
This is whole-pattern *peak fitting*, NOT Rietveld refinement (no structure/phase model refinement)."""
from __future__ import annotations
import numpy as np
from numpy.polynomial import chebyshev as C
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.signal import find_peaks, savgol_filter, peak_widths
from .profiles import gaussian, lorentzian, pseudo_voigt

def _xn(x):
    return 2 * (x - x.min()) / (x.max() - x.min()) - 1

def estimate_background(x, y, order=4, n_iter=60):
    """Iterative clipped Chebyshev fit (lower envelope)."""
    xn = _xn(x); yy = y.copy()
    for _ in range(n_iter):
        c = C.chebfit(xn, yy, order); fit = C.chebval(xn, c)
        yy = np.minimum(yy, fit)
    return c

def a2_position(x1, lam1, lam2):
    s = lam2 / lam1 * np.sin(np.radians(x1) / 2)
    return np.where(s < 1, 2 * np.degrees(np.arcsin(np.minimum(s, 1.0))), np.nan)


def _peak_columns(x, center, height, width, eta):
    """Model derivatives ordered by center, height, width and mixing fraction."""
    z = 2 * (x - center) / width
    g = gaussian(x, center, width)
    l = lorentzian(x, center, width)
    slope = -2 * z * (eta * l**2 + (1 - eta) * np.log(2) * g)
    return np.column_stack((-2 * height * slope / width, eta * l + (1 - eta) * g,
                            -height * z * slope / width, height * (l - g)))


def _residual_jacobian(x, p, basis, sigma, wavelength, wavelength2, ka2_ratio):
    nb = basis.shape[1]
    jac = np.empty((len(x), len(p)))
    jac[:, :nb] = basis
    for start in range(nb, len(p), 4):
        center, height, width, eta = p[start:start + 4]
        columns = _peak_columns(x, center, height, width, eta)
        if wavelength2:
            secondary = float(a2_position(center, wavelength, wavelength2))
            if np.isfinite(secondary):
                doublet = _peak_columns(x, secondary, height, width, eta)
                ratio = wavelength2 / wavelength
                doublet[:, 0] *= ratio * np.cos(np.radians(center) / 2) / np.cos(np.radians(secondary) / 2)
                columns += ka2_ratio * doublet
        jac[:, start:start + 4] = columns
    return -jac / sigma[:, None]

def detect_peaks(x, y, bg_coef, prominence_sigma=6.0, lam=(1.540593, None)):
    xn = _xn(x); yc = y - C.chebval(xn, bg_coef)
    dx = float(np.median(np.diff(x)))
    win = max(5, int(0.12 / dx) | 1)
    win = min(win, len(y) // 2 * 2 - 1)
    sm = savgol_filter(yc, win, 3) if win >= 5 else yc
    noise = 1.4826 * np.median(np.abs(yc - sm - np.median(yc - sm)))
    noise = max(noise, 1e-9)
    idx, pr = find_peaks(sm, prominence=prominence_sigma * noise)
    if len(idx) == 0:
        return [], noise
    w = peak_widths(sm, idx, rel_height=0.5)[0] * dx
    peaks = [{"x0": float(x[i]), "h": float(max(sm[i], 1e-6)), "fwhm": float(np.clip(wi, 0.03, 2.0))} for i, wi in zip(idx, w)]
    if lam[1]:  # drop detected Ka2 shoulders
        kept = []
        for p in peaks:
            ghost = False
            for q in peaks:
                if q is p or q["h"] <= p["h"]: continue
                x2 = float(a2_position(np.array([q["x0"]]), lam[0], lam[1])[0])
                if abs(p["x0"] - x2) < max(0.5 * q["fwhm"], 0.05) and p["h"] < 0.8 * q["h"]:
                    ghost = True; break
            if not ghost: kept.append(p)
        peaks = kept
    return peaks, float(noise)


def fit_pattern(x, y, sigma=None, wavelength=1.540593, wavelength2=1.544426, ka2_ratio=0.5, bg_order=4,
                peaks_init=None, prominence_sigma=6.0, max_nfev=400):
    """Returns dict with peaks (position/height/FWHM/eta with 1-sigma errors), background, residuals, fit metrics.
    wavelength2=None -> single-line model. Uncertainties: sqrt(diag(cov)), cov=(J^T J)^-1 scaled by max(1, chi2_red)."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.shape != y.shape or x.ndim != 1 or len(x) < 20:
        raise ValueError("x,y must be 1-D arrays of equal length >= 20")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("non-finite values in data")
    if np.any(np.diff(x) <= 0):
        raise ValueError("2theta must be strictly increasing")
    sig = np.sqrt(np.maximum(y, 1.0)) if sigma is None else np.asarray(sigma, float)
    if np.any(sig <= 0) or not np.all(np.isfinite(sig)):
        raise ValueError("sigma must be positive and finite")
    warnings = []
    if sigma is None:
        warnings.append("sigma assumed Poisson sqrt(max(y,1)): valid only if y are raw counts")
    bgc = estimate_background(x, y, bg_order)
    pk, noise = (peaks_init, None) if peaks_init else detect_peaks(x, y, bgc, prominence_sigma, (wavelength, wavelength2))
    if peaks_init:
        pk = [{"x0": p["x0"], "h": p.get("h", float(np.max(y) - np.min(y)) / 2), "fwhm": p.get("fwhm", 0.1)} for p in pk]
    if not pk:
        return {"ok": False, "error": "no peaks detected", "warnings": warnings}
    nb = bg_order + 1; npk = len(pk)
    p0 = list(bgc)
    lo = [-np.inf] * nb; hi = [np.inf] * nb
    ymax = float(np.max(y))
    for p in pk:
        w = max(p["fwhm"], 0.05)
        p0 += [p["x0"], p["h"], w, 0.5]
        lo += [p["x0"] - 0.5 * max(w, 0.2) - 0.1, 0.0, 0.01, 0.0]
        hi += [p["x0"] + 0.5 * max(w, 0.2) + 0.1, 3 * ymax, 4.0, 1.0]
    xn = _xn(x)
    basis = C.chebvander(xn, bg_order)

    def model(p, parts=False):
        bgv = C.chebval(xn, p[:nb]); tot = bgv.copy()
        for k in range(npk):
            x0, h, w, eta = p[nb + 4 * k: nb + 4 * k + 4]
            tot += h * pseudo_voigt(x, x0, w, eta)
            if wavelength2:
                x2 = float(a2_position(np.array([x0]), wavelength, wavelength2)[0])
                if np.isfinite(x2):
                    tot += ka2_ratio * h * pseudo_voigt(x, x2, w, eta)
        return (tot, bgv) if parts else tot

    res = least_squares(
        lambda p: (y - model(p)) / sig, p0,
        jac=lambda p: _residual_jacobian(x, p, basis, sig, wavelength, wavelength2, ka2_ratio),
        bounds=(lo, hi), x_scale="jac", max_nfev=max_nfev,
    )
    p = res.x; calc, bgv = model(p, True)
    r = y - calc; dof = max(len(y) - len(p), 1)
    chi2r = float(np.sum((r / sig) ** 2) / dof)
    J = res.jac
    U, s, Vt = np.linalg.svd(J, full_matrices=False)
    good = s > s[0] * 1e-12
    cov = (Vt[good].T / s[good] ** 2) @ Vt[good] * max(chi2r, 1.0)
    err = np.sqrt(np.maximum(np.diag(cov), 0))
    cond = float(s[0] / s[-1]) if s[-1] > 0 else np.inf
    if not res.success: warnings.append(f"optimizer status {res.status}: {res.message}")
    if (~good).any(): warnings.append("Jacobian rank-deficient: some parameters not identifiable")
    out_peaks = []
    for k in range(npk):
        i = nb + 4 * k
        atb = [n for n, j in zip(("x0", "h", "fwhm", "eta"), range(4))
               if np.isclose(p[i + j], lo[i + j], rtol=1e-6, atol=1e-9) or np.isclose(p[i + j], hi[i + j], rtol=1e-6, atol=1e-9)]
        if atb: warnings.append(f"peak {k} at 2theta={p[i]:.3f}: parameter(s) {atb} at bound; uncertainty not reliable")
        out_peaks.append({"two_theta": float(p[i]), "two_theta_err": float(err[i]), "height": float(p[i + 1]),
                          "height_err": float(err[i + 1]), "fwhm": float(p[i + 2]), "fwhm_err": float(err[i + 2]),
                          "eta": float(p[i + 3]), "eta_err": float(err[i + 3]),
                          "cov_fwhm_eta": float(cov[i + 2, i + 3]), "at_bound": atb})
    rwp = float(100 * np.sqrt(np.sum((r / sig) ** 2) / np.sum((y / sig) ** 2)))
    return {"ok": bool(res.success), "peaks": sorted(out_peaks, key=lambda q: q["two_theta"]),
            "background_coef": p[:nb].tolist(), "x": x.tolist(), "y_calc": calc.tolist(), "background": bgv.tolist(),
            "residual": r.tolist(), "chi2_red": chi2r, "rmse": float(np.sqrt(np.mean(r**2))), "Rwp_percent": rwp,
            "n_params": int(len(p)), "n_points": int(len(y)), "jacobian_condition": cond, "noise_estimate": noise,
            "model": {"profile": "pseudo-Voigt", "ka2": bool(wavelength2), "ka2_ratio": ka2_ratio if wavelength2 else None,
                      "background": f"Chebyshev order {bg_order}", "wavelength_A": wavelength, "wavelength2_A": wavelength2},
            "warnings": warnings, "nfev": int(res.nfev)}


def assign_peaks(peaks, reflections, tol_deg=0.6):
    """One-to-one nearest assignment of fitted peaks to predicted reflections (Hungarian). Returns list of
    (peak_index, Reflection|None). Ambiguous if residual > tol."""
    if not peaks or not reflections:
        return [(i, None) for i in range(len(peaks))]
    pt = np.array([q["two_theta"] for q in peaks]); rt = np.array([r.two_theta for r in reflections])
    cost = np.abs(pt[:, None] - rt[None, :]); big = 1e6
    cost = np.where(cost <= tol_deg, cost, big)
    ri, ci = linear_sum_assignment(cost)
    m = {int(a): int(b) for a, b in zip(ri, ci) if cost[a, b] < big}
    return [(i, reflections[m[i]] if i in m else None) for i in range(len(peaks))]


def refine_cubic(two_theta, two_theta_err, hkl, wavelength, a0, fit_zero=True):
    """Weighted LS of 2theta_obs = 2 asin(lambda sqrt(N)/(2a)) + delta. Returns a, delta with errors and correlation."""
    tt = np.asarray(two_theta, float); e = np.asarray(two_theta_err, float)
    N = np.array([h*h + k*k + l*l for h, k, l in hkl], float)
    if len(tt) < (3 if fit_zero else 2):
        raise ValueError("too few indexed peaks to refine" + (" with zero shift" if fit_zero else ""))
    e = np.maximum(e, 1e-5)
    def f(q):
        a = q[0]; dl = q[1] if fit_zero else 0.0
        return (2 * np.degrees(np.arcsin(np.clip(wavelength * np.sqrt(N) / (2 * a), -1, 1))) + dl - tt) / e
    q0 = [a0] + ([0.0] if fit_zero else [])
    r = least_squares(f, q0, x_scale=[a0] + ([0.1] if fit_zero else []))
    J = r.jac; cov = np.linalg.inv(J.T @ J)
    chi2r = float(np.sum(r.fun**2) / max(len(tt) - len(q0), 1))
    cov = cov * max(chi2r, 1.0)
    out = {"a": float(r.x[0]), "a_err": float(np.sqrt(cov[0, 0])), "chi2_red": chi2r,
           "residual_deg": (r.fun * e).tolist(), "fit_zero": fit_zero, "delta_deg": None, "delta_err_deg": None, "corr_a_delta": None}
    if fit_zero:
        out.update(delta_deg=float(r.x[1]), delta_err_deg=float(np.sqrt(cov[1, 1])),
                   corr_a_delta=float(cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])))
    return out
