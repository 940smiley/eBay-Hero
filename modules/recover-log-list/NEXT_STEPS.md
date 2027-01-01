# Next Steps

## Backend

- Install API dependencies in a local virtual environment and run a FastAPI smoke test with `uvicorn app.main:app --reload --port 8000`.
- Add API tests for the core collectible routes and the new `/api/*` module routes using `TestClient`.
- Keep new tables in `apps/api/app/models/core.py` or `apps/api/app/models/platform.py`; do not recreate a parallel DB layer.
- Replace demo header auth with production authentication before exposing entitlement-gated endpoints.
- Convert billing from configuration status to real Stripe checkout and webhook handling.
- Implement webhook delivery, export file generation, and marketplace publishing.

## Frontend

- Add UI entry points for `/api/release`, `/api/listings`, `/api/plugins`, `/api/billing`, and `/api/exports`.
- Replace remaining raw `<img>` usage with an explicit image strategy if Next image optimization is desired.
- Resolve legacy hook dependency warnings in item detail and dataset annotation screens.
- Move repeated API URL literals behind a small client helper using `NEXT_PUBLIC_API_BASE_URL`.

## Docs And Release

- Keep `docs/GO_LIVE_CHECKLIST.md` current as release blockers are closed.
- Keep `IMPLEMENTATION_STATUS.md` current when scaffold-only modules become partial or implemented.
- Add deployment docs only after a deployment target is selected.
- Keep packaging docs honest until Windows, Linux, iOS, or PWA builds are actually implemented.
- Decide whether `docs/legacy` should remain as historical context or be archived outside the active repo.

## Operations

- Add backup and restore instructions for `data/database.db` and `data/logs`.
- Add CI coverage for API import smoke tests after Python dependency installation time is acceptable.
- Add seed or migration handling before changing schemas in a deployed environment.
