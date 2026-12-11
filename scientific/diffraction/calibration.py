"""Local calibration of a Caglioti Gaussian plus constant Lorentzian IPF."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ReferenceLine:
    two_theta_deg: float
    gaussian_deg: float
    lorentzian_deg: float
    gaussian_sigma_deg: float
    lorentzian_sigma_deg: float
    intrinsic_gaussian_deg: float
    intrinsic_lorentzian_deg: float
    intrinsic_gaussian_sigma_deg: float | None = None
    intrinsic_lorentzian_sigma_deg: float | None = None


def calibrate_reference(lines: list[ReferenceLine]) -> dict:
    """Estimate the IPF over the certified scan's measured angular range.

    Independent line-fit uncertainties are propagated to first order. The
    supplied intrinsic widths are treated as fixed when errors are omitted. Gaussian FWHM adds in
    quadrature under convolution; Lorentzian FWHM adds linearly.
    """
    if len(lines) < 5:
        raise ValueError("At least five independently resolved reference lines are required")
    data = np.array([[line.two_theta_deg, line.gaussian_deg, line.lorentzian_deg,
                      line.gaussian_sigma_deg, line.lorentzian_sigma_deg,
                      line.intrinsic_gaussian_deg, line.intrinsic_lorentzian_deg]
                     for line in lines], dtype=np.float64)
    angle, gaussian, lorentzian, sg, sl, intrinsic_g, intrinsic_l = data.T
    if (not np.all(np.isfinite(data)) or np.any(angle <= 0) or np.any(angle >= 179)
            or np.any(np.diff(angle) <= 0) or np.any(data[:, 1:] < 0) or np.any(sg <= 0) or np.any(sl <= 0)):
        raise ValueError("Reference lines require distinct increasing angles, nonnegative widths and positive errors")
    g2 = gaussian**2 - intrinsic_g**2
    l = lorentzian - intrinsic_l
    intrinsic_sg = np.array([line.intrinsic_gaussian_sigma_deg or 0 for line in lines])
    intrinsic_sl = np.array([line.intrinsic_lorentzian_sigma_deg or 0 for line in lines])
    if (not np.all(np.isfinite([intrinsic_sg, intrinsic_sl]))
            or np.any(intrinsic_sg < 0) or np.any(intrinsic_sl < 0)):
        raise ValueError("Intrinsic width errors must be nonnegative and finite")
    g2_sigma = 2 * np.hypot(gaussian * sg, intrinsic_g * intrinsic_sg)
    sl = np.hypot(sl, intrinsic_sl)
    if np.any(g2 <= 2 * g2_sigma) or np.any(g2_sigma <= 0):
        raise ValueError("Some Gaussian instrument widths are unresolved relative to the reference and its errors")
    t = np.tan(np.deg2rad(angle / 2))
    design = np.column_stack((t**2, t, np.ones_like(t)))
    weighted = design / g2_sigma[:, None]
    left, values, right = np.linalg.svd(weighted, full_matrices=False)
    condition = float(values[0] / values[-1]) if values[-1] > 0 else np.inf
    if condition > 1e4:
        raise ValueError("Angular coverage is insufficient for an identifiable Caglioti fit")
    coeff = right.T @ ((left.T @ (g2 / g2_sigma)) / values)
    u, v, w = coeff
    ends = [t[0], t[-1]]
    if u > 0 and t[0] < -v / (2 * u) < t[-1]:
        ends.append(-v / (2 * u))
    if min((u * x + v) * x + w for x in ends) <= 0:
        raise ValueError("The fitted Gaussian profile is nonphysical within the calibration range")
    weights = 1 / sl**2
    lorentz = float(np.average(l, weights=weights))
    lorentz_sigma = float(1 / np.sqrt(weights.sum()))
    if lorentz <= 2 * lorentz_sigma:
        raise ValueError("The constant Lorentzian contribution is unresolved")
    residual_g = g2 - design @ coeff
    residual_l = l - lorentz
    chi_g = float(np.sum((residual_g / g2_sigma)**2) / (len(lines) - 3))
    chi_l = float(np.sum((residual_l / sl)**2) / (len(lines) - 1))
    covariance = (right.T / values**2) @ right * max(1, chi_g)
    std = np.sqrt(np.diag(covariance))
    gaussian_profile = np.sqrt(design @ coeff)
    gaussian_profile_sigma = np.sqrt(np.einsum("ij,jk,ik->i", design, covariance, design)) / (2 * gaussian_profile)
    return {
        "instrument": {"U_deg2": float(u), "V_deg2": float(v), "W_deg2": float(w), "lorentz_deg": lorentz},
        "valid_two_theta_deg": [float(angle[0]), float(angle[-1])],
        "coefficient_order": ["U_deg2", "V_deg2", "W_deg2"],
        "covariance_deg4": covariance.tolist(),
        "correlation": (covariance / np.outer(std, std)).tolist(),
        "profile_at_reference_lines": {
            "two_theta_deg": angle.tolist(),
            "gaussian_deg": gaussian_profile.tolist(),
            "gaussian_sigma_deg": gaussian_profile_sigma.tolist(),
        },
        "lorentz_sigma_deg": lorentz_sigma * np.sqrt(max(1, chi_l)),
        "gaussian_reduced_chi_square": chi_g, "lorentzian_reduced_chi_square": chi_l,
        "design_condition": condition, "gaussian_squared_residual_deg2": residual_g.tolist(),
        "lorentzian_residual_deg": residual_l.tolist(),
        "status": "model_misfit" if max(chi_g, chi_l) > 4 else "estimated",
        "uncertainty_scope": ("Local independent line-fit errors and any supplied intrinsic-width errors. "
                              "Shared standard and setup uncertainties are excluded."),
    }
