from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import Session, select

from ...database import engine
from ...models import WebhookEndpoint

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


class WebhookEndpointCreate(BaseModel):
    url: str
    event_name: str
    enabled: bool = True


@router.get("/status")
def webhook_status():
    return {"status": "available", "delivery": "not_implemented"}


@router.get("/")
def list_webhook_endpoints():
    with Session(engine) as session:
        return {"webhooks": session.exec(select(WebhookEndpoint).order_by(WebhookEndpoint.created_at.desc())).all()}


@router.post("/")
def register_webhook_endpoint(payload: WebhookEndpointCreate):
    with Session(engine) as session:
        endpoint = WebhookEndpoint(**payload.model_dump())
        session.add(endpoint)
        session.commit()
        session.refresh(endpoint)
        return endpoint
