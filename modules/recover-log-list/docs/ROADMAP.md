# Roadmap

## Now
- DB-backed collectible item logging, image storage, and gallery flows
- AI detection and image processing endpoints
- Training status and dataset annotation surfaces
- Consolidated modular API surface under `/api/*`, with a mix of partial and scaffold-only modules
- Docs pack and readiness checklist
- Canonical model split and route registration

## Next
- Evaluate v1 backed by real valuation sources
- eBay-first listing workflow using `ListingDraft` records
- Stripe checkout and webhook handling beyond configuration status
- Replace demo auth headers with production authentication
- Convert `/api/billing`, `/api/webhooks`, `/api/exports`, and `/api/media` into service-backed workflows
- Add frontend screens for release readiness, listing drafts, plugins, and billing status
- Add API behavior tests for core collectible and `/api/*` module routes

## Later
- Team workspaces and role management
- Richer reporting and analytics dashboards
- More marketplace and cloud storage connectors
- Production packaging for Windows, Linux, iOS, and PWA only after implementation exists
