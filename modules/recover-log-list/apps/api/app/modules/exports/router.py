from fastapi import APIRouter
from sqlmodel import Session, select

from ...database import engine
from ...models import ExportJob

router = APIRouter(prefix="/exports", tags=["exports"])


@router.post("/csv")
def export_csv():
    with Session(engine) as session:
        job = ExportJob(format="csv")
        session.add(job)
        session.commit()
        session.refresh(job)
        return job


@router.get("/")
def list_export_jobs():
    with Session(engine) as session:
        return {"jobs": session.exec(select(ExportJob).order_by(ExportJob.created_at.desc())).all()}
