from dataclasses import asdict

from fastapi import APIRouter

from ...core.plugins import registry

router = APIRouter(prefix="/plugins", tags=["plugins"])


@router.get("/")
def list_plugins():
    return {"plugins": [asdict(plugin) for plugin in registry.all()]}
