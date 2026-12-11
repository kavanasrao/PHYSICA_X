"""Bounded, deterministic CRYSTAL/XRD investigation roles and evidence."""

from collections.abc import Callable
from time import perf_counter
from typing import Literal
from uuid import uuid4

import numpy as np
from pydantic import BaseModel, JsonValue


class Evidence(BaseModel):
    observation: str
    tool: str
    values: dict[str, JsonValue]


class AgentEvent(BaseModel):
    role: str
    status: Literal["completed", "inconclusive"]
    duration_ms: float
    evidence: Evidence


class Investigation(BaseModel):
    run_id: str
    workflow_version: str = "crystal-xrd-deterministic-v1"
    events: list[AgentEvent]


def run_investigation(crystal_tool: Callable[[], dict], fit_tool: Callable[[], dict],
                      scan_angles: list[float], scan_source: str) -> Investigation:
    """Run each role once. All numerical claims originate in tools or invariant checks."""
    events: list[AgentEvent] = []
    start = perf_counter()

    def record(role, observation, tool, values, status="completed"):
        nonlocal start
        events.append(AgentEvent(role=role, status=status, duration_ms=(perf_counter() - start) * 1000,
                                 evidence=Evidence(observation=observation, tool=tool, values=values)))
        start = perf_counter()

    record("Scientific Investigation Planner",
           "Model crystal diffraction, fit the supplied scan and check independent identities.",
           "investigation_plan", {"calculation_budget": 2, "revision_budget": 0})
    crystal = crystal_tool()
    record("Computational Physics Agent", "Calculated the strained cell and powder reflections.",
           crystal["model_id"], {"volume_A3": crystal["volume_A3"],
                                 "reflection_count": len(crystal["reflections"])})
    source_range = [min(scan_angles), max(scan_angles)]
    record("Experimental Analysis Agent", "Recorded the scan source and angular coverage.",
           "scan_metadata", {"source": scan_source, "n_points": len(scan_angles),
                             "two_theta_range_deg": source_range})
    fit = fit_tool()
    record("Inverse Inference Agent", "Estimated apparent peak parameters and evaluated competing width mechanisms.",
           fit["model_id"], {"rmse": fit["rmse"], "jacobian_condition": fit["jacobian_condition"],
                            "peaks": fit["peaks"], "warnings": fit["warnings"],
                            "competing_hypotheses": ["Instrument response", "Finite crystallite size", "Microstrain"],
                            "attribution": "Unresolved"}, "completed" if fit["ok"] else "inconclusive")
    cell = np.asarray(crystal["lattice_A"])
    reciprocal = np.asarray(crystal["reciprocal_inv_A"])
    reciprocal_error = float(np.max(np.abs(cell @ reciprocal.T / (2 * np.pi) - np.eye(3))))
    calculated_residual = np.asarray(fit["observed"]) - np.asarray(fit["y_calc"])
    residual_error = float(np.max(np.abs(calculated_residual - fit["residual"])))
    checked = reciprocal_error < 1e-10 and np.allclose(calculated_residual, fit["residual"], atol=1e-10)
    status = "completed" if checked and fit["status"] == "converged" else "inconclusive"
    record("Independent Scientific Validation Agent",
           "Verified the reciprocal basis and residual arithmetic. Mechanism attribution remains unresolved.",
           "independent_invariants", {"reciprocal_identity_max_error": reciprocal_error,
                                      "residual_max_error": residual_error, "invariants_pass": bool(checked),
                                      "fit_status": fit["status"]}, status)
    return Investigation(run_id=str(uuid4()), events=events)
