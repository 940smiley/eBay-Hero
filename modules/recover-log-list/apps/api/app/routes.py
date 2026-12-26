from fastapi import FastAPI

from .modules.analytics.router import router as analytics_router
from .modules.billing.router import router as billing_router
from .modules.exports.router import router as exports_router
from .modules.imports.router import router as imports_router
from .modules.listings.router import router as listings_router
from .modules.media.router import router as media_router
from .modules.plugins.router import router as plugins_router
from .modules.release.router import router as release_router
from .modules.webhooks.router import router as webhooks_router
from .modules.workspaces.router import router as workspaces_router
from .routers import ai, categories, cloud, files, image, items, settings, stats, training

CORE_ROUTERS = [
    files.router,
    cloud.router,
    ai.router,
    items.router,
    image.router,
    categories.router,
    stats.router,
    training.router,
    settings.router,
]

API_MODULE_ROUTERS = [
    analytics_router,
    billing_router,
    exports_router,
    imports_router,
    listings_router,
    media_router,
    plugins_router,
    release_router,
    webhooks_router,
    workspaces_router,
]


def register_routers(app: FastAPI) -> None:
    for router in CORE_ROUTERS:
        app.include_router(router)

    for router in API_MODULE_ROUTERS:
        app.include_router(router, prefix="/api")
