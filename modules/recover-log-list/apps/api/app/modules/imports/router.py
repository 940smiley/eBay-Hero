from fastapi import APIRouter

router = APIRouter(prefix="/imports", tags=["imports"])


@router.get("/status")
def import_status():
    return {
        "status": "available",
        "canonical_endpoint": "/items/import",
        "message": "Use the DB-backed item import endpoint for local image imports.",
    }
