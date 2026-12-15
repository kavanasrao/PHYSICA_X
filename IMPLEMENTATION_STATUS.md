# Implementation status

## 2026-12-11

### Implemented

- Read and archived all eight numbered specifications. The consolidated copy was also reviewed.
- Added the versioned FastAPI foundation and guest CRYSTAL/XRD workflow. The existing float64 engines provide silicon and bounded CIF geometry, affine isotropic strain, reciprocal vectors and powder reflections, plus local single-wavelength pseudo-Voigt fitting with background, residuals and conditional uncertainty.
- Added a Next.js landing page and workbench, written-spec theme tokens, a lazy WebGL cell viewer, numerical fallback, plots, KaTeX equations and JSON export.
- Added conditional Supabase signup, login, logout and password recovery, plus owner-scoped snapshot creation, listing and reopening. The PostgreSQL migration enforces owner policies. Configuration and setup are documented in the README.
- Corrected the height-to-area mixing conversion at the boundary between pseudo-Voigt fits and TCH decomposition. Fixed representative indices for noncubic powder reflections and restricted the supported CIF subset.

### Verified

- Python 3.11.9. The full suite passed with 32 tests and six dependency deprecation warnings. The new API cases cover analytical Bragg angles, reciprocal invariants, noncubic reflection indexing, synthetic peak recovery, invalid input and anonymous access rejection.
- The 1% isotropic silicon expansion moved (111) from 28.441860° to 28.154420° 2θ. The synthetic size benchmark recovered 40.7980 nm from 40 nm (2.00% error) and strain 0.00156020 from 0.00150000 (4.01% error).
- Next.js production build and strict TypeScript checking passed. The production frontend served HTTP 200 for landing, laboratory, account and API health. A same-origin request through Next.js returned the expected strained silicon peak.

### Pending

- The screenshot could not be identified among available files. The browser access host was unavailable and the native-browser fallback expired. Visual, WebGL, keyboard, theme and browser workflow verification remain pending.
- No configured Supabase credentials were available. Live verification mail, password recovery, snapshot reopen, and cross-user isolation against PostgreSQL were not exercised.
- Calibrated experimental validation, indexing, lattice refinement and instrument profile separation remain outside the exposed workflow. The implementation reports unresolved sample and instrument width contributions.
- The eight-lab orbit, broader account lifecycle, jobs, agent execution, remaining laboratories, native kernels, deployment and production hardening remain on the master roadmap.

### Screenshot-guided observatory update

- The supplied screenshot was reviewed and used as the primary aesthetic reference. The redesigned landing uses charcoal-green grain, gold and sage wireframes, and inset dock controls. Light mode retains the parchment palette.
- Added eight illustrative WebGL laboratory models and a central overview object. The scene supports drag, zoom, model selection, pause and reset. It respects reduced-motion preferences and suspends animation offscreen, with an SVG fallback and a keyboard-operable dock.
- Crystal and Metrology link to the existing workbench. The other dock entries display planned scope.
- Production build and strict TypeScript checks passed. HTTP smoke checks confirmed the server-rendered landing, dock, fallback SVG and XRD anchor. GPU rendering and interactive browser behavior remain unverified.

## Integrated workflow milestone

### Scientific validation and calibration

- Expanded synthetic and analytical verification across silicon, copper, diamond, and NaCl geometry. The mismatched-generator scan tests span 30–130 nm, microstrain 0.0002–0.0018 and signal scales from 2,000 to 40,000. The assertions cover peak centers and widths. They do not establish size and microstrain recovery across that whole range. Na and Cl lack scattering coefficients in the current local table, so NaCl powder intensities remain unsupported.
- Added `POST /api/v1/xrd/calibrate` for independently fitted reference-line widths and uncertainties. It reports Caglioti coefficients, a constant Lorentzian term, covariance, correlations, angular validity and fit diagnostics. Tested coefficient recovery and rejection of ill-conditioned angular coverage on synthetic inputs.
- Reviewed the NIST SRM 660c certificate and the opXRD CC BY 4.0 repository entry. No experimental specimen or physical instrument calibration was validated. The benchmark assumptions and data acquisition requirements are recorded in the validation documentation.

