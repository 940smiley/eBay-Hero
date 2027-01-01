from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from ...database import engine
from ...models import KPI, ReleaseChecklist

router = APIRouter(prefix="/release", tags=["release"])

DEFAULT_CHECKLIST = [
    "Pricing reviewed",
    "Legal pages drafted",
    "Billing keys configured",
    "Docs published",
    "Demo assets published",
    "Support mailbox configured",
    "Analytics validated",
    "Backup policy set",
    "Onboarding tested",
]


class ChecklistUpdate(BaseModel):
    completed: bool


class KPIUpdate(BaseModel):
    metric_name: str
    metric_value: float | None = None


def _ensure_release_checklist(session: Session) -> None:
    existing = {item.name for item in session.exec(select(ReleaseChecklist)).all()}
    missing = [name for name in DEFAULT_CHECKLIST if name not in existing]
    for name in missing:
        session.add(ReleaseChecklist(name=name))
    if missing:
        session.commit()


@router.get("/checklist")
def get_release_checklist():
    with Session(engine) as session:
        _ensure_release_checklist(session)
        items = session.exec(select(ReleaseChecklist).order_by(ReleaseChecklist.id)).all()
        return {"items": items}


@router.patch("/checklist/{item_id}")
def update_release_checklist_item(item_id: int, payload: ChecklistUpdate):
    with Session(engine) as session:
        item = session.get(ReleaseChecklist, item_id)
        if not item:
            raise HTTPException(status_code=404, detail="Checklist item not found")
        item.completed = payload.completed
        item.updated_at = datetime.utcnow()
        session.add(item)
        session.commit()
        session.refresh(item)
        return item


@router.get("/kpis")
def list_kpis():
    with Session(engine) as session:
        return {"kpis": session.exec(select(KPI).order_by(KPI.metric_name)).all()}


@router.put("/kpis")
def upsert_kpi(payload: KPIUpdate):
    with Session(engine) as session:
        kpi = session.exec(select(KPI).where(KPI.metric_name == payload.metric_name)).first()
        if not kpi:
            kpi = KPI(metric_name=payload.metric_name)
        kpi.metric_value = payload.metric_value
        kpi.updated_at = datetime.utcnow()
        session.add(kpi)
        session.commit()
        session.refresh(kpi)
        return kpi
