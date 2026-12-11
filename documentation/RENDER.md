# Render deployment

The root Blueprint defines two free web services. The backend installs the root Python project, including the scientific package, and starts the FastAPI application with Uvicorn. The frontend builds the locked Next.js application from apps/web. Both bind the assigned PORT. Guest CRYSTAL and XRD analyses use request data and built-in references. The datasets directory contains no required deployment files.

## Backend origin

Set API_URL on the frontend to the backend's actual public HTTPS origin. Free backend instances accept public HTTPS traffic. Next.js embeds the rewrite destination at build time, so rebuild the frontend after changing the origin. If Render assigns an unexpected hostname during initial provisioning, use the hostname from the API service dashboard and rebuild. Verify /api/v1/health through both URLs, then run a guest analysis from /lab. The browser calls the frontend on its own origin. The API grants no cross-origin browser permissions.

## Optional accounts

Guest mode works with the four Supabase settings absent. To enable accounts, apply infrastructure/001_projects.sql in the intended Supabase project. Configure SUPABASE_URL and SUPABASE_ANON_KEY on the API. Configure NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY on the frontend and rebuild. Use the public anonymous key. Set the Supabase Auth Site URL to the final HTTPS frontend origin and allow the exact redirect URL https://<frontend-host>/account for confirmation and password recovery. Private project requests carry the user's token and use row-level security.

## Demo capacity

Each free web instance has 512 MB and 0.1 CPU. The workspace shares 750 running instance-hours per month across services. Two continuously active services would exhaust that allowance after 375 hours. Idle services sleep after 15 minutes and each can take about a minute to wake. Both services may wake during a first visit. Guest analysis uses memory and the free filesystem is ephemeral.

The API accepts POST bodies up to 1 MiB, limits CIF text to 32,768 characters, and accepts up to 5,000 scan points and eight fitted peaks. One isolated scientific job runs at a time. An overlapping calculation receives HTTP 503 and a calculation exceeding 60 seconds receives HTTP 504. The frontend proxy timeout is 150 seconds. Check actual peak memory and calculation latency on Render before increasing limits. A smaller scan or fewer fitted peaks reduces demand. Review workspace usage and billing limits before deployment because bandwidth and build-minute overages depend on workspace billing settings.

[Render free hosting](https://render.com/docs/free) and [compute limits](https://render.com/docs/compute-plans)
