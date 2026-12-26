# Implementation Status

## Area Classification

| Area | Status | Notes |
| --- | --- | --- |
| `apps/api/app/main.py` | production-ready | Central app startup, CORS, static image mount, health, and router registration. |
| `apps/api/app/routes.py` | production-ready | Canonical route wiring. |
| `apps/api/app/core/config.py` | partially implemented | Canonical environment config; deployment-specific settings are still minimal. |
| `apps/api/app/core/auth.py` | scaffold-only | Demo header auth only. |
| `apps/api/app/core/entitlements.py` | partially implemented | Canonical entitlement gate, but backed by demo auth. |
| `apps/api/app/core/plugins.py` | partially implemented | In-process manifest registry; no dynamic plugin loading. |
| `apps/api/app/models/core.py` | production-ready | Core collectible schema used by existing DB-backed routes. |
| `apps/api/app/models/platform.py` | partially implemented | DB-backed tables for newer modules; workflows are incomplete. |
| `apps/api/app/routers/items.py` | production-ready | DB-backed import/list/detail/update/delete/reprocess flow. |
| `apps/api/app/routers/ai.py` | partially implemented | Real AI service wrapper; model quality and domain specialization depend on configured weights. |
| `apps/api/app/routers/image.py` | partially implemented | Real image-processing endpoints; production media pipeline is still local. |
| `apps/api/app/routers/training.py` | partially implemented | Training orchestration exists; cancellation and long-running job isolation need hardening. |
| `apps/api/app/routers/settings.py` | partially implemented | Local settings persistence exists; no secrets manager. |
| `apps/api/app/routers/files.py` | partially implemented | Local filesystem browsing/serve flow exists; needs permission hardening before production. |
| `apps/api/app/routers/cloud.py` | partially implemented | Rclone integration shell exists; depends on local rclone configuration. |
| `apps/api/app/routers/categories.py` | production-ready | DB-backed category CRUD basics. |
| `apps/api/app/routers/stats.py` | production-ready | DB-backed dashboard stats. |
| `/api/release` | partially implemented | DB-backed checklist and KPI endpoints. |
| `/api/listings` | partially implemented | DB-backed listing drafts; no marketplace publishing. |
| `/api/analytics` | partially implemented | DB-backed event capture; no aggregation/reporting. |
| `/api/workspaces` | partially implemented | DB-backed workspace records; no team authorization model. |
| `/api/webhooks` | partially implemented | DB-backed endpoint registration; delivery not implemented. |
| `/api/exports` | partially implemented | DB-backed export jobs; file generation not implemented. |
| `/api/billing` | scaffold-only | Plan metadata and Stripe config status only. |
| `/api/imports` | scaffold-only | Points callers to canonical `/items/import`. |
| `/api/media` | scaffold-only | Status route only; canonical media behavior lives in existing image/file routes. |
| `/api/plugins` | partially implemented | Lists static registry entries. |
| `apps/web/app` | partially implemented | Functional app screens; no UI for most `/api/*` module routes yet. |
| `scripts/powershell/build-all.ps1` | production-ready | Runs API compile and web lint/build/audit checks. |
| `scripts/powershell/setup-dev.ps1` | partially implemented | Installs dependencies; no OS/toolchain preflight. |
| `scripts/powershell/run-dev.ps1` | partially implemented | Starts API and web dev servers; assumes venv and npm dependencies exist. |
| Packaging scripts | scaffold-only | Honest placeholders for unsupported packaging targets. |
| `docs/*` canonical docs | partially implemented | Accurate enough for current scaffold; deployment and operations details remain incomplete. |
| `docs/site/index.html` | scaffold-only | Static docs placeholder. |
| `docs/legacy/*` | deprecated/not used | Historical docs only. |

## Implemented

- Core FastAPI app startup, CORS, static image serving, and centralized router registration.
- SQLite-backed SQLModel database setup using the canonical runtime `data/` directory.
- Collectible item import flow through `/items/import`, including category creation, image copy, AI detection, tags, and import logging.
- Item list, detail, update, delete, and reprocess routes.
- Category, stats, local files, cloud/rclone, AI detection/background removal, image processing, settings, and training routes.
- AI service integration with lazy YOLO and background-removal loading.
- Training service with progress state, model listing, and YOLO training invocation.
- Next.js web app for dashboard, gallery, import, settings, training, and dataset annotation screens.
- Plugin manifest registry for evaluate, lister, and vision.
- Release checklist and KPI persistence under `/api/release`.
- Listing draft persistence under `/api/listings`.
- Analytics event persistence under `/api/analytics`.
- Workspace, webhook registration, and export job persistence under `/api/workspaces`, `/api/webhooks`, and `/api/exports`.
- API compile workflow and web build workflow.
- PowerShell development setup, run, build, and Codex helper scripts.

## Partial

- `/api/billing`: plan metadata and Stripe configuration status exist; checkout, subscription creation, and webhook processing are not implemented.
- `/api/listings`: listing drafts are DB-backed; marketplace publishing is not implemented.
- `/api/webhooks`: endpoints can be registered; delivery, retries, signing, and event fan-out are not implemented.
- `/api/exports`: export jobs can be queued; file generation and download routes are not implemented.
- `/api/workspaces`: workspaces are DB-backed; access control and team workflows are not implemented.
- `/api/analytics`: events can be recorded; reporting dashboards and aggregation are not implemented.
- Demo auth and entitlements: useful for local gating tests, not production authentication.
- Web app integration for `/api/*` modules: backend routes exist, but most do not have UI surfaces yet.
- CI: web checks run fully; API workflow installs all dependencies and compiles, but there are no API behavior tests yet.

## Scaffold-Only

- Windows packaging.
- Linux packaging.
- iOS packaging.
- PWA packaging.
- Static docs site in `docs/site`.
- Codex helper scripts that call external `codex` CLI commands.

## Deprecated Or Not Used

- `docs/legacy/*`: retained historical documentation from the pre-consolidation layout.
- `MERGE_SUMMARY.md`: historical merge record, not runtime documentation.
- `apps/api/items_list.json`, `apps/api/stats.json`, and `apps/api/test_response.json`: sample or test artifacts, not application data sources.
- `apps/api/process_directory.py`: manual utility script; the canonical app flow is the `/items/import` endpoint.
- `.cursorrules` and `CLAUDE.md`: preserved tool guidance, not runtime configuration.

## Canonical Patterns

- Config: environment settings live in `apps/api/app/core/config.py`; filesystem paths live in `apps/api/app/paths.py`.
- Auth: demo-only identity lives in `apps/api/app/core/auth.py`.
- Entitlements: route gating uses `apps/api/app/core/entitlements.py`.
- Models: collectible tables live in `apps/api/app/models/core.py`; phase-merge operational tables live in `apps/api/app/models/platform.py`; imports use `apps/api/app/models/__init__.py`.
- Route wiring: all routers are registered through `apps/api/app/routes.py`.
- Scripts: PowerShell scripts live under `scripts/powershell`; build verification uses `build-all.ps1`.
