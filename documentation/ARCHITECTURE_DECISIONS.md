# Architecture decisions

- Keep the bounded scientific solver and introduce analytical derivatives at its existing interface. The benchmark isolates derivative evaluation while preserving the minimization problem. Native integration requires evidence of a remaining bottleneck.
- Extend the reference-calibration contract with optional intrinsic width errors. Preserve existing input behavior while propagating supplied errors and reporting conditional prediction uncertainty.
- Preserve the existing synchronous deterministic workflow as the baseline for future job execution and provider adapters.
