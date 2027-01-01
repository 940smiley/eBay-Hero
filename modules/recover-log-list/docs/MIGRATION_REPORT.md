# Migration Report

## Source And Target

- Original root: `D:\WORK\GitRepos\PERSONAL\recover-log-list`
- Staging root: `D:\WORK\GitRepos\PERSONAL\recover-log-list\recoverloglist_day1_package`
- Final root after promotion: `D:\WORK\GitRepos\PERSONAL\recover-log-list`

## Context Used

- `.cursor/rules/ai-detection-pipeline.mdc`: confirmed that `backend/services/ai.py`, `backend/services/image_processing.py`, and `backend/routers/ai.py` are core collectible recognition paths.
- `.cursor/rules/data-flow-architecture.mdc`: confirmed that item import, AI processing, image processing, and training data flows depend on backend routers and services.
- `.cursor/rules/training-system.mdc`: confirmed that `backend/services/training.py`, `backend/routers/training.py`, and `frontend/app/training/dataset/page.tsx` are core training system paths.

## Keep, Merge, Modify, Remove Decisions

### Kept From Staging

- `README.md`: kept and remains the primary project overview.
- `.env.example`: kept as the environment template.
- `.gitignore`: kept as the clean ignore baseline.
- `.github/workflows/docs-pages.yml`: kept as the staged docs publishing workflow.
- `docs/*`: kept staged product, operations, roadmap, pricing, security, and site documentation.
- `plugins/*/manifest.json`: kept staged plugin manifests for evaluate, lister, and vision modules.
- `packaging/*/README.md`: kept staged platform packaging placeholders.
- `scripts/powershell/*.ps1`: kept and fixed root path resolution for promoted layout.

### Merged From Original Root

- `backend/main.py` -> `apps/api/app/main.py`
- `backend/database.py` -> `apps/api/app/database.py`
- `backend/models.py` -> `apps/api/app/models.py`
- `backend/response_models.py` -> `apps/api/app/response_models.py`
- `backend/routers/*.py` -> `apps/api/app/routers/*.py`
- `backend/services/*.py` -> `apps/api/app/services/*.py`
- `backend/requirements.txt` -> merged into `apps/api/requirements.txt`
- `backend/test_backend.py` and `backend/check_import.py` -> `apps/api/tests/`
- `backend/process_directory.py`, `backend/items_list.json`, `backend/stats.json`, and `backend/test_response.json` -> `apps/api/`
- `frontend/app/*` -> `apps/web/app/*`
- `frontend/components/*` -> `apps/web/components/*`
- `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/next.config.js`, and `frontend/tailwind.config.js` -> merged into `apps/web/`
- `data/database.db` and `data/logs/*` -> `data/`
- `AGENTS.md`, `CLAUDE.md`, `.cursor/`, and `.cursorrules` -> kept as project guidance.
- `DEPENDENCIES_AND_ALTERNATIVES.md`, `FEATURES.md`, `IMPLEMENTATION_SUMMARY.md`, `TEST_RESULTS.md`, and `TESTING.md` -> `docs/legacy/`

### Modified

- `apps/api/app/main.py`: converted the starter API into the real FastAPI app, added `/health`, used lifespan startup, and mounted images from the final root data directory.
- `apps/api/app/database.py`: replaced fragile `../data` paths with centralized runtime paths and disabled SQL echo noise.
- `apps/api/app/paths.py`: added centralized root, data, log, training, settings, and database path management.
- `apps/api/app/routers/*.py`: converted old absolute imports to package-relative imports for `app.main:app`.
- `apps/api/app/routers/items.py`: moved backend error logging into `data/backend_errors.log` and updated Pydantic v2 serialization.
- `apps/api/app/routers/settings.py`: switched to `Path`-based settings storage and `model_dump()`.
- `apps/api/app/routers/training.py`: removed an unused FastAPI import and listed models from the centralized training runs directory.
- `apps/api/app/services/ai.py`: made YOLO and background removal imports lazy so importing the API does not immediately load model dependencies.
- `apps/api/app/services/training.py`: made YOLO import lazy and used the centralized training runs path.
- `apps/api/requirements.txt`: merged the original AI/image/training dependencies with the staged API dependencies and added test dependencies.
- `apps/web/package.json` and `apps/web/package-lock.json`: merged original web dependencies, then applied `npm audit fix`.
- `apps/web/eslint.config.mjs`: added a Next-compatible ESLint flat config and kept the legacy polling state update rule as a warning while the old screens are incrementally modernized.
- `apps/web/app/training/page.tsx`: fixed a TypeScript error by converting unknown metric values to renderable strings.
- `scripts/powershell/setup-dev.ps1` and `scripts/powershell/run-dev.ps1`: fixed promoted-root path calculation.

### Removed Under Green-Light Rule

These original-root items had no staged counterpart and were not needed after their useful content was merged:

- `backend/`
- `frontend/`
- root-only duplicate docs that were merged into `docs/legacy/`
- `.agent`
- `.todo`
- `.giga/`
- `.qwen/`
- `.windsurf/`
- `.windsurfrules`
- `.pytest_cache/`

The Git repository metadata directory `.git/` was not removed.

## Verification

- `python -m compileall apps\api\app apps\api\tests`: passed.
- API import smoke test was attempted, but the current global Python environment is missing `sqlmodel`; dependencies are declared in `apps/api/requirements.txt` and installable via `scripts/powershell/setup-dev.ps1`.
- `npm ci` in `apps/web`: passed.
- `npm run build` in `apps/web`: passed after fixing the training metric rendering bug.
- `npm run lint` in `apps/web`: passed with warnings for legacy raw `<img>` usage and effect dependency cleanup.
- `npm audit --audit-level=moderate` in `apps/web`: passed with zero vulnerabilities after `npm audit fix`.
