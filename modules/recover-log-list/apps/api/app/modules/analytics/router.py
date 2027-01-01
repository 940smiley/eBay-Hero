import json

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from ...database import engine
from ...models import AnalyticsEvent

router = APIRouter(prefix="/analytics", tags=["analytics"])


class AnalyticsEventCreate(BaseModel):
    event_name: str
    payload: dict = Field(default_factory=dict)


@router.post("/event")
def create_event(payload: AnalyticsEventCreate):
    with Session(engine) as session:
        event = AnalyticsEvent(event_name=payload.event_name, payload_json=json.dumps(payload.payload))
        session.add(event)
        session.commit()
        session.refresh(event)
        return event


@router.get("/events")
def list_events(limit: int = 100):
    with Session(engine) as session:
        events = session.exec(select(AnalyticsEvent).order_by(AnalyticsEvent.created_at.desc()).limit(limit)).all()
        return {"events": events}
