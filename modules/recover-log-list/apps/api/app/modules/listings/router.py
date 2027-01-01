from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from ...core.entitlements import require_entitlement
from ...database import engine
from ...models import Item, ListingDraft

router = APIRouter(prefix="/listings", tags=["listings"])


class ListingDraftCreate(BaseModel):
    item_id: int | None = None
    title: str
    marketplace: str = "ebay"
    notes: str | None = None


@router.get("/", dependencies=[Depends(require_entitlement("listing.read"))])
def list_listing_drafts():
    with Session(engine) as session:
        return {"drafts": session.exec(select(ListingDraft).order_by(ListingDraft.created_at.desc())).all()}


@router.post("/draft", dependencies=[Depends(require_entitlement("listing.write"))])
def create_listing_draft(payload: ListingDraftCreate):
    with Session(engine) as session:
        if payload.item_id is not None and not session.get(Item, payload.item_id):
            raise HTTPException(status_code=404, detail="Item not found")

        draft = ListingDraft(
            item_id=payload.item_id,
            title=payload.title,
            marketplace=payload.marketplace,
            notes=payload.notes,
            updated_at=datetime.utcnow(),
        )
        session.add(draft)
        session.commit()
        session.refresh(draft)
        return draft
