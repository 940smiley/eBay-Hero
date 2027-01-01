from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import Session, select

from ...database import engine
from ...models import Workspace

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


class WorkspaceCreate(BaseModel):
    name: str
    owner: str = "demo"


@router.get("/")
def list_workspaces():
    with Session(engine) as session:
        return {"workspaces": session.exec(select(Workspace).order_by(Workspace.name)).all()}


@router.post("/")
def create_workspace(payload: WorkspaceCreate):
    with Session(engine) as session:
        workspace = Workspace(name=payload.name, owner=payload.owner)
        session.add(workspace)
        session.commit()
        session.refresh(workspace)
        return workspace
