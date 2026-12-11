# Multi-agent scientific intelligence
Five reasoning agents; deterministic domain tools perform mathematics. Do not create one LLM per equation. Use typed LangGraph or equivalent orchestration, provider-independent Claude/OpenAI/local Ollama adapters. Basic science works without LLM keys.

1. Planner: interpret question, inspect data, identify missing metadata, choose models/tools, propose competing hypotheses, define validation criteria and budgets.
2. Computational physics: configure and execute validated forward models, optimization, parameter sweeps, native kernels and external solvers; return artifacts, convergence and metadata, never invented numbers.
3. Experimental analysis: validate units/calibration/instrument metadata; assess noise/artifacts; execute XRD, SEM, spectroscopy and signal tools; extract observations and preserve provenance.
4. Inverse inference: fit parameters, compare models, quantify uncertainty, examine residuals, correlations and identifiability; propose discriminating experiments. No arbitrary LLM confidence as scientific probability.
5. Independent validation: check units, assumptions, invariants, convergence, analytical/reference comparisons, contradictory evidence and reproducibility; reject unsupported conclusions. LLM agreement is not independent validation.

Workflow: question → planner → data validation → experimental and computational branches → inference → validation → accepted report or inconclusive/request more data. Bounded revision loops, checkpoints, timeouts, token/compute/cost budgets, cancellation, retries and human approval for expensive work. Allow deterministic non-agent workflows.

Specialist typed tools: crystallography, XRD, SEM, EDS, Raman, FTIR, PL, EPR, ODMR, wafer maps, defects, quantum, magnetism, electronic structure, signal processing, acoustics, sonification, phonons, quasicrystals, geometry, statistics, reporting. Tool allowlists and validated arguments; no arbitrary code/shell. Each quantitative claim must link to executed result or verified source.

Structured agent event schema: run_id, agent_id, status, input_artifact_ids, output_artifact_ids, observations, hypotheses, equations_used, numerical_tools_used, model_assumptions, uncertainty, supporting_evidence, contradictory_evidence, warnings, validation_results, recommended_next_steps. Expose concise scientific rationale and traceable tool records, not private chain-of-thought. Status supported/partially supported/rejected/inconclusive/requires measurement. Every conclusion links dataset, observation, model, equation, computation, assumptions, evidence, uncertainty and validation.

UI: research question, investigation plan, workflow graph, active tools, actual execution events via SSE, pending/completed tasks, hypotheses, evidence, numerical outputs, warnings, validation and recommendations. Start/cancel/retry/review/approve/export. Animate only actual activity. Compare deterministic baseline, conventional fitting, single agent and multi-agent workflows; ablate agents and measure accuracy, uncertainty calibration, error detection, time, cost, reproducibility and recommendation quality. Simplify if agents add no measurable value.
