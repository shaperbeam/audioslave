from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

class InvestigationCaseCreateRequest(BaseModel):
    alert_id: str
    summary: Optional[str] = Field(default=None, max_length=1000)

class InvestigationNoteCreateRequest(BaseModel):
    note: str = Field(min_length=2, max_length=2000)

class InvestigationNoteResponse(BaseModel):
    id: str
    case_id: str
    author_user_id: str
    note: str
    created_at: datetime

    model_config = {"from_attributes": True}

class InvestigationCaseResponse(BaseModel):
    id: str
    alert_id: str
    assigned_user_id: Optional[str] = None
    status: str
    summary: Optional[str] = None
    created_at: datetime
    closed_at: Optional[datetime] = None
    notes: List[InvestigationNoteResponse] = []

    model_config = {"from_attributes": True}