### Deterministic investigation and persistence

- Implemented the five deterministic roles with one bounded pass and typed evidence records. The workbench graph displays completed tool calls, numerical outputs, local uncertainties, competing broadening hypotheses and separate invariant checks. The current API returns the recorded graph after execution. Provider-backed reasoning, asynchronous streaming, cancellation and persisted runs remain on the roadmap.
- Supabase configuration was absent from the running environment and web app. The README records the exact project, migration, URL, anon key, redirect and test-inbox requirements. Live signup, recovery, cross-user isolation and authenticated reopen require that setup.

### Performance and test status

- Python suite passed with **43 tests** and six dependency deprecation warnings. Next.js production build and strict TypeScript checks passed.
- cProfile on three seeded silicon forward-and-fit workloads recorded 15.55 s cumulative elapsed time. Fitting accounted for 15.38 s and SciPy numerical derivative estimation for 12.82 s within that time. These are measurements under profiling on this host. The next optimization candidate is an analytic Jacobian verified against finite differences. Native kernels were not introduced.
- SPECTRA remains gated on experimental validation of the integrated CRYSTAL/XRD workflow.

### Browser and screenshots

- Local frontend at http://127.0.0.1:3003 and API at http://127.0.0.1:8001. The same-origin proxy was checked against the new calibration-capable backend.
- A two-test Edge run passed with software WebGL. It exercised camera drag, keyboard and pointer dock selection, both themes, theme persistence and the account route. The guest workbench test exercised silicon loading, strain controls, CIF upload, synthetic scan upload and fit, executed investigation graph, and JSON download. A first pass found an inaccessible strain slider name, which was corrected.
- Captured `apps/web/artifacts/observatory-dark.png` and `apps/web/artifacts/observatory-light.png` from the running application.
- The final Edge rerun passed both tests in 44.2 seconds, including frame changes for ambient motion, camera drag, reset and wheel zoom. Earlier browser attempts exposed the slider label issue and a test assertion that compared different animation phases. Both were corrected. The full guest investigation and download workflow passed on the final running build.

## Continuation checkpoint — XRD numerics

- Established local baseline commit `a52f63c` with explicit source selection. Environment files containing credentials, private data, generated directories and browser captures were excluded.
- Reproduced 43 baseline Python passes, production frontend build, strict TypeScript check, and two Edge integration passes on the baseline browser deployment. Both observatory themes were captured again. The six dependency warnings were reproduced and recorded under technical debt.
- **Implemented and tested.** The least-squares fit now supplies analytical residual derivatives for the Chebyshev background, pseudo-Voigt peaks and optional secondary wavelength. All 50 Python tests passed after the changes.
- **Analytically and synthetically validated.** Derivatives agree with central differences, complex step and a 60-digit reference. Seeded benchmark median changed from 4.216 s to 2.384 s, with 918 versus 27 residual evaluations. Maximum fitted peak-center difference was 1.78e-9 degrees 2θ.
- **Implemented and analytically checked.** Added IUCr-sourced neutral Na and Cl scattering factors and verified rock-salt reflection rules. Measured intensity validation remains open.
- **Implemented and synthetically validated.** The calibration API accepts independent intrinsic line-width errors and propagates them to instrument coefficients and the fitted Gaussian profile. Shared systematics and experimental transfer remain open.
- **Next slice.** Obtain a matched experimental reference scan where available. Continue independently testable evidence and background execution work while waiting on experimental data or Supabase configuration. Provider adapters, asynchronous jobs, persistence and SPECTRA were outside this numerical checkpoint.

## Frontend layout correction

