from fastapi import APIRouter

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/status")
def media_status():
    return {
        "status": "available",
        "canonical_routes": ["/images/{filename}", "/files/serve", "/image"],
        "message": "Media storage is currently local filesystem backed.",
    }
