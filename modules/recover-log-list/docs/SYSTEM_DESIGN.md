# System Design

## Principles
- core-first usefulness
- plugin isolation
- event-driven integration
- editable AI output
- exportable data

## Architecture
- Web: Next.js app in `apps/web`.
- API: FastAPI app in `apps/api`.
- Data: SQLite-backed SQLModel models for development, with a future path to PostgreSQL.
- Runtime storage: local `data/` directory for development database, image logs, settings, and training runs.
- Core collectible flow: local or cloud file discovery -> item import -> AI detection -> image processing -> DB records -> gallery and training workflows.
- Extension modules: plugin registry, billing readiness, listing drafts, analytics events, release checklist, workspaces, exports, imports, media status, and webhook registration live under `/api/*`.

## Canonical Backend Boundaries

- `apps/api/app/routers`: existing collectible functionality and DB-backed operational routes.
- `apps/api/app/services`: AI, image processing, rclone, and training services.
- `apps/api/app/modules`: product and platform modules merged from later phases.
- `apps/api/app/core`: configuration, demo auth, entitlement checks, and plugin registry.
- `apps/api/app/models/core.py`: collectible domain tables.
- `apps/api/app/models/platform.py`: release, listing, analytics, workspace, webhook, and export tables.
- `apps/api/app/routes.py`: the single router registration point.

## Canonical Patterns

- Config: environment settings are handled by `core/config.py`; filesystem/runtime paths are handled by `paths.py`.
- Auth: `core/auth.py` is demo-only and uses `X-Demo-User`; replace it before production.
- Entitlements: `core/entitlements.py` is the only route-gating helper.
- Models: use the `models` package rather than adding new tables to unrelated router files.
- Route wiring: add routers to `routes.py`, not directly to `main.py`.
- Scripts: operational scripts live in `scripts/powershell`.

## Placeholder Policy

Keep placeholders only where no real implementation exists. Platform packaging, Stripe checkout, webhook delivery, and PWA packaging are explicitly planned rather than presented as complete.

See `IMPLEMENTATION_STATUS.md` for the current readiness classification.