- Replaced the shared oversized title treatment with separate landing, account and workbench scales. At 1440 px, the baseline account and workbench titles measured 93.6 and 70.4 px. The revised scales cap them at 36 and 32 px.
- Added global sun/moon navigation, compact split account access, a native-input-backed drag/drop uploader, and a responsive three-column workbench. The scientist can collapse input, model and investigation sections and switch the visualization between unit cell and calculated powder reflections.
- Framed the WebGL viewer to the bounds of the actual cell and sites, added lattice axes, optional boundary, zoom, reset and fullscreen. Fitted plot and residual overlays now support point inspection, zoom, pan and reset. Snapshot JSON retains full data.
- Added browser checks at 390, 900, and 1440 px. The backend and numerical code were unchanged, with all 50 Python tests passing. Live account flows still require the Supabase configuration documented in the README.
- Production preview at http://127.0.0.1:3006 passed build, strict type checking and the API health proxy. In Edge, the guest CRYSTAL/XRD workflow and responsive checks passed together. The observatory passed separately after explicit motion preference and direct canvas pointer positioning corrected intermittent screenshot assertions. Captures are under `apps/web/artifacts`.

## UI/UX Refinement Milestone

Review preview on 11 December 2026: http://127.0.0.1:3008 with the live API at http://127.0.0.1:8004/api/v1/health.

- Inspected the original 17:36 workbench and account screenshots. The shared display-heading scale and native form controls accounted for the oversized title, blue thumb and file-picker chrome. The revised account and workbench use compact route-specific scales, shared themed controls and bounded grid tracks. The strain slider now draws its track and thumb with theme tokens while retaining native keyboard input.
- The first phone capture exposed a separate defect: the navigation dock's intrinsic width enlarged the observatory grid track, pushing its camera controls beyond the clipped stage. Constrained the track and added a browser assertion for full visibility of Reset view. The dock scrolls horizontally within its own bounds on narrow screens.
- Examined final Edge captures of the landing page, account access and populated silicon workbench in both themes and the phone views. The silicon cell is centered in the desktop viewport. At phone width, input controls precede the viewer and can be collapsed.
- Verified all three routes in both themes at 1920×1080, 1440×900, 1366×768 and 390×844. Checks covered document width, form-field containment, keyboard theme activation, and restoring a saved light preference in a fresh context with a dark system preference.
- Final production build and TypeScript checks passed. All seven Edge integration tests passed in 2.2 minutes using software WebGL. Guest analysis exercised CIF upload, diffraction, fitting a synthetic peak, plot navigation, five executed investigation events and JSON export. All 50 Python regression tests passed in 22.12 seconds with six existing dependency deprecation warnings.
- Screenshots are in `apps/web/artifacts`, named by route, theme and viewport width (for example, `workbench-light-1440.png` and `landing-dark-390.png`). Browser coverage used Edge on Windows with simulated viewport dimensions. Physical phone and assistive-technology testing remain open.
- Live account verification still requires the Supabase setup in README.md. Guest access is available on the account screen. The scientific engines were unchanged during the UI milestone. Further development is paused for personal design review.

## Dedicated laboratory routes (partial implementation)

The eight observatory destinations now have independent URLs. Crystal and Metrology share the existing workbench implementation and expose different workflows. The legacy /lab entry remains available. The crystal viewer supports site picking, fractional coordinates from the inverse lattice matrix, and direct two-, three- and four-site measurements.

Quantum, Spectra, Defect, Dimension, Inference and Knowledge each expose one parameterized foundation model with plotted samples and JSON export. Advanced models, instrument validation, a shared evidence store, periodic measurements, complete site metadata, route-backed tool tabs and deployment verification remain outstanding.

## Atomic coordinate inspector (Milestone 1 slice, 2026-12-16)

