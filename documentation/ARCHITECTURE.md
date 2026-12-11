# Architecture

The Next.js frontend calls the versioned FastAPI modular monolith. FastAPI delegates float64 numerical work to the existing NumPy and SciPy engines. Crystal and XRD computations are synchronous within fixed interactive limits, with no dependency on agents or credentials.

Supabase Auth owns credentials and verifies bearer sessions. The API derives project ownership from the verified user, scopes reads to that UUID, and sends the caller token to the Supabase PostgreSQL data API. Row-level policies also constrain each read and insert to the authenticated owner. The first migration provides immutable project snapshots. Guest computations run in memory.

The web app includes a theme-aware workbench, a screenshot-guided WebGL landing observatory with a keyboard-operable dock and SVG fallback, lazy Three.js cell viewer, numerical coordinate fallback, SVG diffraction and residual plots, and KaTeX equation rendering. The supplied screenshot guides the observatory texture, wireframe styling and dock. [Academic portfolio](https://samriddhaganguly.github.io/)

Production work still includes request-body controls at the ingress, rate limiting, dependency auditing, isolated jobs, project schema versioning, fuller account lifecycle, and cross-user integration tests against a real database. Agent orchestration, native kernels, and external solvers remain scheduled for later slices. The detailed requirements and ordering are preserved in the numbered specifications.

## XRD numerical continuation

The XRD optimizer supplies its weighted analytical Jacobian to the existing SciPy solver. Calibration can accept independent intrinsic reference-width errors and returns propagated Gaussian profile uncertainties within the measured angle range. See [Architecture decisions](ARCHITECTURE_DECISIONS.md) and [Numerical accuracy](NUMERICAL_ACCURACY.md).
