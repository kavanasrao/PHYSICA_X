# PHYSICA-X

<p align="center">
  <strong>A physics-first scientific workbench for crystal geometry, powder diffraction and XRD analysis.</strong>
  <br />
  <a href="https://physica-x.onrender.com/">Live application</a> ·
  <a href="https://github.com/kavanasrao/PHYSICA_X">Source repository</a> ·
  <a href="IMPLEMENTATION_STATUS.md">Implementation status</a>
</p>

PHYSICA-X brings crystallographic modelling, diffraction calculations, experimental scan fitting and evidence-oriented analysis into one interactive environment. It is being developed as a modular scientific workbench: calculations are performed by a Python numerical backend, while a Next.js interface provides visualisation, controls and analysis records.

The current implemented scientific workflow focuses on **crystal geometry and powder X-ray diffraction (XRD)**. Other laboratory destinations are present as small, deterministic foundation models; they should not yet be interpreted as complete specialist simulation packages.

> **Project status:** Active development · Version 0.1.0 · Experimental scientific software. The live application is available at [physica-x.onrender.com](https://physica-x.onrender.com/).

## Visual overview

The visuals below introduce the crystal-structure and powder-diffraction concepts behind PHYSICA-X. They are **external scientific reference illustrations**, not screenshots, calculated outputs or experimental data produced by this application.

<p align="center">
  <img src="https://upload.wikimedia.org/wikipedia/commons/9/96/Diamond_animation.gif" alt="Animated rotating diamond-cubic crystal lattice" width="264" />
  <br />
  <em>Rotating diamond-cubic crystal structure — the same structure family as silicon.</em>
  <br />
  <sub>Animation: Brian0918 · Public domain · <a href="https://commons.wikimedia.org/wiki/File:Diamond_animation.gif">Source and licence</a> · <a href="https://commons.wikimedia.org/wiki/File:Diamond_animation.ogv">Video version</a></sub>
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://upload.wikimedia.org/wikipedia/commons/8/85/CubicF.png" alt="Calculated powder diffractogram for a face-centred cubic crystal" width="100%" />
      <br />
      <strong>Calculated powder diffractogram</strong>
      <br />
      <sub>Face-centred cubic reference · Perditax · Public domain · <a href="https://commons.wikimedia.org/wiki/File:CubicF.png">Source</a></sub>
    </td>
    <td align="center" width="50%">
      <img src="https://upload.wikimedia.org/wikipedia/commons/8/84/Powder_XRD_schematic_diagram.png" alt="Schematic powder X-ray diffraction geometry with source, sample and detector" width="100%" />
      <br />
      <strong>Powder XRD geometry</strong>
      <br />
      <sub>Tanuj Gupta · CC BY-SA 4.0 · <a href="https://commons.wikimedia.org/wiki/File:Powder_XRD_schematic_diagram.png">Source and licence</a></sub>
    </td>
  </tr>
</table>

The animation and diagrams are provided for scientific context. PHYSICA-X's own interactive crystal viewer, calculated reflections, fitted scan plots and numerical results are available in the [live laboratory](https://physica-x.onrender.com/laboratory/crystal).

---

## Contents

- [What PHYSICA-X does](#what-physica-x-does)
- [Current laboratories](#current-laboratories)
- [Core scientific workflow](#core-scientific-workflow)
- [Scientific model and assumptions](#scientific-model-and-assumptions)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Run locally](#run-locally)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Private projects and Supabase](#private-projects-and-supabase)
- [Tests and verification](#tests-and-verification)
- [Deployment on Render](#deployment-on-render)
- [Known limitations and scientific cautions](#known-limitations-and-scientific-cautions)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## What PHYSICA-X does

### Interactive scientific observatory

The home page presents an interactive observatory with eight laboratory destinations. It uses a WebGL scene with selectable illustrative models, camera controls, pause/resume and reset interactions. The interface also includes light and dark themes and an SVG fallback when WebGL is unavailable.

The observatory is an interface and navigation layer. Its decorative models are not themselves scientific simulations or evidence about a physical specimen.

### Crystal and diffraction workbench

The main implemented workflow can:

- Load a built-in silicon reference structure or import a supported crystallographic information file (CIF).
- Display the real-space lattice, reciprocal basis, cell volume, atomic sites and calculated powder reflections.
- Apply a user-controlled isotropic lattice strain and compare the resulting Bragg-angle shifts with the reference structure.
- Visualise the unit cell and powder reflection pattern.
- Fit a supplied one-dimensional powder scan with a local pseudo-Voigt peak model.
- Inspect fitted profiles, background, residuals, peak positions, widths and available local uncertainty estimates.
- Export the current analysis as JSON.
- Optionally save and reopen private analysis snapshots when Supabase authentication is configured.

### Evidence-oriented investigation

The workbench includes a five-role, deterministic investigation pipeline. It records a bounded sequence of calculations and checks:

1. Scientific Investigation Planner
2. Computational Physics Agent
3. Experimental Analysis Agent
4. Inverse Inference Agent
5. Independent Scientific Validation Agent

These roles are implemented as a **fixed, one-pass workflow** with typed evidence records and independent numerical invariant checks. They are not currently autonomous LLM agents, do not call external model providers, and do not revise calculations in an iterative loop.

## Current laboratories

| Route | Laboratory | Current scope |
|---|---|---|
| `/` | Observatory | Interactive 3D laboratory navigation and overview. |
| `/laboratory/crystal` | Crystal | Silicon or supported CIF geometry, isotropic strain, reciprocal geometry and calculated powder reflections. |
| `/laboratory/metrology` | Metrology | Single-wavelength powder-scan fitting, peak table, background and residual plots. |
| `/laboratory/quantum` | Quantum | Foundation model of a single electron in a one-dimensional infinite square well; plots the ground-state probability density and energy. |
| `/laboratory/spectra` | Spectra | Discrete power spectrum of a synthetic sampled sinusoid. |
| `/laboratory/defect` | Defect | Illustrative wafer die-yield model using a synthetic test sequence. |
| `/laboratory/dimension` | Dimension | Planar basis rotation and a length-invariance example. |
| `/laboratory/inference` | Inference | Origin-constrained elastic-modulus estimate from synthetic, noiseless stress–strain values. |
| `/laboratory/knowledge` | Knowledge | Bragg-equation notebook showing wavelength and scattering-angle dependence. |
| `/account` | Account | Optional Supabase sign-up, sign-in, email verification and password recovery. |
| `/lab` | Legacy workbench entry | Opens the shared crystal and diffraction workbench. |

The Quantum, Spectra, Defect, Dimension, Inference and Knowledge routes are deliberately limited teaching/foundation models. Their current calculations are deterministic examples and are not substitutes for validated quantum-dynamics, spectroscopy, defect-physics, metrology or materials-inference software.

## Core scientific workflow

### 1. Crystal input and lattice geometry

The Crystal workflow starts with the built-in silicon reference structure. A supported CIF can be uploaded instead. The input wavelength is specified in ångströms (Å), and the interactive isotropic strain control spans **−3% to +3%**.

The lattice convention used throughout the scientific package is:

- The three real-space lattice vectors are stored as the **rows** of a (3 \times 3) matrix, in Å.
- Reciprocal lattice vectors include the (2\pi) convention and are stored in Å⁻¹.
- The reciprocal basis therefore satisfies (\mathbf{b}_i \cdot \mathbf{a}_j = 2\pi\delta_{ij}).
- Fractional atomic coordinates remain fixed during the current affine deformation. Internal atomic relaxation is not performed.

The workbench reports cell volume, lattice vectors, reciprocal vectors, Cartesian atomic positions and calculated reflection families.

### 2. Calculated powder reflections

The current forward model calculates kinematic powder reflections using the structure factor and a Lorentz–polarisation factor. Reflections with equivalent interplanar spacing are grouped as powder-equivalent families. Intensities are relative to the strongest calculated reflection and normalised to 100.

The API currently returns reflections over a fixed **5° to 120° range in 2θ**. The calculation assumes a single wavelength and a simplified unpolarised Bragg–Brentano geometry.

### 3. Experimental scan fitting

The Metrology workbench accepts CSV, TXT or XY input, or pasted scan rows. Provide:

- Increasing (2\theta) values in degrees.
- Intensity values.
- Optionally, a third column containing positive one-standard-deviation intensity uncertainties ((\sigma)).
- Between **20 and 5,000** numeric observations.
- Between one and eight initial peak-centre estimates.
- One scan wavelength.

A header such as `2theta_deg,intensity,sigma` is optional. Comma-separated and whitespace-separated numeric rows are supported.

The current fit uses:

- A single-wavelength, height-normalised pseudo-Voigt peak profile.
- A fourth-order Chebyshev background.
- Bounded nonlinear least squares.
- A maximum of 120 function evaluations.
- Weighted residuals when positive measurement uncertainties are supplied; otherwise, equal weights are used.

Results include fitted peak centres, FWHM values, calculated intensity, background, residuals and fit diagnostics such as RMSE. Local parameter uncertainties are only reported when the fit and its identifiability checks permit them. When scan uncertainties are not supplied, the application explicitly omits uncertainty estimates and reduced \(\chi^2\).

### 4. Reference-line instrument-profile calibration API

The backend also provides `POST /api/v1/xrd/calibrate`. It accepts **5–40 independently fitted reference lines**, including observed Gaussian and Lorentzian widths, their uncertainties, supplied intrinsic reference widths, wavelength, reference identity and setup identity.

The calibration model estimates a Caglioti Gaussian contribution,

[
H_G^2 = U\tan^2\theta + V\tan\theta + W,
]

together with a constant Lorentzian contribution. It returns fitted coefficients, their covariance and correlation, residuals, fit diagnostics and the angular range over which the model was estimated.

This endpoint is a calculation from user-supplied line measurements. The current workbench does not present a dedicated calibration form, and the endpoint does not by itself establish a traceable physical instrument calibration.

## Scientific model and assumptions

PHYSICA-X aims to make model assumptions visible alongside numerical results. Important current conventions are:

| Topic | Current implementation |
|---|---|
| Numeric precision | NumPy/SciPy calculations in double-precision floating point. |
| Lattice units | Real-space Å; reciprocal-space Å⁻¹ with (2\pi) included. |
| Strain | Isotropic affine scaling; fractional coordinates are unchanged. |
| Powder model | Kinematic structure-factor intensities with a simplified Lorentz–polarisation term. |
| Scan profile | Single-wavelength pseudo-Voigt peaks plus a fourth-order Chebyshev background. |
| Fit uncertainty | Local, Jacobian-based estimates; not a complete uncertainty budget. |
| Investigation | Deterministic sequential workflow with recorded tool outputs and invariant checks. |
| Persistence | Optional owner-scoped project snapshots in Supabase; guest computation is in memory. |

See [Numerical accuracy](documentation/NUMERICAL_ACCURACY.md), [Scientific validation](documentation/SCIENTIFIC_VALIDATION.md) and [CRYSTAL/XRD validation](documentation/VALIDATION.md) for the more detailed numerical checks and assumptions.

## Architecture

PHYSICA-X uses a Next.js frontend and a versioned FastAPI backend. The browser calls same-origin `/api/v1/*` routes; Next.js rewrites those requests to the configured API origin.

```mermaid
flowchart TD
    U[User / Browser] --> W[Next.js 16 frontend]
    W -->|Same-origin /api/v1/* rewrite| A[FastAPI v1]
    A --> C[Crystallography engine]
    A --> D[Diffraction and fitting engine]
    C --> N[NumPy / SciPy / spglib]
    D --> N
    W -. optional authentication .-> S[Supabase Auth]
    A -. verified bearer session .-> S
    A -. owner-scoped project data .-> P[(Supabase PostgreSQL)]
```

### Frontend

The web application is built with Next.js App Router, React and TypeScript. It provides the observatory, laboratory routes, file input controls, scientific plots, a Three.js unit-cell viewer, KaTeX equation rendering, theme switching and JSON export.

### Backend

The FastAPI application exposes versioned JSON endpoints. Pydantic models validate inputs, and bounded calculation execution can isolate scientific work in a worker process with a configurable runtime limit. Public POST bodies are limited to 1 MiB by middleware.

### Scientific Python package

The `scientific/` package contains crystallographic geometry, structure handling, CIF parsing, scattering, powder-reflection calculations, profile functions, XRD fitting, broadening utilities and reference-line calibration.

### Optional persistence

Supabase Auth verifies account sessions. The API derives the project owner from the verified session and scopes project reads and writes to that owner. The SQL migration enables PostgreSQL row-level security (RLS) for the `projects` table.

## Technology stack

| Layer | Main technologies |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript 7 |
| 3D and visualisation | Three.js, SVG, KaTeX |
| Backend | Python 3.11+, FastAPI, Pydantic, Uvicorn |
| Scientific computing | NumPy, SciPy, spglib, Pint |
| Authentication and storage | Supabase Auth, PostgreSQL, row-level security |
| Testing | pytest, Hypothesis, HTTPX, Playwright |
| Deployment | Render |

## Repository structure

```text
PHYSICA_X/
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── main.py              # FastAPI routes and request models
│   │   │   ├── limits.py            # Body-size and bounded-job controls
│   │   │   ├── projects.py          # Optional Supabase-backed snapshots
│   │   │   └── investigation.py     # Deterministic evidence workflow
│   │   └── tests/
│   └── web/
│       ├── app/
│       │   ├── observatory/         # Interactive landing observatory
│       │   ├── lab/                 # Crystal/XRD workbench and 3D viewer
│       │   ├── laboratory/          # Individual laboratory routes/models
│       │   └── account/             # Optional account interface
│       └── tests/                   # Playwright browser tests
├── scientific/
│   ├── crystallography/             # Lattices, structures and CIF parsing
│   ├── diffraction/                 # Scattering, powder patterns, fitting,
│   │                                # profiles, broadening and calibration
│   └── units/                       # Physical constants and unit helpers
├── infrastructure/
│   └── 001_projects.sql             # Supabase project table and RLS policies
├── documentation/
│   ├── specification/                # Numbered project specifications
│   ├── ARCHITECTURE.md
│   ├── NUMERICAL_ACCURACY.md
│   ├── SCIENTIFIC_VALIDATION.md
│   ├── VALIDATION.md
│   └── RENDER.md
├── tests/
│   └── scientific/                   # Scientific engine regression tests
├── .env.example
├── pyproject.toml
├── render.yaml
└── IMPLEMENTATION_STATUS.md
```

## Run locally

### Requirements

- Python **3.11 or later**
- Node.js **24** (the version used by the Render blueprint)
- npm
- Git

The commands below assume Linux or WSL2.

### 1. Clone the repository

```bash
git clone https://github.com/kavanasrao/PHYSICA_X.git
cd PHYSICA_X
```

### 2. Create the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Start the API

From the repository root, with the virtual environment active:

```bash
python -m uvicorn apps.api.app.main:app --reload --host 127.0.0.1 --port 8000
```

The health endpoint is available at:

```text
http://127.0.0.1:8000/api/v1/health
```

### 4. Start the web application

Open a second terminal:

```bash
cd apps/web
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

During development, the Next.js rewrite defaults to `http://127.0.0.1:8000`. To use another backend origin, set `API_URL` in the web environment. A production Next.js build requires `API_URL` to be defined.

> **API documentation note:** The FastAPI Swagger, ReDoc and OpenAPI routes are disabled in the current application configuration. Use the endpoint list below and the Pydantic request models in `apps/api/app/main.py` as the current API contract.

## Configuration

Copy `.env.example` as a reference. Only configure the integrations you intend to use.

### API process

| Variable | Purpose |
|---|---|
| `SUPABASE_URL` | Supabase project URL for server-side session verification and project storage. |
| `SUPABASE_ANON_KEY` | Supabase public/anon key used by the API alongside the caller's bearer token. |
| `MAX_JOB_RUNTIME_SECONDS` | Optional bounded calculation timeout. The Render blueprint sets this to 60 seconds. |

### Web application

| Variable | Purpose |
|---|---|
| `API_URL` | Backend origin used by Next.js rewrites. Required for production builds. |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase URL used by the browser authentication client. |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Public Supabase anon key used by the browser authentication client. |

The remaining entries in `.env.example` (such as Redis, object storage, LLM provider keys, GPU/native-kernel flags and external solver flags) are reserved integration/configuration points. They do not indicate that those services or capabilities are currently active.

Never expose Supabase service-role credentials or other privileged secrets through `NEXT_PUBLIC_*` variables or committed files.

## API reference

All routes are prefixed with `/api/v1`.

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| GET | `/health` | Liveness check. | Public |
| GET | `/ready` | Readiness and current deterministic-laboratory scope. | Public |
| GET | `/capabilities` | Lists the currently exposed crystal and XRD capabilities. | Public |
| POST | `/crystal/analyze` | Analyse silicon or a supported CIF and calculate powder reflections. | Public |
| POST | `/xrd/fit` | Fit peak profiles to a supplied scan. | Public |
| POST | `/xrd/calibrate` | Estimate an instrument profile from reference-line measurements. | Public |
| POST | `/agents/run` | Run the five-step deterministic crystal/XRD evidence workflow. | Public |
| GET | `/projects` | List the authenticated user's private snapshots. | Bearer token |
| POST | `/projects` | Save a named private snapshot. | Bearer token |
| GET | `/projects/{project_id}` | Read one private snapshot owned by the authenticated user. | Bearer token |

### Crystal analysis example

```bash
curl -X POST http://127.0.0.1:8000/api/v1/crystal/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "wavelength_A": 1.540593,
    "strain_percent": 1.0
  }'
```

To analyse a user-supplied CIF, include its text in the `cif` field:

```json
{
  "wavelength_A": 1.540593,
  "strain_percent": 0.0,
  "cif": "data_example\\n_cell_length_a 5.4\\n..."
}
```

The API returns the calculated lattice, reciprocal basis, Cartesian positions, provenance and reflection records.

### XRD fit example

```bash
curl -X POST http://127.0.0.1:8000/api/v1/xrd/fit \
  -H "Content-Type: application/json" \
  -d '{
    "two_theta_deg": [27.0, 27.1, 27.2],
    "intensity": [14.0, 22.0, 38.0],
    "centers_deg": [28.48],
    "wavelength_A": 1.540593,
    "source": "synthetic"
  }'
```

The example above is only a shape illustration; an actual request must contain at least 20 increasing-angle observations and a peak centre strictly inside the supplied scan interval. An optional `sigma` array must match the scan length and contain positive one-standard-deviation uncertainties.

### Calibration request shape

A calibration request includes `source`, `reference`, `setup`, `wavelength_A` and a `lines` array containing 5–40 resolved reference lines. Each line provides:

- `two_theta_deg`
- `gaussian_deg` and `lorentzian_deg`
- `gaussian_sigma_deg` and `lorentzian_sigma_deg`
- `intrinsic_gaussian_deg` and `intrinsic_lorentzian_deg`
- Optional `intrinsic_gaussian_sigma_deg` and `intrinsic_lorentzian_sigma_deg`

The response includes profile coefficients, the valid angular range, covariance/correlation and fit diagnostics. Refer to `CalibrationInput` and `CalibrationLine` in `apps/api/app/main.py` for the full schema and bounds.

## Private projects and Supabase

Guest calculations work without an account. Private project saving is optional and requires a Supabase project with Email authentication enabled.

1. Create a Supabase project and enable Email authentication.
2. Apply [`infrastructure/001_projects.sql`](infrastructure/001_projects.sql) to the Supabase database.
3. Configure the Supabase Site URL to match the web application origin.
4. Add the exact `/account` URL to the authentication redirect allowlist for confirmation and password recovery.
5. Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` in the API environment.
6. Set the matching `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `apps/web/.env.local`.
7. Configure email delivery and verify sign-up, email confirmation, sign-in and password recovery.

The current database migration stores a named JSON snapshot with an owner UUID and timestamp. Row-level security permits authenticated users to read their own snapshots and insert snapshots owned by their own user ID. The API also verifies the bearer session and applies owner filters.

Project snapshot JSON is limited to 512 kB. The current API exposes list, create and read operations; project editing and deletion are not part of the implemented endpoint set.

## Tests and verification

Run the Python suite from the repository root:

```bash
python -m pytest -q
```

Run frontend checks from `apps/web`:

```bash
npm ci
npm run typecheck
npm run build
```

Run the browser suite with the backend and web application available:

```bash
npx playwright test
```

The Playwright suite covers the observatory interaction and themes, the guest crystal/XRD workflow, synthetic peak fitting, investigation evidence and JSON export, plus responsive views. The browser configuration uses Edge/Chromium with software WebGL for repeatable automated checks.

The implementation log dated **11 December 2026** records 50 passing Python tests and seven passing Edge integration tests, alongside a successful production frontend build and strict TypeScript check. These are recorded project verification results, not a claim that every physical instrument workflow has been experimentally validated. Check [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md) for the dated test record and outstanding work.

## Deployment on Render

The repository includes a Render Blueprint in [`render.yaml`](render.yaml). It defines two web services:

| Service | Runtime | Root / command | Health check |
|---|---|---|---|
| `physica-x-api` | Python 3.11.15 | Repository root; installs the Python package and starts Uvicorn. | `/api/v1/health` |
| `physica-x` | Node.js 24 | `apps/web`; installs the locked npm dependencies and builds Next.js. | `/` |

The frontend service uses `API_URL` to forward `/api/v1/*` requests to the backend service. The checked-in blueprint points this variable at `https://physica-x-api.onrender.com`.

The current application deployment URL is:

**[https://physica-x.onrender.com/](https://physica-x.onrender.com/)**

After changing the backend or frontend, deploy the affected Render service and confirm its health check. For a manual local production build, set `API_URL` to the backend origin before running `npm run build`.

## Known limitations and scientific cautions

PHYSICA-X is still an evolving research and software project. Keep the following limitations in mind when interpreting outputs.

### CIF input

The current parser intentionally supports a bounded CIF subset. It accepts one data block, fractional atom-site coordinates and full occupancies, plus explicit symmetry operations or a declared P1 group. Multi-block CIFs, magnetic CIFs, multiline CIF fields, partial occupancies and unsupported element symbols are not supported by this path. CIF provenance and licensing are supplied by the user and are not independently verified.

### Powder intensities and structural assumptions

The current powder calculation is a kinematic model. Texture, absorption, anomalous scattering, thermal displacement and several instrument/sample effects are omitted. Intensities should be treated as model-relative values, not calibrated experimental intensities.

### Peak widths are not yet a complete specimen interpretation

The current exposed scan workflow estimates apparent peak widths. Those widths combine specimen and instrument contributions. The application explicitly leaves size and microstrain attribution unresolved in the current fit workflow. Reliable separation requires suitable instrument calibration, compatible acquisition conditions and experimental validation.

The local Jacobian-derived errors are conditional, linearised estimates. They do not constitute a full uncertainty budget and do not automatically include shared calibration uncertainty, specimen preparation effects or model discrepancy.

### Calibration is not experimental certification

The reference-line calibration endpoint assumes the supplied intrinsic reference widths and independent line-fit errors. Shared systematics, calibration transfer and measurements from a physically calibrated instrument remain outside the verified scope. A good numerical fit to supplied reference lines is not, by itself, proof of instrument traceability.

### Experimental validation

The project includes analytical invariants and synthetic-pattern recovery tests. The validation record states that matched experimental specimens and instrument-reference scans have not yet been used to validate the complete workflow. Do not present synthetic benchmark performance as experimental validation.

More detail is documented in [`VALIDATION.md`](documentation/VALIDATION.md) and [`SCIENTIFIC_VALIDATION.md`](documentation/SCIENTIFIC_VALIDATION.md).

## Roadmap

The broader project direction includes:

- Extend the laboratory foundations into validated physics and materials-science workflows.
- Add experimental datasets and matched reference measurements for calibration and model validation.
- Develop robust indexing, quantitative lattice refinement and more complete instrument-profile handling.
- Expand the evidence store, project lifecycle, asynchronous jobs and account workflows.
- Introduce provider-backed agent orchestration only with bounded execution, reproducible evidence and validation.
- Evaluate native numerical kernels, GPU acceleration and external scientific solvers when benchmarks justify them.
- Improve production hardening, dependency auditing, request controls and cross-user integration testing.

Roadmap items are intentions, not statements of current implementation. The detailed ordering and acceptance criteria are maintained in [the numbered specifications](documentation/specification/00_MASTER_SPEC.md).

## Contributing

Issues, scientific review and focused pull requests are welcome. For changes to numerical behaviour:

1. State the physical model and assumptions.
2. Add analytical or independently generated reference cases where possible.
3. Include units and input bounds in API validation.
4. Add regression tests for valid and invalid inputs.
5. Update the relevant scientific validation or numerical-accuracy document.

Please distinguish synthetic tests from measured experimental results in issue reports and documentation.

## License

No repository-level license file was present when this README was prepared. Until a license is added, do not assume that the repository is licensed for reuse, redistribution or commercial use.