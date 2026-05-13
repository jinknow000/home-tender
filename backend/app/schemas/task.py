from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TaskResponse(BaseModel):
    id: str
    ht_id: str
    title: str
    description: Optional[str] = None
    status: str
    source_session_id: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskUpdateStatus(BaseModel):
    status: str  # pending, in_progress, done


class TaskAddNote(BaseModel):
    note: str
