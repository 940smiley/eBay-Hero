from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class ReleaseChecklist(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    completed: bool = Field(default=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KPI(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    metric_name: str = Field(index=True, unique=True)
    metric_value: Optional[float] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ListingDraft(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    item_id: Optional[int] = Field(default=None, foreign_key="item.id")
    title: str
    marketplace: str = Field(default="ebay")
    status: str = Field(default="draft")
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AnalyticsEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_name: str = Field(index=True)
    payload_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Workspace(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    owner: str = Field(default="demo")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WebhookEndpoint(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    url: str
    event_name: str = Field(index=True)
    enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ExportJob(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    format: str = Field(default="csv")
    status: str = Field(default="queued")
    created_at: datetime = Field(default_factory=datetime.utcnow)
