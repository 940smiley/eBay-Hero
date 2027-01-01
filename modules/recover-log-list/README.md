# RecoverLogList

RecoverLogList is a modular platform for logging, organizing, evaluating, and listing recovered or collectible items.

## Application Modules
- Core Log
- Evaluate
- Lister
- Vision

## Platform Availability

- Web
- Windows
- Linux
- iOS

## Repository Layout

- `apps/api`: FastAPI application for item import, AI detection, image processing, settings, stats, categories, files, cloud, and training endpoints.
- `apps/web`: Next.js application for dashboard, gallery, import, settings, training, and dataset annotation workflows.
- `data`: Local SQLite database and image logs for development.
- `docs`: Product, operations, security, migration, readiness, and legacy project documentation.
- `plugins`: Module manifests for evaluate, lister, and vision capabilities.
- `packaging`: Platform packaging notes.
- `scripts/powershell`: Development, build, packaging, and Codex helper scripts.

## Platform Status

The web app and API are the active implementation. Windows, Linux, iOS, and PWA packaging folders are planning scaffolds until their README files describe a working build path.

## Implementation Status

See `IMPLEMENTATION_STATUS.md` for the current production-ready, partial, scaffold-only, and deprecated areas.

Short version:

- Production-oriented: collectible API routes, AI/image/training services, local data paths, and the current web app.
- Partial: phase-merge `/api/*` modules for release, listings, analytics, workspaces, exports, webhooks, and billing.
- Scaffold-only: platform packaging and static docs site.

## Development

```powershell
.\scripts\powershell\setup-dev.ps1
.\scripts\powershell\run-dev.ps1
```

The API runs on `http://localhost:8000` and the web app runs on `http://localhost:3000`.

Run local checks:

```powershell
.\scripts\powershell\build-all.ps1
```
