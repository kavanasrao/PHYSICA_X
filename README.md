# PHYSICA-X

PHYSICA-X is a scientific workbench for forward modelling and analysis of experimental measurements. The first slice covers crystal geometry, powder reflections, and local peak fitting.

## Local development on Linux or WSL2

Use Python 3.11 and Node.js 24. Run the following from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m uvicorn apps.api.app.main:app --reload
```

In a second terminal, run the web application.

```bash
cd apps/web
npm ci
npm run dev
```

Open http://localhost:3000 or http://localhost:8000/docs for OpenAPI. On Windows activate the environment with `.venv\Scripts\Activate.ps1`. Next.js forwards same-origin API calls to `http://127.0.0.1:8000` by default. Set `API_URL` in the web environment to change the upstream.

## Private projects

Guest analysis requires no credentials. For account access, configure a Supabase project, apply [the project migration](infrastructure/001_projects.sql), and allow your web origin's `/account` path for confirmation and password reset redirects. Enable email login and configure how Supabase sends verification and reset emails.

Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` in the API process environment. Set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `apps/web/.env.local`. Both components use the same Supabase instance. The other variables in `.env.example` describe future integration points. Keep service-role keys and other privileged credentials out of browser configuration.

## Run an analysis

1. Open the laboratory, load the silicon reference or a supported CIF, set the wavelength, and apply an isotropic lattice strain.
2. Inspect the cell, reciprocal basis, calculated reflections and their changes in Bragg angle.
3. Enter or load 20–5000 rows of CSV or whitespace-delimited XRD data. An optional header is `2theta_deg,intensity,sigma`. Use increasing angles in degrees and an optional positive one-standard-deviation uncertainty per row. Supply up to eight starting peak centers.
4. Inspect the peak table, fitted background and residuals. Export the analysis as JSON or sign in to save a private snapshot.

## Verification

Run `python -m pytest -q` at the repository root, then `npm run typecheck` and `npm run build` in `apps/web`. See [implementation status](IMPLEMENTATION_STATUS.md) for executed tests and outstanding validation.

## Architecture and scientific limits

See [Architecture](documentation/ARCHITECTURE.md), [Validation](documentation/VALIDATION.md), and [the numbered specifications](documentation/specification/00_MASTER_SPEC.md).

## Running browser verification

Install the locked web dependencies with `npm ci`. Start the backend and the frontend as described above, then run the browser suite from `apps/web` with `npx playwright test`. The suite uses Microsoft Edge and Chromium's software WebGL backend. Set `PHYSICA_WEB_URL` if the web application is listening on a port other than 3000. The tests capture both themes under `apps/web/artifacts`.

## Supabase verification setup

- Use a test Supabase project with Email authentication and email confirmation enabled. Apply `infrastructure/001_projects.sql` to that project's database.
- Set the project URL and public anon key in the API process environment as `SUPABASE_URL` and `SUPABASE_ANON_KEY`. Put the same values in `apps/web/.env.local` under `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`, then restart both processes.
- Configure the site URL to match the browser origin and add its exact `/account` URL to the authentication redirect allowlist. Use two test inboxes accessible to their account owners for confirmation, recovery and cross-user checks. Use configured SMTP for reliable delivery.
- Verify signup, email confirmation, login, recovery and logout. Save and reopen a snapshot as the first user, then verify that the second user cannot list or open its UUID and that anonymous requests receive HTTP 401.
