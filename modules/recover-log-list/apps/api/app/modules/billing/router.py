from fastapi import APIRouter

from ...core.config import settings

router = APIRouter(prefix="/billing", tags=["billing"])

PLANS = [
    {"id": "free", "price_monthly": 0, "intended_for": "Local personal use"},
    {"id": "starter", "price_monthly": 12, "intended_for": "Small collections"},
    {"id": "pro", "price_monthly": 29, "intended_for": "Active sellers"},
    {"id": "business", "price_monthly": 79, "intended_for": "Teams and shops"},
]


@router.get("/plans")
def plans():
    return {"plans": PLANS}


@router.get("/stripe/status")
def stripe_status():
    configured = bool(settings.stripe_secret_key and settings.stripe_webhook_secret)
    return {
        "configured": configured,
        "status": "configured" if configured else "not_configured",
        "message": "Stripe keys are read from environment variables; checkout is not implemented yet.",
    }