- **Implemented.** The crystal hover tooltip now reports element name and symbol, atomic number, site ID, Cartesian X/Y/Z (Å), fractional coordinates and unit-cell translation index. The API returns `atomic_numbers` and `fractional` (r = fA, so coordinates track strain). The hovered atom is enlarged, the tooltip is hidden on pointer leave and while dragging, and click pins the site. Corrupted unit and separator characters in the old tooltip and measurement readouts were fixed. Distances are labelled as direct, not minimum-image.
- **Not available in the structure model:** site occupancy, CIF site label and atomic displacement. The tooltip says so rather than inventing values. Minimum-image periodic distances, supercell inspection and a dark/light tooltip check remain open.
- **Verified.** 51 Python tests passed (new: fractional/Cartesian consistency under 2% strain). Strict TypeScript passed, production build passed, and all 10 Edge tests passed, including a new raycast-hover test.

## Phase II baseline and Milestones A–B (first slice), 2026-12-16

### Baseline (what is genuinely implemented)
- **Real engines:** CRYSTAL (lattice, CIF subset, strain, reciprocal space, powder reflections), METROLOGY/XRD (pseudo-Voigt fitting with analytical Jacobian, Caglioti calibration, TCH size/strain), the five-role deterministic CRYSTAL/XRD investigation, Supabase-conditional snapshots.
- **Placeholder foundations (one slider, frontend-only, no backend engine):** QUANTUM, SPECTRA, DEFECT, DIMENSION, INFERENCE, KNOWLEDGE. They have routes and an analytic sample curve, not research-grade engines.
- **Not started:** virtual SEM, wafer analysis, spin Hamiltonians, phonons, quasicrystals, generic inverse engine, jobs/cancellation, LLM adapters, notebook, benchmark centre, dataset store, Render live verification.

### Milestone A — specimen data model (implemented, analytically validated)
- `scientific/materials/specimen.py`: specimen record (material, composition, lattice, positions, T, P, strain, B, defects, datasets, strain uncertainty, provenance) and a model-dependency registry. `a(ε)=a0(1+ε)`, `V=V0(1+ε)³`, `u(V)=3V0(1+ε)²u(ε)` verified against a finite difference. Changing a parameter lists only the models that depend on it. Temperature and pressure do not flag crystal models because thermal expansion and compressibility are not modelled. Models not yet built are flagged `implemented: false`. This is a parameter record, not a validated digital twin.
- API: `POST /api/v1/research/specimen/resolve`, `POST /api/v1/research/specimen/diff`, `GET /api/v1/research/models`.

### Milestone B — Research Studio and experiment designer (first slice)
- `scientific/design/sweep.py`: strain sweep, full-factorial grid, seeded Monte Carlo propagation of strain and wavelength uncertainty for Bragg peak position. `d=d0(1+ε)`, `2θ=2asin(λ/2d)`, `d2θ/dε=−2tanθ/(1+ε)`. Tests cover the closed form, the analytic versus numerical derivative, agreement with the lattice engine's own deformation, and Monte Carlo versus linearised propagation (3%). A sign error in my first draft (d₀/(1+ε)) was caught by a monotonicity assertion and fixed.
- API: `POST /api/v1/research/design` (sweep, factorial, monte_carlo). `/research` page: question, specimen, properties, laboratory selection, executed investigation, stale-model display, Markdown report export, local persistence of the form.
- **Open in B:** experimental data import, hypothesis comparison, evidence inspection, undo/redo, scenario comparison, sensitivity beyond peak position, report PDF/LaTeX. Property and laboratory selections are recorded but do not yet change what is computed.
- **Verified:** 59 Python tests, strict TypeScript, production build, 11 Edge tests (new `research.spec.ts`). Screenshots in `apps/web/artifacts/research-*.png`.

### Prioritized remaining work
1. Milestone B remainder (data import + hypothesis comparison), then 5 (virtual XRD instrument geometry/noise/background).
2. Milestone D/E (spin Hamiltonians, phonons) — pure numerical, independently testable.
3. SPECTRA engine (FFT/PSD/filters), DEFECT wafer/SEM, DIMENSION Penrose/cut-and-project.
4. Generic inverse engine, jobs, agent extension, notebook, benchmark centre.
5. Render live verification and Supabase verification (need credentials).
